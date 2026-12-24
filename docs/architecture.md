# CampusConnect diagrams

## System architecture

```mermaid
flowchart LR
  B[Browser: HTML / CSS / JavaScript] -->|HTTP + signed session + CSRF token| F[Flask application / Jinja templates]
  F -->|SQLAlchemy ORM| DB[(MySQL 8.4)]
  F -->|standard application logging| L[Container stdout / Flask logs]
  subgraph Compose network
    F
    DB
  end
  V[(Persistent mysql_data volume)] --- DB
  GH[GitHub push / pull request] --> CI[GitHub Actions]
  CI --> T[Pytest with temporary SQLite]
  CI --> I[Docker image build]
  I --> S[Trivy image scan]
```

## Entity relationship diagram

```mermaid
erDiagram
  USERS ||--o{ REGISTRATIONS : creates
  EVENTS ||--o{ REGISTRATIONS : receives
  USERS ||--o{ EVENTS : creates
  USERS ||--o{ APPLICATION_LOGS : generates
  USERS {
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
    datetime created_at
  }
  EVENTS {
    int id PK
    string title
    text description
    string category
    date event_date
    time start_time
    time end_time
    string venue
    int capacity
    date registration_deadline
    string publication_status
    boolean registration_open
    string event_status
    int created_by FK
  }
  REGISTRATIONS {
    int id PK
    int user_id FK
    int event_id FK
    datetime registration_date
    string status
    string contact_number
    string department
    string semester
    string user_event_unique UK
  }
  APPLICATION_LOGS {
    int id PK
    int user_id FK
    string action
    string description
    datetime timestamp
  }
```

## Database initialization

`flask --app app init-db` creates the SQLAlchemy schema. Compose waits for MySQL readiness before starting Flask. The `mysql_data` named volume retains database state across container recreation.
