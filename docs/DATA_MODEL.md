# Data model

The schema is managed in the TiDB Cloud SQL editor. `tests/fixtures/schema.sql` is a copy used only by the integration tests, so keep it in step with production when you change tables.

```mermaid
erDiagram
    USERS ||--o{ ROADMAPS : owns
    ROADMAPS ||--o{ MILESTONES : contains

    USERS {
        int id PK
        varchar full_name
        varchar email UK
        varchar password_hash
        timestamp created_at
        timestamp last_visit_at
    }
    ROADMAPS {
        int id PK
        int user_id FK
        varchar career_goal
        varchar domain
        varchar current_skill_level
        text skill_gap_summary
        int total_weeks
        boolean is_feasible
        boolean is_pinned
        text feasibility_reasoning
        timestamp last_accessed_at
    }
    MILESTONES {
        int id PK
        int roadmap_id FK
        int week_number
        varchar topic
        text key_objective
        text task
        varchar difficulty
        int estimated_hours
        json resources
        boolean is_completed
    }
```

## Rules enforced in code
- **Cascade deletes:** deleting a user removes their roadmaps, and deleting a roadmap removes its milestones.
- **Sequential unlock:** week N is locked until week N-1 is completed. This is computed on read, never stored.
- **Ownership:** every roadmap and milestone query filters by the signed-in user's id.
- **Unfeasible roadmaps:** kept for 72 hours, then removed when the user next logs in.
