import pytest
from app import create_app, db, User
from werkzeug.security import generate_password_hash


@pytest.fixture()
def app(tmp_path):
    database = tmp_path / 'test.db'
    app = create_app({'TESTING': True, 'WTF_CSRF_ENABLED': False, 'SQLALCHEMY_DATABASE_URI': f'sqlite:///{database}', 'SECRET_KEY': 'test-key'})
    with app.app_context():
        db.create_all()
        admin = User(name='Test Admin', college_id='ADMIN01', email='admin@test.edu', password_hash=generate_password_hash('strong-test-password'), role='Admin', department='Administration', contact_number='1234567890')
        db.session.add(admin)
        db.session.commit()
    yield app
    with app.app_context():
        db.session.remove()
        db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def admin_login(app):
    admin_client = app.test_client()
    admin_client.post('/login', data={'college_id':'ADMIN01', 'password':'strong-test-password'})
    return admin_client
