from datetime import date, datetime, time, timedelta

import pytest

from app import Event, Registration, User, db


def seed_participant_registrations(app):
    with app.app_context():
        admin = User.query.filter_by(role='Admin').one()
        asha = User(name='Asha Rao', college_id='24SUUBECS1395', email='asha.rao@test.edu', password_hash='unused-test-hash', role='Student', department='Engineering', branch='CS', joining_year=2024, semester='Semester 4', contact_number='9876543210')
        bea = User(name='Bea Lin', college_id='FAC-2201', email='bea.lin@test.edu', password_hash='unused-test-hash', role='Faculty', department='Arts', contact_number='9876543211')
        cara = User(name='Cara West', college_id='24SUUBEIS4002', email='cara.west@test.edu', password_hash='unused-test-hash', role='Student', department='Science', branch='IS', joining_year=2024, semester='Semester 2', contact_number='9876543212')
        unregistered = User(name='Una Registered', college_id='24SUUBEIS4001', email='unregistered@test.edu', password_hash='unused-test-hash', role='Student', department='Science', branch='IS', joining_year=2024, semester='Semester 2', contact_number='9876543213')
        crew_crow = Event(title='CrewCrow', description='CrewCrow registration test.', category='Technical', event_date=date.today() + timedelta(days=10), start_time=time(10), end_time=time(12), venue='Hall A', organizer_name='Tech Club', contact_information='tech@test.edu', capacity=20, registration_deadline=date.today() + timedelta(days=5), created_by=admin.id)
        arts = Event(title='Arts Gathering', description='Arts event', category='Cultural', event_date=date.today() + timedelta(days=12), start_time=time(13), end_time=time(15), venue='Hall B', organizer_name='Arts Club', contact_information='arts@test.edu', capacity=20, registration_deadline=date.today() + timedelta(days=6), created_by=admin.id)
        db.session.add_all([asha, bea, cara, unregistered, crew_crow, arts])
        db.session.flush()
        db.session.add_all([
            Registration(user=asha, event=crew_crow, status='Registered', contact_number=asha.contact_number, department=asha.department, semester=asha.semester, registration_date=datetime.utcnow()),
            Registration(user=bea, event=crew_crow, status='Registered', contact_number=bea.contact_number, department=bea.department, registration_date=datetime.utcnow()),
            Registration(user=bea, event=arts, status='Registered', contact_number=bea.contact_number, department=bea.department, registration_date=datetime.utcnow()),
            Registration(user=cara, event=arts, status='Registered', contact_number=cara.contact_number, department=cara.department, semester=cara.semester, registration_date=datetime.utcnow()),
        ])
        db.session.commit()
        return crew_crow.id, arts.id


@pytest.fixture()
def participant_data(app, admin_login):
    return seed_participant_registrations(app)


def test_search_only_matches_name_college_id_and_email(admin_login, participant_data):
    for term in ('Asha Rao', '24SUUBECS1395', 'asha.rao@test.edu'):
        response = admin_login.get('/admin/participants', query_string={'q': term})
        assert response.status_code == 200
        assert b'Asha Rao' in response.data
        assert b'CrewCrow' in response.data
        assert b'Bea Lin' not in response.data
        assert term.encode() in response.data


def test_event_only_shows_actual_registrants_for_selected_event(admin_login, participant_data):
    event_id, _ = participant_data
    assert event_id == 1
    response = admin_login.get('/admin/participants', query_string={'q': '', 'event': '1'})
    assert response.status_code == 200
    assert b'Asha Rao' in response.data
    assert b'Bea Lin' in response.data
    assert b'Cara West' not in response.data
    assert response.data.count(b'<tr>') == 3
    assert b'value="1" selected' in response.data


def test_search_and_event_filters_work_together(admin_login, participant_data):
    crew_crow_id, arts_id = participant_data
    matching = admin_login.get('/admin/participants', query_string={'q': '24SUUBECS1395', 'event': str(crew_crow_id)})
    assert matching.status_code == 200
    assert b'Asha Rao' in matching.data
    assert b'CrewCrow' in matching.data
    assert b'Bea Lin' not in matching.data

    named = admin_login.get('/admin/participants', query_string={'q': 'Bea Lin', 'event': str(crew_crow_id)})
    assert b'Bea Lin' in named.data
    assert b'CrewCrow' in named.data
    # Arts Gathering appears in the event dropdown but must not appear in participant rows
    tbody_start = named.data.index(b'<tbody>')
    tbody_end = named.data.index(b'</tbody>', tbody_start)
    table_body = named.data[tbody_start:tbody_end]
    assert b'Arts Gathering' not in table_body
    assert table_body.count(b'<tr>') == 1  # Only Bea Lin's CrewCrow registration

    non_matching = admin_login.get('/admin/participants', query_string={'q': 'Asha Rao', 'event': str(arts_id)})
    assert non_matching.status_code == 200
    assert b'No matching registrations found.' in non_matching.data
    assert f'value="{arts_id}" selected'.encode() in non_matching.data


def test_empty_filters_return_all_four_registration_rows(admin_login, participant_data):
    response = admin_login.get('/admin/participants?q=&event=')
    assert response.status_code == 200
    assert response.data.count(b'<tr>') == 5
    assert b'Asha Rao' in response.data
    assert b'Bea Lin' in response.data
    assert b'Cara West' in response.data
    assert b'Una Registered' not in response.data
    assert b'value="" selected' in response.data


def test_csv_export_contains_all_four_correct_registration_records(admin_login, participant_data):
    response = admin_login.get('/admin/reports/export')
    assert response.status_code == 200
    rows = response.get_data(as_text=True).lstrip('\ufeff').splitlines()
    assert len(rows) == 5
    assert 'CrewCrow,Asha Rao,24SUUBECS1395,Student,Engineering,asha.rao@test.edu' in response.get_data(as_text=True)
    assert 'CrewCrow,Bea Lin,FAC-2201,Faculty,Arts,bea.lin@test.edu' in response.get_data(as_text=True)
    assert 'Arts Gathering,Cara West,24SUUBEIS4002,Student,Science,cara.west@test.edu' in response.get_data(as_text=True)


@pytest.mark.parametrize('event_id', ['not-a-number', '999999'])
def test_invalid_event_ids_safely_return_no_registrations(admin_login, participant_data, event_id):
    response = admin_login.get('/admin/participants', query_string={'q': '', 'event': event_id})
    assert response.status_code == 200
    assert b'No matching registrations found.' in response.data
    assert b'Asha Rao' not in response.data
    assert b'Bea Lin' not in response.data
