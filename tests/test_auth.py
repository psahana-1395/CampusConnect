from campusconnect.models import User
from campusconnect.extensions import db


def test_student_registration_and_password_hash(client, app):
    response = client.post("/register?role=Student", data={"role":"Student", "name":"Alex Chen", "college_id":"24SUUBECS1234", "email":"alex@test.edu", "department":"Computing", "contact_number":"1234567890", "branch":"CS", "joining_year":"2024", "semester":"4", "password":"secure-pass", "confirm_password":"secure-pass"}, follow_redirects=True)
    assert response.status_code == 200
    assert b"account is ready" in response.data
    with app.app_context():
        user = User.query.filter_by(college_id="24SUUBECS1234").one()
        assert user.password_hash != "secure-pass"
        assert user.role == "Student"


def test_invalid_srn_is_rejected(client, app):
    response = client.post("/register", data={"role":"Student", "name":"Alex", "college_id":"INVALID", "email":"alex@test.edu", "department":"CS", "contact_number":"1234567890", "branch":"CS", "joining_year":"2024", "semester":"4", "password":"secure-pass", "confirm_password":"secure-pass"}, follow_redirects=True)
    assert b"SRN must follow" in response.data
    with app.app_context():
        assert User.query.count() == 0


def test_faculty_registration(client, app):
    response = client.post("/register?role=Faculty", data={"role":"Faculty", "name":"Dr. Rao", "college_id":"EMP-205", "email":"rao@test.edu", "department":"Physics", "contact_number":"1234567890", "password":"secure-pass", "confirm_password":"secure-pass"}, follow_redirects=True)
    assert b"account is ready" in response.data
    with app.app_context():
        assert User.query.filter_by(role="Faculty").count() == 1


def test_login_and_admin_protection(client, app, records):
    response = client.post("/login", data={"college_id":"24SUUBECS1395", "password":"password123"})
    assert response.status_code == 302 and response.headers["Location"].endswith("/dashboard")
    with client.session_transaction() as sess:
        sess.clear()
    denied = client.get("/admin/dashboard")
    assert denied.status_code == 302
    with app.app_context():
        assert db.session.get(User, records["student"]).role == "Student"


def test_bad_password_fails(client, records):
    response = client.post("/login", data={"college_id":"24SUUBECS1395", "password":"wrong"}, follow_redirects=True)
    assert b"incorrect" in response.data
