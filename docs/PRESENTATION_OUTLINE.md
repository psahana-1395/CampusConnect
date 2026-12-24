# CampusConnect — Presentation Content

## Slide 1 — Title
**CampusConnect** — College Event Discovery & Registration Platform. Flask · MySQL · Docker · GitHub Actions.

## Slide 2 — Problem
Announcements are scattered; participants miss events; manual lists produce duplicates and make capacity tracking difficult.

## Slide 3 — Goals and scope
Centralize event discovery, collect reliable registrations, provide role-based management and reports, and demonstrate automated testing/containerization. MVP excludes payment, QR attendance, notifications, cloud deployment, and organizer role.

## Slide 4 — Roles and workflow
- Student: register with configured SRN pattern, discover events, register/cancel, view dashboard.
- Faculty: register with employee ID and use the participant experience.
- Admin: create/edit/publish/close/complete events, inspect participant list, export CSV, inspect logs.

## Slide 5 — System architecture
Browser (HTML/CSS/JS) → Flask sessions/routes → SQLAlchemy → MySQL. Docker Compose packages Flask and MySQL. Use the Mermaid architecture diagram in README.

## Slide 6 — Database / ER model
User has many registrations; Event has many registrations; User (admin) creates events; ApplicationLog records non-sensitive actions. Registration has unique `(user_id,event_id)`.

## Slide 7 — Reliability and security
Werkzeug password hashes; CSRF-protected writes; server-side role checks; environment-driven admin seed; transaction and MySQL event-row lock for capacity; database unique key for duplicates.

## Slide 8 — DevOps
Push/pull request triggers GitHub Actions: Python setup, dependency install, pytest against MySQL service, Docker image build. CI only; no deployment pipeline is configured.

## Slide 9 — Live demo sequence
Seed admin using `.env`; admin creates/publishes event; student creates account and registers; show capacity and dashboard; cancel registration; search participants and export CSV; show Compose containers and green CI run.

## Slide 10 — Test status, limitations, conclusion
Show actual `pytest -q` output and GitHub Actions run only after execution. Discuss `create_all()` schema approach, local poster storage, no deployment, and future migrations/notifications/check-in. Conclude with the operational value of centralized registration.
