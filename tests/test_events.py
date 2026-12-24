from datetime import date, timedelta
from campusconnect.extensions import db
from campusconnect.models import Event, Registration
from tests.conftest import login_as


def test_public_discovery_search_and_category_filter(client, records):
    response = client.get("/events?q=Hack&category=Technical")
    assert response.status_code == 200 and b"Campus Hack Night" in response.data
    assert b"not-real" not in client.get("/events?q=not-real").data


def test_student_can_register_once_and_cancel(client, app, records):
    login_as(client, records["student"], "Student")
    response = client.post(f"/events/{records['event']}/register", follow_redirects=True)
    assert response.status_code == 200 and b"Registration confirmed" in response.data
    duplicate = client.post(f"/events/{records['event']}/register", follow_redirects=True)
    assert b"already registered" in duplicate.data
    with app.app_context():
        registration = Registration.query.one()
        registration_id = registration.id
        assert registration.status == "Registered"
    client.post(f"/registrations/{registration_id}/cancel", follow_redirects=True)
    with app.app_context():
        assert Registration.query.one().status == "Cancelled"
        assert db.session.get(Event, records["event"]).spots_left == 1


def test_full_event_rejects_new_registration(client, app, records):
    login_as(client, records["student"], "Student")
    client.post(f"/events/{records['event']}/register")
    with app.app_context():
        second = db.session.get(Event, records["event"])
        from campusconnect.models import User
        second_user = User(name="Student Two", college_id="24SUUBECS1396", email="two@test.edu", password_hash="hashed", role="Student", department="Computing", branch="CS", joining_year=2024, semester="4", contact_number="5555555557")
        db.session.add(second_user)
        db.session.commit()
        second_user_id = second_user.id
    with client.session_transaction() as sess:
        sess["user_id"], sess["role"] = second_user_id, "Student"
    response = client.post(f"/events/{records['event']}/register", follow_redirects=True)
    assert b"reached capacity" in response.data


def test_deadline_blocks_registration(client, app, records):
    with app.app_context():
        event = db.session.get(Event, records["event"])
        event.registration_deadline = date.today() - timedelta(days=1)
        db.session.commit()
    login_as(client, records["student"], "Student")
    response = client.post(f"/events/{records['event']}/register", follow_redirects=True)
    assert b"deadline has passed" in response.data


def test_admin_create_and_export_csv(client, app, records):
    login_as(client, records["admin"], "Admin")
    response = client.post("/events/create", data={"title":"New Culture Fest", "description":"A campus celebration", "category":"Cultural", "event_date":(date.today()+timedelta(days=20)).isoformat(), "registration_deadline":(date.today()+timedelta(days=10)).isoformat(), "start_time":"10:00", "end_time":"13:00", "capacity":"40", "venue":"Quad", "organizer_name":"Arts Club", "contact_information":"arts@test.edu", "publish":"1"}, follow_redirects=True)
    assert b"Event created successfully" in response.data
    assert client.get("/admin/reports/export").headers["Content-Type"].startswith("text/csv")
    with app.app_context():
        assert Event.query.filter_by(title="New Culture Fest", publication_status="Published").count() == 1
