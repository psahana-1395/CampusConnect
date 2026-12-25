from datetime import date, datetime, time, timedelta

import pytest
from werkzeug.security import generate_password_hash

from app import ELIGIBILITY_OPTIONS, Event, Registration, User, db


@pytest.mark.parametrize('eligibility', ELIGIBILITY_OPTIONS)
def test_event_form_stores_only_controlled_eligibility_values(admin_login, app, eligibility):
    response = admin_login.post('/events/create', data={
        'title': f'Eligibility {eligibility}',
        'description': 'Eligibility test event.',
        'category': 'Academic',
        'event_date': (date.today() + timedelta(days=10)).isoformat(),
        'start_time': '10:00',
        'end_time': '12:00',
        'venue': 'Test Hall',
        'organizer_name': 'Campus Team',
        'contact_information': 'events@test.edu',
        'capacity': '10',
        'registration_deadline': (date.today() + timedelta(days=5)).isoformat(),
        'eligibility': eligibility,
        'fee': 'Free',
        'published': 'y',
    })
    assert response.status_code == 302
    with app.app_context():
        event = Event.query.filter_by(title=f'Eligibility {eligibility}').one()
        assert event.eligibility == eligibility


def test_legacy_eligibility_is_normalized_for_edit_and_details(admin_login, app):
    with app.app_context():
        admin = User.query.filter_by(role='Admin').one()
        event = Event(title='Legacy Eligibility Event', description='Legacy record remains intact.', category='Academic', event_date=date.today() + timedelta(days=10), start_time=time(10), end_time=time(12), venue='Test Hall', organizer_name='Campus Team', contact_information='events@test.edu', capacity=10, registration_deadline=date.today() + timedelta(days=5), eligibility='Open to all', publication_status='Published', created_by=admin.id)
        db.session.add(event)
        db.session.commit()
        event_id = event.id

    edit_page = admin_login.get(f'/events/{event_id}/edit')
    eligibility_select = edit_page.data.split(b'id="eligibility"', 1)[1].split(b'</select>', 1)[0]
    assert b'Everyone (Students + Faculty)' in eligibility_select
    assert b'selected' in eligibility_select
    detail_page = admin_login.get(f'/events/{event_id}')
    assert b'Everyone (Students + Faculty)' in detail_page.data

    updated = admin_login.post(f'/events/{event_id}/edit', data={
        'title': 'Legacy Eligibility Event',
        'description': 'Legacy record remains intact.',
        'category': 'Academic',
        'event_date': (date.today() + timedelta(days=10)).isoformat(),
        'start_time': '10:00',
        'end_time': '12:00',
        'venue': 'Test Hall',
        'organizer_name': 'Campus Team',
        'contact_information': 'events@test.edu',
        'capacity': '10',
        'registration_deadline': (date.today() + timedelta(days=5)).isoformat(),
        'eligibility': 'Faculty Only',
        'fee': 'Free',
        'published': 'y',
    })
    assert updated.status_code == 302
    with app.app_context():
        event = db.session.get(Event, event_id)
        assert event.title == 'Legacy Eligibility Event'
        assert event.description == 'Legacy record remains intact.'
        assert event.eligibility == 'Faculty Only'


@pytest.mark.parametrize(
    ('eligibility', 'role', 'allowed'),
    [
        ('Student Only', 'Student', True),
        ('Student Only', 'Faculty', False),
        ('Faculty Only', 'Student', False),
        ('Faculty Only', 'Faculty', True),
        ('Everyone (Students + Faculty)', 'Student', True),
        ('Everyone (Students + Faculty)', 'Faculty', True),
    ],
)
def test_registration_enforces_event_eligibility(client, app, eligibility, role, allowed):
    with app.app_context():
        admin = User.query.filter_by(role='Admin').one()
        user = User(name=f'Test {role}', college_id='ELIGIBILITY1', email='eligibility@test.edu', password_hash=generate_password_hash('campus-pass-123'), role=role, department='Testing', contact_number='9876543210')
        event = Event(title='Role-gated Event', description='Eligibility test event.', category='Academic', event_date=date.today() + timedelta(days=10), start_time=time(10), end_time=time(12), venue='Test Hall', organizer_name='Campus Team', contact_information='events@test.edu', capacity=10, registration_deadline=date.today() + timedelta(days=5), eligibility=eligibility, publication_status='Published', registration_open=True, created_by=admin.id)
        db.session.add_all([user, event])
        db.session.commit()
        event_id = event.id
        college_id = user.college_id

    client.post('/login', data={'college_id': college_id, 'password': 'campus-pass-123'})
    if allowed:
        response = client.post(f'/events/{event_id}/register', follow_redirects=True)
        assert b'Registration confirmed' in response.data
    else:
        response = client.post(f'/events/{event_id}/register', follow_redirects=False)
        assert response.status_code == 302
        with client.session_transaction() as session:
            flashes = session.get('_flashes', [])
            expected_text = 'only available to students' if eligibility == 'Student Only' else 'only available to faculty'
            assert any(expected_text in msg for _, msg in flashes)
    with app.app_context():
        registrations = Registration.query.filter_by(event_id=event_id, status='Registered').count()
    if allowed:
        assert registrations == 1
    else:
        assert registrations == 0


def test_legacy_open_to_all_event_allows_both_existing_roles(client, app):
    with app.app_context():
        admin = User.query.filter_by(role='Admin').one()
        student = User(name='Legacy Student', college_id='LEGACYSTUDENT', email='legacy.student@test.edu', password_hash=generate_password_hash('campus-pass-123'), role='Student', department='Testing', contact_number='9876543210')
        faculty = User(name='Legacy Faculty', college_id='LEGACYFACULTY', email='legacy.faculty@test.edu', password_hash=generate_password_hash('campus-pass-123'), role='Faculty', department='Testing', contact_number='9876543211')
        event = Event(title='Old Open Event', description='Existing event text remains supported.', category='Academic', event_date=date.today() + timedelta(days=10), start_time=time(10), end_time=time(12), venue='Test Hall', organizer_name='Campus Team', contact_information='events@test.edu', capacity=10, registration_deadline=date.today() + timedelta(days=5), eligibility='Open to all', publication_status='Published', registration_open=True, created_by=admin.id)
        db.session.add_all([student, faculty, event])
        db.session.commit()
        event_id = event.id
        student_id, faculty_id = student.college_id, faculty.college_id

    client.post('/login', data={'college_id': student_id, 'password': 'campus-pass-123'})
    student_response = client.post(f'/events/{event_id}/register', follow_redirects=True)
    client.post('/logout')
    client.post('/login', data={'college_id': faculty_id, 'password': 'campus-pass-123'})
    faculty_response = client.post(f'/events/{event_id}/register', follow_redirects=True)

    assert b'Registration confirmed' in student_response.data
    assert b'Registration confirmed' in faculty_response.data
    with app.app_context():
        event = db.session.get(Event, event_id)
        assert event.title == 'Old Open Event'
        assert event.eligibility == 'Open to all'
        assert Registration.query.filter_by(event_id=event_id, status='Registered').count() == 2
