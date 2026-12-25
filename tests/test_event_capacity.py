from datetime import date, time, timedelta

from werkzeug.security import generate_password_hash

from app import Event, Registration, User, db


def create_event_with_registrations(app, capacity, statuses):
    with app.app_context():
        admin = User.query.filter_by(role='Admin').one()
        event = Event(
            title='Capacity Test Event',
            description='Event capacity regression test.',
            category='Academic',
            event_date=date.today() + timedelta(days=10),
            start_time=time(10),
            end_time=time(12),
            venue='Test Hall',
            organizer_name='Campus Team',
            contact_information='events@test.edu',
            capacity=capacity,
            registration_deadline=date.today() + timedelta(days=5),
            eligibility='Everyone (Students + Faculty)',
            publication_status='Published',
            created_by=admin.id,
        )
        db.session.add(event)
        db.session.flush()
        for index, status in enumerate(statuses):
            user = User(
                name=f'Capacity User {index}',
                college_id=f'CAPACITY{index}',
                email=f'capacity{index}@test.edu',
                password_hash=generate_password_hash('capacity-password'),
                role='Student',
                department='Testing',
                contact_number=f'98765432{index:02d}',
            )
            db.session.add(user)
            db.session.flush()
            db.session.add(Registration(
                user_id=user.id,
                event_id=event.id,
                status=status,
                contact_number=user.contact_number,
                department=user.department,
            ))
        db.session.commit()
        return event.id


def edit_event(admin_login, event_id, capacity, title='Capacity Test Event'):
    return admin_login.post(f'/events/{event_id}/edit', data={
        'title': title,
        'description': 'Event capacity regression test.',
        'category': 'Academic',
        'event_date': (date.today() + timedelta(days=10)).isoformat(),
        'start_time': '10:00',
        'end_time': '12:00',
        'venue': 'Test Hall',
        'organizer_name': 'Campus Team',
        'contact_information': 'events@test.edu',
        'capacity': str(capacity),
        'registration_deadline': (date.today() + timedelta(days=5)).isoformat(),
        'eligibility': 'Everyone (Students + Faculty)',
        'fee': 'Free',
        'published': 'y',
    })


def test_rejects_capacity_below_active_registration_count_and_preserves_capacity(admin_login, app):
    event_id = create_event_with_registrations(app, capacity=4, statuses=['Registered', 'Registered'])

    response = edit_event(admin_login, event_id, capacity=1)

    assert response.status_code == 200
    assert b'Capacity cannot be lower than the 2 active registrations.' in response.data
    with app.app_context():
        assert db.session.get(Event, event_id).capacity == 4
        assert Registration.query.filter_by(event_id=event_id, status='Registered').count() == 2


def test_allows_capacity_equal_to_active_registration_count(admin_login, app):
    event_id = create_event_with_registrations(app, capacity=4, statuses=['Registered', 'Registered'])

    response = edit_event(admin_login, event_id, capacity=2)

    assert response.status_code == 302
    with app.app_context():
        assert db.session.get(Event, event_id).capacity == 2


def test_cancelled_registrations_do_not_block_capacity_reduction(admin_login, app):
    event_id = create_event_with_registrations(app, capacity=4, statuses=['Registered', 'Cancelled', 'Cancelled'])

    response = edit_event(admin_login, event_id, capacity=1)

    assert response.status_code == 302
    with app.app_context():
        assert db.session.get(Event, event_id).capacity == 1
        assert Registration.query.filter_by(event_id=event_id, status='Registered').count() == 1
        assert Registration.query.filter_by(event_id=event_id, status='Cancelled').count() == 2


def test_event_edit_still_updates_other_fields_when_capacity_is_valid(admin_login, app):
    event_id = create_event_with_registrations(app, capacity=4, statuses=['Registered', 'Registered'])

    response = edit_event(admin_login, event_id, capacity=3, title='Updated Capacity Event')

    assert response.status_code == 302
    with app.app_context():
        event = db.session.get(Event, event_id)
        assert event.capacity == 3
        assert event.title == 'Updated Capacity Event'
        assert Registration.query.filter_by(event_id=event_id, status='Registered').count() == 2


def test_rejected_capacity_edit_does_not_apply_other_submitted_changes(admin_login, app):
    event_id = create_event_with_registrations(app, capacity=4, statuses=['Registered', 'Registered'])

    response = edit_event(admin_login, event_id, capacity=1, title='Must Not Be Saved')

    assert response.status_code == 200
    with app.app_context():
        event = db.session.get(Event, event_id)
        assert event.capacity == 4
        assert event.title == 'Capacity Test Event'
        assert Registration.query.filter_by(event_id=event_id, status='Registered').count() == 2


def test_registration_capacity_lock_path_restores_cancelled_registration_only_with_room(client, app):
    event_id = create_event_with_registrations(app, capacity=1, statuses=['Cancelled'])
    with app.app_context():
        user = User.query.filter_by(college_id='CAPACITY0').one()
        college_id = user.college_id

    client.post('/login', data={'college_id': college_id, 'password': 'capacity-password'})

    response = client.post(f'/events/{event_id}/register', follow_redirects=True)

    assert response.status_code == 200
    with app.app_context():
        assert Registration.query.filter_by(event_id=event_id, status='Registered').count() == 1
        assert Registration.query.filter_by(event_id=event_id, status='Cancelled').count() == 0
        assert db.session.get(Event, event_id).capacity == 1


def test_event_row_lock_registration_rejects_when_already_at_capacity(client, app):
    event_id = create_event_with_registrations(app, capacity=1, statuses=['Registered'])
    with app.app_context():
        user = User(name='Second User', college_id='CAPACITYNEXT', email='capacitynext@test.edu', password_hash=generate_password_hash('capacity-password'), role='Student', department='Testing', contact_number='9876543299')
        db.session.add(user)
        db.session.commit()
        college_id = user.college_id

    client.post('/login', data={'college_id': college_id, 'password': 'capacity-password'})
    response = client.post(f'/events/{event_id}/register', follow_redirects=True)

    assert b'reached capacity' in response.data
    with app.app_context():
        assert Registration.query.filter_by(event_id=event_id, status='Registered').count() == 1
        assert db.session.get(Event, event_id).capacity == 1
