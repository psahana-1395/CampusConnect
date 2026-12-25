from app import User, db
from werkzeug.security import check_password_hash


def test_participant_cannot_access_admin_routes(client, app):
    payload = {
        'name': 'Asha Rao',
        'college_id': '24SUUBECS1395',
        'email': 'asha@test.edu',
        'password': 'campus-pass-123',
        'confirm_password': 'campus-pass-123',
        'department': 'Engineering',
        'branch': 'CS',
        'joining_year': '2024',
        'semester': 'Semester 4',
        'contact_number': '9876543210',
    }
    client.post('/register/student', data=payload)
    client.post('/login', data={'college_id': payload['college_id'], 'password': payload['password']})
    assert client.get('/admin/dashboard').status_code == 403
    assert client.get('/admin/participants').status_code == 403
    assert client.post('/events/create').status_code == 403


def test_create_admin_cli_prompts_and_hashes_password(app):
    runner = app.test_cli_runner()
    result = runner.invoke(
        args=['create-admin'],
        input='SEEDADMIN\nseed-admin@test.edu\nA Secure Admin Password 2026!\nA Secure Admin Password 2026!\n',
    )
    assert result.exit_code == 0, result.output
    with app.app_context():
        admin = User.query.filter_by(college_id='SEEDADMIN').one()
        assert admin.role == 'Admin'
        assert admin.password_hash != 'A Secure Admin Password 2026!'
        assert check_password_hash(admin.password_hash, 'A Secure Admin Password 2026!')


def test_admin_cli_rejects_short_password(app):
    result = app.test_cli_runner().invoke(
        args=['create-admin', '--college-id', 'SHORTADMIN', '--email', 'short@test.edu', '--password', 'short'],
        input='short\n',
    )
    assert result.exit_code != 0
    assert 'at least 12 characters' in result.output
    with app.app_context():
        assert User.query.filter_by(college_id='SHORTADMIN').count() == 0
