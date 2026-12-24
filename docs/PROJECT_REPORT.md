# CampusConnect — Project Report

## Abstract
CampusConnect is a college event discovery and registration platform. It brings published events, student/faculty registration, capacity-aware booking, organizer administration, participant reports, and an audit trail into one browser application.

## Problem statement
Event announcements are distributed across chat groups, social media, notice boards, and departments. Manual sign-up lists make it difficult to keep participant records accurate, prevent duplicate sign-ups, and enforce a seat limit.

## Objectives
- Centralize college event information and search.
- Give students/faculty an authenticated registration history.
- Let admins manage publication and lifecycle of events.
- Protect user records and enforce registration constraints.
- Demonstrate automated testing, containerization, and CI.

## Scope
The MVP includes student/faculty signup, admin seeding, session login, role-protected event management, discovery filters, register/cancel, dashboards, participant search, CSV, logging, Docker Compose, pytest, and GitHub Actions. Payments, QR attendance, email, cloud hosting, organizers, and Kubernetes are excluded.

## Architecture and implementation
The browser renders Flask/Jinja HTML and CSS with small JavaScript enhancements. Flask handles validation, authorization, sessions, and routing. Flask-SQLAlchemy models users, events, registrations, and logs in MySQL. Registration uses a unique `(user_id,event_id)` key and locks the event row in MySQL while checking active count and inserting, serializing bookings for capacity enforcement. Docker Compose runs Flask and MySQL with persistent data; GitHub Actions runs tests and a Docker image build.

## Security
Passwords use Werkzeug hashing; public signup accepts only Student or Faculty. Admin accounts are created from environment variables through a one-time CLI command. Mutating forms use Flask-WTF CSRF tokens. Routes check roles server-side. Uploaded poster size is capped and accepted extensions are limited to PNG/JPG/WEBP. No passwords are written to activity logs. Production operators should set a strong `SECRET_KEY`, database credentials, HTTPS, backups, and security headers.

## Database entities
- **User:** unique college ID and email, hashed password, role, department, and participant identity details.
- **Event:** event schedule, place, capacity, publication/lifecycle status, and creator.
- **Registration:** user/event foreign keys, participant details, status, timestamp, and unique user/event constraint.
- **ApplicationLog:** nullable actor, action, description, timestamp.

See the ER diagram in the repository README.

## Verification status
The repository includes tests for account registration, invalid SRN, faculty signup, auth/access control, event filtering, duplicate registration, cancellation, capacity, deadline, admin creation, and CSV output. Test results are intentionally not stated as passing until the suite has actually run. The README records the test matrix and evidence steps.

## Limitations and future work
This MVP uses `create_all()` rather than a versioned migration system. It uses local poster files, not shared storage, and does not provide cloud deployment. Production-hardening next steps include managed migrations, stronger form/email validation, image content decoding, rate limiting, database backups, secure cookie configuration for HTTPS, and end-to-end browser testing. Future product features can include email notices, waitlists, QR check-in, and event organizer assignments.

## Conclusion
CampusConnect implements the central event lifecycle and supplies a reproducible local container workflow plus CI definition. Acceptance should be confirmed by running pytest and Compose and observing a successful Actions job in the target GitHub repository.
