from datetime import date, timedelta
from app import db, User, Event, Registration
from werkzeug.security import check_password_hash


def student_payload():
    return {'name':'Asha Rao','college_id':'24SUUBECS1395','email':'asha@test.edu','password':'campus-pass-123','confirm_password':'campus-pass-123','department':'Engineering','branch':'CS','joining_year':'2024','semester':'Semester 4','contact_number':'9876543210'}

def event_payload(**updates):
    data = {'title':'Campus Hack Night','description':'Build something useful with campus friends.','category':'Technical','event_date':(date.today()+timedelta(days=14)).isoformat(),'start_time':'17:00','end_time':'20:00','venue':'Innovation Hall','organizer_name':'Tech Society','contact_information':'tech@test.edu','capacity':'1','registration_deadline':(date.today()+timedelta(days=10)).isoformat(),'eligibility':'Everyone (Students + Faculty)','rules':'Be kind','fee':'Free','published':'y'}
    data.update(updates)
    return data

def create_student(client):
    return client.post('/register/student', data=student_payload(), follow_redirects=True)

def create_event(client, **data):
    return client.post('/events/create', data=event_payload(**data), follow_redirects=True)

def test_student_registration_and_secure_login(client, app):
    response = create_student(client)
    assert response.status_code == 200
    with app.app_context():
        user = User.query.filter_by(college_id='24SUUBECS1395').one()
        assert user.role == 'Student'
        assert user.password_hash != 'campus-pass-123'
        assert check_password_hash(user.password_hash, 'campus-pass-123')
    assert b'Account created' in response.data
    assert b'YOUR CAMPUS' in client.post('/login', data={'college_id':'24SUUBECS1395','password':'campus-pass-123'}, follow_redirects=True).data

def test_faculty_registration_and_invalid_student_srn(client, app):
    response = client.post('/register/faculty', data={**student_payload(), 'college_id':'FAC-2201','email':'faculty@test.edu'}, follow_redirects=True)
    assert response.status_code == 200
    with app.app_context():
        assert User.query.filter_by(college_id='FAC-2201', role='Faculty').count() == 1
    invalid = client.post('/register/student', data={**student_payload(), 'college_id':'24BADBECS1395'})
    assert b'approved SRN format' in invalid.data

def test_admin_permissions_and_event_crud(client, admin_login, app):
    denied = admin_login.get('/admin/dashboard', follow_redirects=False)
    assert denied.status_code == 200
    assert create_event(admin_login).status_code == 200
    with app.app_context():
        event = Event.query.filter_by(title='Campus Hack Night').one()
        event_id = event.id
        assert event.publication_status == 'Published'
    edited = admin_login.post(f'/events/{event_id}/edit', data=event_payload(title='Updated Hack Night'), follow_redirects=True)
    assert b'Event updated' in edited.data
    assert b'Updated Hack Night' in admin_login.get('/admin/dashboard').data
    assert b'campusconnect-participants.csv' in admin_login.get('/admin/reports/export').headers.get('Content-Disposition', '').encode()
    assert admin_login.post(f'/events/{event_id}/delete', follow_redirects=True).status_code == 200

def test_event_discovery_filter_registration_duplicate_cancel_capacity(client, admin_login, app):
    create_student(client)
    student = client.post('/login', data={'college_id':'24SUUBECS1395','password':'campus-pass-123'})
    assert student.status_code == 302
    admin_login.post('/login', data={'college_id':'ADMIN01', 'password':'strong-test-password'})
    create_event(admin_login)
    with app.app_context():
        event_id = Event.query.one().id
    listing = client.get('/events?q=Hack&category=Technical&availability=open')
    assert b'Campus Hack Night' in listing.data
    registered = client.post(f'/events/{event_id}/register', follow_redirects=True)
    assert b'Registration confirmed' in registered.data
    with app.app_context():
        assert Registration.query.filter_by(event_id=event_id, status='Registered').count() == 1
    duplicate = client.post(f'/events/{event_id}/register', follow_redirects=True)
    assert b'already registered' in duplicate.data
    with app.app_context():
        assert Registration.query.filter_by(event_id=event_id, status='Registered').count() == 1
    full = client.post(f'/register/faculty', data={**student_payload(), 'college_id':'FAC-2201','email':'faculty@test.edu'}, follow_redirects=True)
    assert full.status_code == 200
    client.post('/logout')
    client.post('/login', data={'college_id':'FAC-2201','password':'campus-pass-123'})
    denied = client.post(f'/events/{event_id}/register', follow_redirects=True)
    assert b'reached capacity' in denied.data
    with app.app_context():
        assert Registration.query.filter_by(event_id=event_id, status='Registered').count() == 1
    client.post('/logout')
    client.post('/login', data={'college_id':'24SUUBECS1395','password':'campus-pass-123'})
    with app.app_context():
        registration = Registration.query.filter_by(status='Registered').one()
        registration_id = registration.id
    cancelled = client.post(f'/registrations/{registration_id}/cancel', follow_redirects=True)
    assert b'cancelled' in cancelled.data
    client.post('/logout')
    client.post('/login', data={'college_id':'FAC-2201','password':'campus-pass-123'})
    restored = client.post(f'/events/{event_id}/register', follow_redirects=True)
    assert b'Registration confirmed' in restored.data

def test_deadline_validation_and_admin_csv(client, admin_login, app):
    create_student(client)
    client.post('/login', data={'college_id':'24SUUBECS1395','password':'campus-pass-123'})
    admin_login.post('/login', data={'college_id':'ADMIN01', 'password':'strong-test-password'})
    create_event(admin_login, registration_deadline=(date.today()-timedelta(days=1)).isoformat())
    with app.app_context():
        event = Event.query.one()
        event.registration_deadline = date.today()-timedelta(days=1)
        event_id = event.id
        db.session.commit()
    response = client.post(f'/events/{event_id}/register', follow_redirects=True)
    assert b'deadline has passed' in response.data
    assert client.get('/dashboard').status_code == 200
    assert admin_login.get('/admin/reports/export').status_code == 200

