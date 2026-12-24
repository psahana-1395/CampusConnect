# CampusConnect

CampusConnect is a Flask/MySQL college event discovery and registration platform. Students and faculty can find events, register, cancel, and track their plans. Administrators can publish and manage events, review participants, export CSV reports, and inspect the audit trail.

> This repo follows the PRD stack (Flask, SQLAlchemy, MySQL, HTML/CSS/JavaScript). The approved blueprint supplies the visual direction; it is not a React-only prototype. MVP hosting is local Docker Compose; no cloud deployment or continuous deployment is claimed.

## Features

- Student signup using configurable branch codes and the `YY + SUU + BE + branch + 4 digits` SRN structure; faculty signup using employee ID.
- Werkzeug password hashing, Flask sessions, Flask-WTF CSRF protection, and admin role protection.
- Admin event create/edit/delete, draft/publish, close/open registration, and mark complete.
- Public event listing with title, category, date, and open-spots filters; event details and poster upload (PNG/JPG/WEBP, 3 MB maximum).
- Registration deadline and capacity checks, unique user/event constraint, locked event row during registration, cancellation, and registration history.
- Participant and admin dashboards, participant search, CSV export, and timestamped application logs.
- Pytest suite, Docker Compose with a persistent MySQL volume, and GitHub Actions test/image-build workflow.

## Run locally with Docker Compose

1. Install Docker Desktop or Docker Engine with the Compose plugin.
2. Copy `.env.example` to `.env` and change `SECRET_KEY`, `MYSQL_ROOT_PASSWORD`, `MYSQL_PASSWORD`, and `ADMIN_PASSWORD` to private values. `.env` is ignored by Git. Do not use example values in a shared environment.
3. Start the application and database:

   ```bash
   docker compose up --build -d
   ```

   The web service waits for healthy MySQL and creates the tables automatically. Open `http://localhost:5000`.
4. Create the initial administrator from the environment values in `.env`:

   ```bash
   docker compose exec web flask --app app seed-admin
   ```

   This is a one-time command. It refuses an existing ID/email, and public registration cannot choose Admin.
5. Sign in using `ADMIN_ID` and `ADMIN_PASSWORD`. Create a draft or published event from the admin dashboard.
6. Register as a student using an SRN such as `24SUUBECS1395` (where `CS` is in `BRANCH_CODES`) or select Faculty and enter an employee ID. Explore, register, cancel, and view dashboards.

Stop containers with `docker compose down`. Data persists in the named `mysql_data` volume. To intentionally reset all database data, use `docker compose down -v` (destructive).

### Admin seed environment

The CLI uses `ADMIN_ID`, `ADMIN_EMAIL`, `ADMIN_PASSWORD`, optional `ADMIN_NAME`, and `ADMIN_PHONE`. Configure these in `.env` before seeding. A password of at least 10 characters is required.

## Run tests

The test suite defaults to in-memory SQLite for quick local verification:

```bash
python -m pip install -r requirements.txt
pytest -q
```

For a MySQL-backed run, set `TEST_DATABASE_URL` to a disposable MySQL database. The GitHub Actions workflow provides a MySQL 8 service, runs pytest against it, and builds the Docker image. GitHub Actions runs on push and pull request; there is no deploy job.

## Configuration

| Variable | Purpose |
| --- | --- |
| `SECRET_KEY` | Flask session signing secret; required by Compose |
| `DATABASE_URL` | SQLAlchemy connection string |
| `COLLEGE_NAME` | Branding text |
| `BRANCH_CODES` | Comma-separated SRN branch codes (defaults include CS, EC, IS, AIML, ME, CV, EE) |
| `MYSQL_DATABASE`, `MYSQL_USER`, `MYSQL_PASSWORD`, `MYSQL_ROOT_PASSWORD` | Compose MySQL setup |
| `APP_PORT` | Published local port (default 5000) |
| `ADMIN_ID`, `ADMIN_EMAIL`, `ADMIN_PASSWORD` | One-time admin CLI setup |

## Routes

- Public: `/`, `/events`, `/events/<id>`, `/login`, `/register?role=Student|Faculty`
- Participant: `/dashboard`, `/my-registrations`, POST `/events/<id>/register`, POST `/registrations/<id>/cancel`
- Admin: `/admin/dashboard`, `/events/create`, `/events/<id>/edit`, `/admin/participants`, `/admin/reports/export`, `/admin/logs`

Mutations use POST and CSRF tokens. Access control is enforced in Flask routes, not only in the UI.

## Database schema

Tables: `user`, `event`, `registration`, `application_log`. Registration has a unique constraint on `(user_id, event_id)` and foreign keys. `created_by` references the admin user. `docker compose up` runs `flask init-db` to create schema tables. This MVP uses `db.create_all()`; schema evolution should move to managed migrations before a production rollout.

### ER diagram

```mermaid
erDiagram
  USER ||--o{ REGISTRATION : makes
  EVENT ||--o{ REGISTRATION : receives
  USER ||--o{ EVENT : creates
  USER o|--o{ APPLICATION_LOG : acts
  USER {
    int id PK
    string name
    string college_id UK
    string email UK
    string password_hash
    string role
    string department
    string branch
    int joining_year
    string semester
    string contact_number
  }
  EVENT {
    int id PK
    string title
    string category
    date event_date
    int capacity
    string publication_status
    boolean registrations_open
    int created_by FK
  }
  REGISTRATION {
    int id PK
    int user_id FK
    int event_id FK
    datetime registration_date
    string status
    string contact_number
    string department
    string semester
  }
  APPLICATION_LOG {
    int id PK
    int user_id FK
    string action
    string description
    datetime timestamp
  }
```

## Architecture

```mermaid
flowchart LR
  B[Browser: HTML / CSS / JS] -->|HTTP + CSRF| F[Flask application]
  F --> S[Flask session + role checks]
  F --> O[SQLAlchemy ORM]
  O --> M[(MySQL 8)]
  F --> U[Poster uploads]
  A[GitHub push / PR] --> CI[GitHub Actions]
  CI --> T[Pytest + MySQL service]
  CI --> D[Docker image build]
  C[Docker Compose] --> F
  C --> M
```

## Test cases and recorded status

The automated suite covers:

| Case | Automated coverage | Result in this workspace |
| --- | --- | --- |
| Student registration + password hash | `test_student_registration_and_password_hash` | Pending execution |
| Invalid SRN rejected | `test_invalid_srn_is_rejected` | Pending execution |
| Faculty registration | `test_faculty_registration` | Pending execution |
| Login and admin access protection | `test_login_and_admin_protection` | Pending execution |
| Incorrect password | `test_bad_password_fails` | Pending execution |
| Search/category discovery | `test_public_discovery_search_and_category_filter` | Pending execution |
| Registration / duplicate / cancellation | `test_student_can_register_once_and_cancel` | Pending execution |
| Capacity and deadline restrictions | `test_full_event_rejects_new_registration`, `test_deadline_blocks_registration` | Pending execution |
| Admin create and CSV export | `test_admin_create_and_export_csv` | Pending execution |

The suite is not a claim that production concurrency, a Docker daemon, or GitHub Actions have been exercised. Run the checks in the environment where those services are available and update the table with the actual output.

## Project report (submission-ready outline)

**Problem:** College event details and registration are fragmented across channels; manual attendance lists permit missed and duplicate entries and make capacity tracking difficult.

**Solution:** CampusConnect provides one event catalog, role-specific accounts, constrained registration, participant dashboards, admin event controls, CSV reporting, and an activity log.

**Design:** A Flask server-rendered application uses SQLAlchemy over MySQL. The user/event pair is unique. Registration performs a transaction and locks the event row before capacity evaluation. CSRF protects state changes, sessions carry identity and role, and Werkzeug stores password hashes.

**DevOps:** The Docker Compose app and MySQL services have persistent storage and a database health check. GitHub Actions installs dependencies, runs pytest against MySQL, and verifies a Docker image build. This is CI, not continuous deployment.

**Limitations:** No email, payments, QR check-in, cloud deployment, waitlist, or organizer role. Schema startup currently uses `create_all()` rather than versioned migrations. The posters use local container storage, so a production multi-replica deployment would need shared object storage.

**Conclusion:** The MVP demonstrates the main event lifecycle and reproducible local packaging. Final acceptance should be based on actual test, Compose startup, and CI results in the submission environment.

## PPT outline

1. Title — CampusConnect: College Event Discovery & Registration
2. Problem — fragmented announcements, manual lists, capacity/duplicate issues
3. Objectives and MVP scope — discover, register, manage, report
4. User roles and workflows — student, faculty, admin
5. Architecture — browser → Flask → SQLAlchemy → MySQL; Docker Compose
6. Database/ER diagram — users, events, registrations, application logs
7. Security and reliability — password hash, CSRF, RBAC, unique key, transaction lock
8. DevOps — GitHub Actions pytest + Docker build; local Compose
9. Demonstration — admin seed → publish event → student signup → register/cancel → CSV
10. Testing, limitations, and future work

## Demo evidence checklist

Capture genuine screenshots after running the app: (1) public home/events; (2) student dashboard with a real registration; (3) admin dashboard with a created event; (4) participant directory or downloaded CSV; (5) successful local `docker compose ps` and browser flow; (6) green GitHub Actions run showing pytest and image build. No generated placeholder screenshots are included because evidence must reflect an actual run.

## Security and operations notes

- Never commit `.env`, real secrets, or user uploads.
- Replace the default development config secret before any shared use; Compose requires an explicit secret.
- Keep the MySQL volume and back it up before resets.
- This project is a classroom MVP, not a security-audited production service.
