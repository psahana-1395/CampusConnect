# PPT outline: CampusConnect

1. **Title** — CampusConnect, College Event Discovery and Management; team and course details.
2. **Problem** — Event information is fragmented; manual registration lists cause missed updates, duplicates, and capacity uncertainty.
3. **Objectives and scope** — Centralized discovery, role-based access, safe registration, reporting, and reproducible local deployment.
4. **Users and workflows** — Student and faculty participants; administrator management and reporting.
5. **System architecture** — Browser → Flask/Jinja → SQLAlchemy → MySQL; Compose and CI (see `architecture.md`).
6. **Data model** — Users, Events, Registrations, Application Logs; unique college IDs and user-event registration constraint.
7. **Security** — Werkzeug hashing, session auth, role checks, CSRF, environment configuration, admin CLI setup, validation.
8. **Feature walkthrough** — Browse/filter, event detail, register/cancel, participant dashboard, admin CRUD and CSV export.
9. **Testing** — Pytest cases for auth, event CRUD, filtering, capacity, deadline, cancellation, dashboards, export; insert actual run output.
10. **DevOps pipeline** — GitHub Actions installs dependencies, runs tests, builds Docker image, performs Trivy scan.
11. **Demo and evidence** — Capture your actual browser screens and successful Actions run after executing locally; use `docs/test-cases.md` checklist.
12. **Conclusion and future work** — MVP outcomes; future notifications, attendance, organizer role, deployment, and migrations.

Evidence checklist (capture locally; no fabricated screenshots are included): homepage, registration/login, event listing and detail, registration confirmation, participant dashboard, admin dashboard, participant CSV, Compose services, successful CI run.
