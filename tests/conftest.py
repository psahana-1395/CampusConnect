import os
import pytest
from werkzeug.security import generate_password_hash
from campusconnect import create_app
from campusconnect.extensions import db
from campusconnect.models import User, Event
from datetime import date, time, timedelta


@pytest.fixture()
def app():
    application = create_app({"TESTING": True, "WTF_CSRF_ENABLED": False,
                             "SQLALCHEMY_DATABASE_URI": os.environ.get("TEST_DATABASE_URL", "sqlite:///:memory:"),
                             "SECRET_KEY": "test-secret", "BRANCH_CODES": ["CS", "EC"]})
    with application.app_context():
        db.create_all()
        yield application
        db.session.remove()
        db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def records(app):
    with app.app_context():
        admin = User(name="Admin", college_id="ADMIN1", email="admin@test.edu", password_hash=generate_password_hash("long-password"), role="Admin", department="Admin", contact_number="5555555555")
        student = User(name="Student One", college_id="24SUUBECS1395", email="student@test.edu", password_hash=generate_password_hash("password123"), role="Student", department="Computing", branch="CS", joining_year=2024, semester="4", contact_number="5555555556")
        db.session.add_all([admin, student])
        db.session.flush()
        event = Event(title="Campus Hack Night", description="Build something useful.", category="Technical", event_date=date.today() + timedelta(days=10), start_time=time(17), end_time=time(20), venue="Innovation Hall", organizer_name="Tech Society", contact_information="tech@test.edu", capacity=1, registration_deadline=date.today() + timedelta(days=5), eligibility="All", rules="", fee="Free", publication_status="Published", created_by=admin.id)
        db.session.add(event)
        db.session.commit()
        return {"admin": admin.id, "student": student.id, "event": event.id}


def login_as(client, user_id, role):
    with client.session_transaction() as sess:
        sess["user_id"] = user_id
        sess["role"] = role
