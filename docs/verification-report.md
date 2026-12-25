# CampusConnect runtime verification report

**Verification session outcome: blocked by execution environment.** The available app workspace tools can inspect and edit files but do not provide a shell, Python process runner, Docker client, or access to a GitHub Actions run. Therefore no Pytest/Docker/Flask command could be started in this session. This report records that limitation instead of treating source inspection as runtime success.

## Actual execution record

| Requested check | Command / action | Actual result |
|---|---|---|
| Existing Pytest suite | `pytest -q` | **Not executed** — no command runner available. No process output or exit code exists. |
| Docker image | `docker build -t campusconnect:verify .` | **Not executed** — Docker client unavailable in this interface. No build result exists. |
| Compose + MySQL | `docker compose up --build -d` | **Not executed** — Docker Compose unavailable. No containers were started. |
| DB connectivity/persistence | query through app, restart web, inspect DB | **Not executed** — requires running MySQL/Compose. |
| Admin seed/login | `docker compose exec web flask --app app create-admin` and browser login | **Not executed** — no running app/container. |
| Student/faculty account flows | browser/test client | **Not executed**. |
| Event CRUD, publish, registration, cancellation, capacity, duplicate | browser/test client | **Not executed**. |
| GitHub Actions | inspect workflow file | **Static configuration review only**; no workflow run or GitHub run output available. |

There are **no test pass counts, failure outputs, build logs, database query results, screenshots, or workflow results** to report. No commands were claimed as successful.

## Static configuration review (not runtime verification)

- `Dockerfile` uses Python 3.12 slim, installs `requirements.txt`, copies the Flask app/templates/static, and runs Gunicorn as a non-root user.
- `docker-compose.yml` configures the Flask service and MySQL 8.4, waits on a MySQL health check, creates the MySQL named volume, and composes `DATABASE_URL` from `.env` values.
- `app.py` configures Flask-SQLAlchemy and PyMySQL, has an `init-db` CLI command, and the admin seed command calls `db.create_all()`.
- `.env.example` has no admin account ID, email, or password values. Admin seeding prompts when optional `ADMIN_*` variables are absent. The seed enforces 12+ password characters, checks duplicate ID/email, and stores a Werkzeug password hash.
- `.github/workflows/ci.yml` is configured for pushes and pull requests to main/master, installs Python requirements, runs `pytest -q --cov=app --cov-report=term-missing`, builds a Docker image, then runs Trivy with `exit-code: '0'` (informational scan). YAML was reviewed as text; GitHub did not execute it here.

## Feature coverage present in source; runtime unverified

- Student registration validates configured SRN branch format; faculty registration validates employee ID; both use password hashing and session login/logout.
- Admin-only route decorators cover dashboard, event management, participant search/export, and logs. Registration cancellation checks record ownership or Admin role.
- Event create/edit/delete safeguards, publish toggle, registration close/reopen, and event completion routes exist.
- Public event listing supports title/category/availability filtering and detail pages.
- Registration checks publication/closure, deadline, existing registration, and capacity. A `(user_id, event_id)` unique constraint is declared and MySQL event row locking is used by the registration handler.
- Tests in `tests/` cover a subset of registration, roles, CLI seeding, event updates, deadline, capacity, cancellation, and CSV flows. These tests have not been executed and do not prove MySQL concurrency behavior.

## Known PRD gaps (not runtime failures)

1. Event poster upload and safe image validation are absent; category artwork is used instead.
2. Participant dashboard shows an upcoming-event count but does not render the distinct upcoming-events list required by the PRD.
3. No simultaneous MySQL registration test is present.
4. Schema creation uses `create_all`; versioned migrations are absent.
5. Real browser screenshots and CI run evidence are absent.
6. Existing React/Vite preview remains a separate starter and is not the Flask application runtime.

## Failed tests and fixes

No test was executed, so no test pass/fail result is claimed. The registration capacity bug was fixed by adding a SQLAlchemy helper that counts `Registration` rows for the existing `event_id` with `status='Registered'`. The discovery availability filters and Jinja event-count global now use that helper consistently, and the registration test asserts the active count remains one after success, duplicate attempt, and full-capacity rejection. Event eligibility has also been changed to controlled choices with role enforcement and legacy-text normalization; eligibility test cases were added, but remain unexecuted.

## Exact local verification commands

Run from the repository root on a machine with Docker Compose and Python/Pytest available.

```bash
cp .env.example .env
```

Edit `.env` and replace `SECRET_KEY`, `MYSQL_PASSWORD`, and `MYSQL_ROOT_PASSWORD` with unique values, then:

```bash
docker compose up --build -d
docker compose ps
docker compose exec web flask --app app create-admin
```

Complete the interactive admin prompts. Visit `http://localhost:5000`. Run the test suite (in a Python environment with `requirements.txt` installed):

```bash
pytest -q
```

Useful persistence checks:

```bash
docker compose exec web flask --app app init-db
docker compose restart web
docker compose ps
docker compose logs --tail=100 web db
```

Then repeat sign-in and inspect existing events/registrations in the UI. Stop without deleting data:

```bash
docker compose down
```

`docker compose down -v` deletes the MySQL volume and data; do not use for a persistence check.

## Acceptance status

**Runtime acceptance remains unverified.** Run the commands above, save actual outputs, fix any failures, and then update this report with exit codes/results. Do not mark the app or its CI successful based on this static review.
