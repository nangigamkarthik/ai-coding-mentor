# CodeMentor AI — Database Architecture & Schema Documentation

## 1. Overview & Technology Decision

- **Database Engine**: PostgreSQL 16 (Relational + JSONB support)
- **ORM**: SQLAlchemy 2.0 (Modern Declarative Mapped Column syntax + AsyncIO)
- **Async Driver**: `asyncpg` (Production) / `aiosqlite` (Isolated in-memory test suites)
- **Migration Engine**: Alembic (Async workflow support)
- **Design Pattern**: Repository Pattern (`BaseRepository[Model]`, `ProjectRepository`, `ReviewRepository`, `FindingRepository`)

---

## 2. Entity Relationship Diagram (ERD)

```text
               +-------------------+
               |       users       |
               +-------------------+
                 | 1           1 |
                 |             |
                 | N           | N
        +----------------+   +-------------------+
        |    projects    |   |   conversations   |
        +----------------+   +-------------------+
          | 1          1 |             | 1
          |            |               |
          | N          | N             | N
   +--------------+  +-----------+   +-----------+
   | repositories |  |  reviews  |   | messages  |
   +--------------+  +-----------+   +-----------+
                       | 1   1 |
                       |     |
               +-------+     +-------+
               | 1                   | 1
               | 1                   | N
      +------------------+     +---------------+
      | code_submissions |     |   findings    |
      +------------------+     +---------------+
                               | 1
                               | N
                         +---------------+
                         |  agent_runs   |
                         +---------------+
```

---

## 3. Core Tables & Schema Specifications

### `users`
| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | `VARCHAR(36)` | PK | UUID string |
| `email` | `VARCHAR(255)` | Unique, Indexed, Not Null | User login email |
| `password_hash` | `VARCHAR(255)` | Not Null | Argon2 / Bcrypt password hash |
| `display_name` | `VARCHAR(100)` | Not Null | Full display name |
| `skill_level` | `VARCHAR(50)` | Not Null, Default: `INTERMEDIATE` | `BEGINNER`, `INTERMEDIATE`, `EXPERT` |
| `is_active` | `BOOLEAN` | Not Null, Default: `true` | Account active status |
| `created_at` | `TIMESTAMPTZ` | Not Null | Record creation timestamp |
| `updated_at` | `TIMESTAMPTZ` | Not Null | Last update timestamp |

### `projects`
| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | `VARCHAR(36)` | PK | UUID string |
| `user_id` | `VARCHAR(36)` | FK(`users.id` ON DELETE CASCADE), Indexed | Owner user ID |
| `name` | `VARCHAR(100)` | Not Null | Project name |
| `description` | `TEXT` | Nullable | Detailed description |
| `primary_language` | `VARCHAR(50)` | Not Null, Default: `python` | Target language |
| `created_at` | `TIMESTAMPTZ` | Not Null | Timestamp |
| `updated_at` | `TIMESTAMPTZ` | Not Null | Timestamp |

### `reviews`
| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | `VARCHAR(36)` | PK | Review UUID |
| `project_id` | `VARCHAR(36)` | FK(`projects.id` ON DELETE SET NULL), Indexed | Optional project container |
| `repository_id` | `VARCHAR(36)` | FK(`repositories.id` ON DELETE SET NULL), Indexed | Optional repo association |
| `user_id` | `VARCHAR(36)` | FK(`users.id` ON DELETE SET NULL), Indexed | Initiating user |
| `status` | `VARCHAR(50)` | Not Null, Default: `QUEUED`, Indexed | Review lifecycle state |
| `language` | `VARCHAR(50)` | Not Null, Default: `python` | Code language |
| `commit_sha` | `VARCHAR(40)` | Nullable | Git commit hash |
| `overall_score` | `FLOAT` | Nullable | Aggregate quality score (0–100) |
| `score_correctness` | `FLOAT` | Nullable | Correctness dimension score |
| `score_security` | `FLOAT` | Nullable | Security dimension score |
| `score_maintainability`| `FLOAT` | Nullable | Maintainability dimension score |
| `score_testing` | `FLOAT` | Nullable | Testing dimension score |
| `started_at` | `TIMESTAMPTZ` | Nullable | Pipeline start timestamp |
| `completed_at` | `TIMESTAMPTZ` | Nullable | Pipeline completion timestamp |
| `created_at` | `TIMESTAMPTZ` | Not Null | Timestamp |
| `updated_at` | `TIMESTAMPTZ` | Not Null | Timestamp |

### `code_submissions`
| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | `VARCHAR(36)` | PK | UUID string |
| `review_id` | `VARCHAR(36)` | FK(`reviews.id` ON DELETE CASCADE), Unique, Indexed | 1:1 with Review |
| `source_code` | `TEXT` | Not Null | Full submitted source code |
| `language` | `VARCHAR(50)` | Not Null, Default: `python` | Language tag |
| `file_path` | `VARCHAR(255)` | Not Null, Default: `main.py` | Virtual file path |
| `created_at` | `TIMESTAMPTZ` | Not Null | Timestamp |

### `findings`
| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | `VARCHAR(36)` | PK | Finding UUID |
| `review_id` | `VARCHAR(36)` | FK(`reviews.id` ON DELETE CASCADE), Indexed | Parent review |
| `category` | `VARCHAR(50)` | Not Null, Indexed | `QUALITY`, `BUG`, `SECURITY`, `TESTING` |
| `title` | `VARCHAR(255)` | Not Null | Concise finding title |
| `severity` | `VARCHAR(20)` | Not Null, Indexed | `CRITICAL`, `HIGH`, `MEDIUM`, `LOW`, `INFO` |
| `confidence` | `VARCHAR(20)` | Not Null | `HIGH`, `MEDIUM`, `LOW` |
| `file_path` | `VARCHAR(255)` | Not Null | Affected file |
| `line_start` | `INTEGER` | Not Null | Starting line number (1-based) |
| `line_end` | `INTEGER` | Not Null | Ending line number (1-based) |
| `evidence` | `TEXT` | Not Null | AST / static scanner / code evidence |
| `description` | `TEXT` | Not Null | Detailed explanation |
| `impact` | `TEXT` | Not Null | Engineering impact |
| `recommendation` | `TEXT` | Not Null | Actionable fix advice |
| `learning_concept`| `VARCHAR(255)` | Not Null, Indexed | Concept for RAG educational link |
| `source_rule` | `VARCHAR(100)` | Not Null | E.g. `Bandit: B608`, `Ruff: F401` |
| `detected_by` | `VARCHAR(100)` | Not Null | E.g. `SecurityAgent` |
| `verified_by` | `VARCHAR(100)` | Nullable | E.g. `VerificationAgent` |
| `verification_status`| `VARCHAR(20)` | Not Null, Default: `CONFIRMED` | `CONFIRMED`, `REJECTED`, `UNCERTAIN` |
| `created_at` | `TIMESTAMPTZ` | Not Null | Timestamp |

### `agent_runs`
Tracks telemetry and token usage per specialist agent execution:
- `id`, `review_id`, `agent_type`, `status` (`SUCCESS`, `PARTIAL`, `FAILED`, `TIMEOUT`), `latency_ms`, `token_usage`, `model`, `error`, `created_at`.

### `learning_progress`
Tracks developer mastery over engineering concepts:
- `id`, `user_id`, `concept`, `proficiency_score` (0.0–1.0), `review_count`, `last_reviewed_at`.

---

## 4. Migrations Guide (Alembic)

### Running Migrations
```bash
# Apply migrations to database
alembic upgrade head

# Rollback last migration
alembic downgrade -1
```
