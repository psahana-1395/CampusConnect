# CampusConnect

A desktop-first college event discovery and registration system built with Flask, Jinja HTML, CSS, JavaScript, SQLAlchemy, MySQL, Flask-WTF, and Werkzeug. Student and faculty accounts discover and register for events; administrators manage events, participants, activity logs, and CSV reports.

## Project structure

```text
app.py                     Flask routes, models, forms, CLI commands
static/style.css           Responsive CampusConnect design system
static/app.js              Small interaction enhancements
templates/                 Server-rendered pages
 tests/                    Pytest workflows and fixtures
docs/architecture.md       Mermaid system and ER diagrams
docs/test-cases.md         Test matrix and demonstration checks
docs/project-report.md     Project report
docs/presentation-outline.md PPT outline
Dockerfile                 Production Flask image
docker-compose.yml         Flask + persistent MySQL services
.github/workflows/ci.yml   Pytest, image build, Trivy scan
```

## Run with Docker Compose

1. Copy `.env.example` to `.env` and set a unique `SECRET_KEY`, `MYSQL_PASSWORD`, and `MYSQL_ROOT_PASSWORD`. For the admin password, choose at least 12 characters. Keep `.env` private; it is ignored by Docker builds.
2. Start the app and database:

   ```bash
   docker compose up --build -d
   ```

3. Create an administrator (the provided `.env` values are used by the command):

   ```bash
   docker compose exec web flask --app app create-admin
   ```

   The command refuses to create duplicate IDs/emails and enforces a 12-character minimum. You can override prompts with `ADMIN_COLLEGE_ID`, `ADMIN_EMAIL`, `ADMIN_NAME`, and `ADMIN_PASSWORD` in `.env`.
4. Open <http://localhost:5000>.
5. Inspect service health and logs:

   ```bash
   docker compose ps
   docker compose logs -f web
   ```

Stop services using `docker compose down`. Data persists in the `mysql_data` named volume. `docker compose down -v` deletes the database volume; use that only when intentionally resetting all database data.

## Local Python development (without Docker)

Use Python 3.12+, install `requirements.txt`, and configure `SECRET_KEY` and a `DATABASE_URL` for a MySQL service (SQLite is also supported for development/tests). Initialize schema and seed admin:

```bash
flask --app app init-db
flask --app app create-admin
flask --app app run --debug
```

The included test suite uses temporary SQLite databases, so it does not require MySQL:

```bash
pytest -q
```

## Accounts and validation

- Student registration accepts `YY` + `SUU` + `BE` + a configured branch + four digits, e.g. `24SUUBECS1395`. Configure allowed branch codes in `BRANCH_CODES` (comma-separated; default `CS,EC,IS,AIML,ME,CV,EEE`).
- Faculty registration uses a unique Employee ID (letters, digits, and hyphens).
- Public registration never allows the Admin role.
- Passwords are Werkzeug hashes; sessions are cleared at logout.
- Event-changing and registration forms include CSRF protection.

## Features

- Public event search by title, category filter, and availability filter.
- Event detail pages, capacity display, date/time/location/eligibility/rules.
- Admin create/edit/delete, publish/unpublish, close/reopen registration, and mark completed.
- Student/faculty registration, duplicate prevention, deadline and capacity checks, cancellation, and registration history.
- Participant dashboard and profile; admin statistics and recent activity.
- Admin participant search/filter, CSV export, and activity log.
- Basic activity logging without passwords or authentication secrets.

## DevOps

GitHub Actions (`.github/workflows/ci.yml`) runs Pytest, builds the Docker image, and executes an informational Trivy scan. It does **not** publish or deploy the app; the MVP is local Docker Compose only.

## Database schema

SQLAlchemy creates four tables: `user`, `event`, `registration`, and `application_log`. `college_id` and email are unique; `(user_id, event_id)` is unique for registrations. See the Mermaid ER diagram in [`docs/architecture.md`](docs/architecture.md).

## Demonstration steps

1. Seed admin and sign in using the ID and password configured in `.env`.
2. Create an event with a capacity of one and publish it.
3. Register as a student using a valid configured SRN; search/filter the event and save a spot.
4. Attempt another registration, then cancel the first registration and confirm capacity is available again.
5. Sign in as a second participant and verify the capacity restriction.
6. Use admin Participants to search/filter; download the CSV report and inspect Activity logs.
7. Restart only the application container and verify the event still exists; confirm GitHub Actions status after pushing to GitHub.

For complete test cases, diagram source, report, and slide content, see `docs/`.

## Known limitations

The PRD's MVP core is implemented. Poster upload is not implemented; event cards use styled category artwork. Schema setup uses SQLAlchemy `create_all` rather than versioned migrations. No production hosting/deployment is configured. Automated test results and pipeline screenshots must be captured from actual runs; none are fabricated in this repository. MySQL supports the event row lock used to serialize capacity checks; SQLite tests verify application workflows but do not simulate concurrent MySQL transactions.
