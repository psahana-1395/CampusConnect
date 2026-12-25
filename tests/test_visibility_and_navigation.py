from datetime import date, datetime, time, timedelta

import pytest
from werkzeug.security import generate_password_hash

from app import ELIGIBILITY_OPTIONS, Event, Registration, User, db


def seed_role_visibility_data(app):
    with app.app_context():
        admin = User.query.filter_by(role='Admin').one()
        student = User(name='Visibility Student', college_id='VISSTUDENT', email='vis.student@test.edu', password_hash=generate_password_hash('campus-pass-123'), role='Student', department='Testing', branch='CS', joining_year=2024, semester='Semester 4', contact_number='9876543210')
        faculty = User(name='Visibility Faculty', college_id='VISFACULTY', email='vis.faculty@test.edu', password_hash=generate_password_hash('campus-pass-123'), role='Faculty', department='Testing', contact_number='9876543211')
        events = [
            Event(title='Student Only Visibility', description='Student-only test.', category='Academic', event_date=date.today() + timedelta(days=10), start_time=time(10), end_time=time(12), venue='Hall A', organizer_name='Campus Team', contact_information='events@test.edu', capacity=20, registration_deadline=date.today() + timedelta(days=5), eligibility='Student Only', publication_status='Published', registration_open=True, created_by=admin.id),
            Event(title='Faculty Only Visibility', description='Faculty-only test.', category='Academic', event_date=date.today() + timedelta(days=11), start_time=time(10), end_time=time(12), venue='Hall B', organizer_name='Campus Team', contact_information='events@test.edu', capacity=20, registration_deadline=date.today() + timedelta(days=5), eligibility='Faculty Only', publication_status='Published', registration_open=True, created_by=admin.id),
            Event(title='Everyone Visibility', description='Everyone test.', category='Academic', event_date=date.today() + timedelta(days=12), start_time=time(10), end_time=time(12), venue='Hall C', organizer_name='Campus Team', contact_information='events@test.edu', capacity=20, registration_deadline=date.today() + timedelta(days=5), eligibility=ELIGIBILITY_OPTIONS[2], publication_status='Published', registration_open=True, created_by=admin.id),
        ]
        db.session.add_all([student, faculty, *events])
        db.session.flush()
        for event in events:
            db.session.add(Registration(user=student, event=event, status='Registered', contact_number=student.contact_number, department=student.department, semester=student.semester, registration_date=datetime.utcnow()))
            db.session.add(Registration(user=faculty, event=event, status='Registered', contact_number=faculty.contact_number, department=faculty.department, registration_date=datetime.utcnow()))
        db.session.commit()
        return student.college_id, faculty.college_id, [event.id for event in events]


@pytest.fixture()
def visibility_data(app, admin_login):
    return seed_role_visibility_data(app)


def login_as(client, college_id):
    client.post('/login', data={'college_id': college_id, 'password': 'campus-pass-123'})


def test_student_sees_only_student_and_everyone_events_in_list_search_home_and_dashboard(client, app, visibility_data):
    student_id, _, event_ids = visibility_data
    login_as(client, student_id)

    listing = client.get('/events')
    assert b'Student Only Visibility' in listing.data
    assert b'Everyone Visibility' in listing.data
    assert b'Faculty Only Visibility' not in listing.data

    searched = client.get('/events?q=Faculty+Only')
    assert b'Faculty Only Visibility' not in searched.data

    home = client.get('/')
    assert b'Faculty Only Visibility' not in home.data

    dashboard = client.get('/dashboard')
    assert dashboard.status_code == 200
    assert b'Faculty Only Visibility' not in dashboard.data
    assert b'<b>2</b>' in dashboard.data
    assert client.get(f'/events/{event_ids[1]}').status_code == 404


def test_faculty_sees_all_events_and_student_only_detail_has_no_register_action(client, visibility_data):
    _, faculty_id, event_ids = visibility_data
    login_as(client, faculty_id)

    listing = client.get('/events')
    for title in (b'Student Only Visibility', b'Faculty Only Visibility', b'Everyone Visibility'):
        assert title in listing.data

    student_only_detail = client.get(f'/events/{event_ids[0]}')
    assert student_only_detail.status_code == 200
    assert b'This event is only available to students.' in student_only_detail.data
    assert b'Save my spot' not in student_only_detail.data

    faculty_dashboard = client.get('/dashboard')
    assert b'<b>3</b>' in faculty_dashboard.data


def test_admin_sees_all_event_types_and_role_specific_navigation(admin_login, visibility_data):
    _, _, event_ids = visibility_data
    response = admin_login.get('/admin/dashboard')
    for label in (b'Explore Events', b'Admin Dashboard', b'Participants', b'Activity Logs', b'Profile', b'Log out'):
        assert label in response.data
    assert b'My Registrations' not in response.data
    assert b'/my-registrations' not in response.data

    listing = admin_login.get('/events')
    for title in (b'Student Only Visibility', b'Faculty Only Visibility', b'Everyone Visibility'):
        assert title in listing.data
    for event_id in event_ids:
        detail = admin_login.get(f'/events/{event_id}')
        assert detail.status_code == 200
        assert b'Save my spot' not in detail.data


def test_student_and_faculty_navigation_has_my_registrations(client, visibility_data):
    student_id, faculty_id, _ = visibility_data
    login_as(client, student_id)
    student_page = client.get('/dashboard')
    for label in (b'Explore Events', b'Dashboard', b'My Registrations', b'Profile', b'Log out'):
        assert label in student_page.data
    assert b'Admin Dashboard' not in student_page.data

    client.post('/logout')
    login_as(client, faculty_id)
    faculty_page = client.get('/dashboard')
    for label in (b'Explore Events', b'Dashboard', b'My Registrations', b'Profile', b'Log out'):
        assert label in faculty_page.data
    assert b'Admin Dashboard' not in faculty_page.data


@pytest.mark.parametrize('role', ['Student', 'Faculty'])
def test_navigation_is_consistent_on_other_pages(client, visibility_data, role):
    student_id, faculty_id, _ = visibility_data
    login_as(client, student_id if role == 'Student' else faculty_id)
    response = client.get('/profile')
    assert b'My Registrations' in response.data
    assert b'Admin Dashboard' not in response.data
