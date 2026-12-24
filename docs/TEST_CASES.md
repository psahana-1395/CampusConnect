# CampusConnect Test Cases

| ID | Scenario | Automated test | Expected behavior | Execution status |
|---|---|---|---|---|
| AUTH-01 | Student valid registration | `test_student_registration_and_password_hash` | Student stored with Werkzeug hash; redirect to login | Not run in this workspace |
| AUTH-02 | Malformed SRN | `test_invalid_srn_is_rejected` | Error shown; no user saved | Not run in this workspace |
| AUTH-03 | Faculty signup | `test_faculty_registration` | Faculty account created | Not run in this workspace |
| AUTH-04 | Correct login | `test_login_and_admin_protection` | Session starts and participant dashboard redirect | Not run in this workspace |
| AUTH-05 | Invalid password | `test_bad_password_fails` | Login rejected with generic error | Not run in this workspace |
| AUTH-06 | Student requests admin page | `test_login_and_admin_protection` | Access denied/redirect | Not run in this workspace |
| EVENT-01 | Search and category filter | `test_public_discovery_search_and_category_filter` | Matching published event appears | Not run in this workspace |
| REG-01 | Successful registration | `test_student_can_register_once_and_cancel` | Registration stored as Registered | Not run in this workspace |
| REG-02 | Duplicate registration | `test_student_can_register_once_and_cancel` | Existing active registration remains; duplicate refused | Not run in this workspace |
| REG-03 | Cancellation | `test_student_can_register_once_and_cancel` | Status becomes Cancelled and capacity restores | Not run in this workspace |
| REG-04 | Capacity reached | `test_full_event_rejects_new_registration` | Additional participant refused | Not run in this workspace |
| REG-05 | Expired deadline | `test_deadline_blocks_registration` | Registration refused | Not run in this workspace |
| ADMIN-01 | Create and publish event | `test_admin_create_and_export_csv` | Published event saved and visible | Not run in this workspace |
| REPORT-01 | Export CSV | `test_admin_create_and_export_csv` | Admin receives `text/csv` response | Not run in this workspace |
| OPS-01 | Docker image build | GitHub Actions `Build Docker image` | Image builds successfully | Not run in this workspace |
| OPS-02 | MySQL persistence / Compose startup | Manual run described in README | App and DB healthy; records persist after web restart | Not run in this workspace |

## Results
No test result is claimed here because Python test execution and Docker/GitHub-hosted CI were not available as workspace verification actions. Run the test suite and Compose workflow in a machine with Python/Docker and record the resulting output before submission.
