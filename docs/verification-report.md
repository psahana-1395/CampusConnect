# CampusConnect verification status

## Runtime limitation

This workspace does not expose a Python/test process runner, shell, Docker client, or connection to the application's MySQL database. For that reason I could not execute tests, inspect live MySQL rows, or validate the UI against a known live registration. No runtime outcome is claimed. The filter/role tests below use explicitly seeded temporary SQLite records, not live campus data.

## Code changes in this pass

- `/admin/participants` starts from actual `Registration` rows joined to `User` and `Event`, searches name, college ID, and email using `ilike`, applies an optional event ID filter, handles malformed IDs as an empty result, and uses `distinct()`.
- The shared base navigation now branches on the existing `User.role`: Admin gets Explore Events, Admin Dashboard, Participants, Activity Logs, Profile, Log out; Student/Faculty get Explore Events, Dashboard, My Registrations, Profile, Log out.
- Student visibility excludes normalized `Faculty Only` events from home, event listing/search, detail route, dashboard counts/registration history, and My Registrations. Faculty can see all published events including Student Only, but the detail page shows the student-only notice and no Register action. Admin event views remain unrestricted.
- The registration route enforces existing role/eligibility rules on the server before insertion while retaining publication, open-registration, deadline, duplicate, and capacity checks.

## Test coverage added or present (not executed here)

- `tests/test_participant_filters.py`: search by name, SRN/college ID, email, event-only, combined filters, empty filters, invalid event IDs, and accounts without registrations.
- `tests/test_visibility_and_navigation.py`: Student/Faculty/Admin event visibility, student search/home/dashboard visibility, faculty Student Only detail and no register action, and role-specific navigation on dashboard/profile pages.
- `tests/test_event_eligibility.py`: all eligibility choices, legacy values, and six student/faculty eligibility registration combinations.
- `tests/test_app.py`: existing core registration, duplicate prevention, capacity, cancellation, deadline, and event workflows.

**Executed tests: none.** There are no pass/fail counts or actual output logs. To run the full suite in a Python environment with requirements installed:

```bash
pytest -q
```

The new focused set can be run with:

```bash
pytest -q tests/test_participant_filters.py tests/test_visibility_and_navigation.py tests/test_event_eligibility.py
```

## Live MySQL data validation

Not performed: no MySQL connection is available in this workspace. To verify a known real registration after starting Compose, sign in as Admin, use `/admin/participants`, search that participant's ID/email and select the event; independently confirm the same `registration.user_id` and `registration.event_id` via the MySQL application's normal inspection process. The seeded test records only validate expected query behavior, not the current production/local database contents.

## Prior known application gaps

Event poster upload/validation and versioned DB migrations remain outside this pass. No schema or data migration was run or added.

## Acceptance status

Source changes and focused tests are present, but the requested full runtime verification remains incomplete until the test commands and live MySQL checks are actually run.
