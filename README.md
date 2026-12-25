# CampusConnect

A college event discovery and registration application built with Flask, Jinja-rendered HTML, CSS, JavaScript, Flask-SQLAlchemy, MySQL, Flask-WTF, and Werkzeug. Students and faculty discover and register for events; administrators manage events, participants, logs, and CSV reports.

## Project structure

```text
app.py                      Flask routes, models, forms, CLI commands
static/                     Responsive stylesheet and small JS interaction
templates/                  Server-rendered pages
tests/                      Pytest workflow, permission, and CLI seed tests
docs/architecture.md        System and ER diagrams
docs/test-cases.md          Test matrix and manual checks
docs/project-report.md      Project report
docs/presentation-outline.md Presentation outline
Dockerfile                  Flask/Gunicorn image
docker-compose.yml          Flask + persistent MySQL services
.github/workflows/ci.yml    Pytest, Docker image build, Trivy scan
```

## Docker Compose setup (recommended)

1. Copy `.env.example` to `.env`. Replace `SECRET_KEY`, `MYSQL_PASSWORD`, and `MYSQL_ROOT_PASSWORD` with unique secrets before running. The sample file deliberately does not provide admin account credentials. Keep `.env` private.
2. Start Flask and MySQL:

   ```bash
   docker compose up --build -d
   ```

3. Create the administrator once. With the example configuration left as-is, the CLI securely prompts for the college ID, email, and password (password input is hidden and confirmed):

   ```bash
   docker compose exec web flask --app app create-admin
   ```

   Optional `ADMIN_COLLEGE_ID`, `ADMIN_EMAIL`, `ADMIN_NAME`, and `ADMIN_PASSWORD` environment variables can be set explicitly in `.env` for a controlled seed. Do not use sample or shared credentials. The password must have at least 12 characters; passwords are stored as Werkzeug hashes. Re-running the seed with a used ID/email is rejected.
4. Open <http://localhost:5000>.
5. Check containers and logs:

   ```bash
   docker compose ps
   docker compose logs -f web
   ```

Stop containers with `docker compose down`. Data persists in the `mysql_data` volume. `docker compose down -v` removes the database volume and all its data.

### Configuring the database URL

Compose constructs `DATABASE_URL` from `MYSQL_USER`, `MYSQL_PASSWORD`, and `MYSQL_DATABASE`, so changing those values in `.env` is sufficient for the Compose path. If your password includes URL-reserved characters, percent-encode it in the generated connection URL or use a URL-safe password.

## Local Python development without Docker

Use Python 3.12+, install `requirements.txt`, and configure `SECRET_KEY` plus `DATABASE_URL` to point at a MySQL service reachable from the host. SQLite is used by the isolated automated tests. With environment variables configured, initialize the schema and run the CLI seed:

```bash
flask --app app init-db
flask --app app create-admin
flask --app app run --debug
```

Run automated tests:

```bash
pytest -q
```

## Roles and validation

- Student SRN format is `YY` + `SUU` + `BE` + configured branch + four digits, e.g. `24SUUBECS1395`.
- Branch allowlist is configured with comma-separated `BRANCH_CODES` (default: `CS,EC,IS,AIML,ME,CV,EEE`).
- Faculty uses a unique employee ID containing letters, digits, or hyphens.
- Public registration can create only Student or Faculty accounts; Admin is CLI-seeded.
- Password hashing, server-side role checks, sessions, and Flask-WTF CSRF protection are used.

## Implemented functionality

- Published-event listing, title search, category and availability filters, event details.
- Admin event create/edit/delete (active registrations prevent delete), publish/unpublish, close/reopen registration, and completion status.
- Student/faculty registrations, duplicate prevention, deadline and capacity checks, cancellation, and registration history.
- Participant profile/dashboard; admin statistics, participant search/filter, CSV export, and activity logs.
- App request-size cap and category-based event visuals.

## DevOps

GitHub Actions runs Pytest, builds the Docker image, then runs an informational Trivy scan (`exit-code: 0`). It does not publish or deploy the application. Compose uses MySQL with a health check and a persistent named volume. The app currently initializes tables with `flask --app app init-db` / the seed command's `create_all`; versioned migrations are not included.

## Database schema

SQLAlchemy defines `user`, `event`, `registration`, and `application_log`. College ID and email are unique; `(user_id, event_id)` is unique. See [`docs/architecture.md`](docs/architecture.md) for diagrams.

## Manual demonstration checklist

1. Seed admin, sign in, create and publish a capacity-one event.
2. Register a student and search/filter the event.
3. Verify a second participant is refused at capacity; cancel the first and verify capacity is restored.
4. Verify expired deadline, duplicate registration, participant and admin permissions.
5. Check participant list, CSV download, and admin activity log.
6. Restart the web service and verify database persistence; inspect the GitHub Actions run after pushing.

## Known gaps

- Event poster upload is absent (category artwork is used), so secure upload validation is not exercised.
- Participant dashboard shows registration records and an upcoming-events count, but does not render a distinct upcoming-events list despite the PRD asking for one.
- No dedicated mobile app, notifications, cloud deployment, or versioned schema migrations.
- Docker Compose startup and MySQL-backed workflows must be verified in an environment with Docker. Pytest uses SQLite and does not prove MySQL-specific locking/driver behavior.
- Screenshots and CI run evidence must be captured from real executions; this repository does not fabricate them.

See `docs/verification-report.md` for the current audit and the exact distinction between code review and runtime-verified results.
