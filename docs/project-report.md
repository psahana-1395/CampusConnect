# CampusConnect — Project report

## Abstract
CampusConnect is a college event discovery, registration, and management system. Students and faculty create role-specific accounts, explore published events, register within deadlines and available capacity, and manage their registrations. Administrators publish and maintain events, inspect participant records, and export CSV reports.

## Problem and objectives
College event details are distributed across informal channels and participant lists are often managed manually. CampusConnect centralizes event information, registration records, capacity checks, dashboards, and reporting while demonstrating practical testing and container-based development operations.

## Design
The browser renders server-side Jinja HTML with responsive CSS and small JavaScript interactions. Flask owns validation, sessions, role checks, and workflow logic. SQLAlchemy models four core entities in MySQL. Public registration only creates Student or Faculty accounts; an environment-driven Flask CLI command creates an administrator. Flask-WTF protects state-changing forms against CSRF. Passwords are Werkzeug hashes.

## Main modules
- Student/faculty registration and session login/logout.
- Public search, category and availability filters, event details.
- Admin event CRUD, publish/unpublish, close/reopen registration, completion status.
- Registration, duplicate and deadline safeguards, cancellation and history.
- Participant dashboard, admin statistics, participant filtering and CSV export.
- Activity log, Docker Compose deployment, Pytest, GitHub Actions and Trivy scan.

## Data integrity and security
College ID and email are unique; registrations have a unique user/event constraint. Capacity checks are performed inside a database transaction after acquiring an event row lock on databases that support `FOR UPDATE`. Request forms use CSRF tokens and server-side validators. Admin privileges are not selectable during public signup. Secrets are injected through environment configuration. A 4 MiB request-size limit is set. Logs contain activity descriptions but not credentials.

## DevOps
Docker Compose runs a non-root Flask container and MySQL 8.4 with health checks and a named persistent volume. GitHub Actions runs Pytest, builds the Docker image, and performs an informational Trivy scan. The project is not continuously deployed; the initial target is local demonstration.

## Limitations and next steps
The MVP intentionally excludes payments, notifications, QR attendance, organizer roles, and cloud deployment. Poster upload and migration tooling are not included; event cards use category artwork. For production, add managed migrations, TLS termination, stronger operational monitoring, backup policy, and a reviewed deployment strategy.

## Verification
Use `docs/test-cases.md` for automated and manual scenarios. Record actual results from Pytest and the Compose demonstration before submitting a final report; no unexecuted check should be represented as passing.
