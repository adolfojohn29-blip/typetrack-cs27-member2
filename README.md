# 1. TypeTrack — CS-27

**Typing Speed and Accuracy Trainer**

ELEC4 Python Case Study Project  
Pangasinan State University  
BSIT IV — First Semester, SY 2026–2027  
Instructor: Carl Gustaf Patrik B. Ferrer  
Case Study: CS-27 — Typing Speed and Accuracy Trainer  
Live URL: Pending deployment (proposed: `https://typetrack-cs27.onrender.com`, not verified)  
Local URL: `http://127.0.0.1:8000`

![Python](https://img.shields.io/badge/Python-3.11%2B-blue)
![Flask](https://img.shields.io/badge/Framework-Flask-green)
![Tests](https://img.shields.io/badge/Backend_tests-115_passed-brightgreen)
![Status](https://img.shields.io/badge/Status-In%20Development-yellow)

TypeTrack is a Python-based web application designed to help students improve typing speed and accuracy through practice exercises, timed tests, error analysis, progress tracking, and class leaderboards.

**Development checkpoint: December 4, 2026.** The backend foundation is implemented and locally tested (commit `978fdcd`). The full application is not yet complete. Planned features below follow the CS-27 System Design Blueprint v1.0, subject to group approval.

## 2. Problem Statement, Objectives, and Intended Users

### Problem Statement
Many IT and computing students struggle to maintain both high typing speed (WPM) and accuracy when writing code or technical documentation under time pressure. TypeTrack aims to offer structured error diagnostics, classroom-level progress tracking, and vocabulary support for academic practice.

### Objectives
- Provide timed practice with curated passages (30, 60 or 120 seconds), plus comparable 60-second ranked tests.
- Compute server-side corrected WPM, keystroke accuracy and character error counts through a six-stage Python pipeline.
- Store and visualize individual progress trends, weak-key analytics and class leaderboards.
- Expose a REST-style API backed by SQLite locally and proposed PostgreSQL in production, with role-based access.

### Intended Users
- **Students (`student`):** Take timed tests, review character errors, look up unfamiliar words and track personal progress.
- **Instructors (`instructor`):** Manage classrooms and practice passages, monitor class performance and export authorized reports.

## 3. Features and Screenshots

### Development status
- [x] Requirements analysis and design baseline drafted
- [x] Flask foundation, nine database tables and migrations
- [x] Student registration, login/logout and instructor CLI provisioning
- [x] Role and ownership authorization; CSRF protection
- [x] Classroom creation, enrollment and member listing
- [x] Practice text CRUD, filtering, pagination and benchmark protection
- [x] Initial sample data, idempotent seeding and verification
- [x] Local authentication rate limiting and production configuration tests
- [x] Foundation automated tests (115 passed)
- [x] Typing engine, processing pipeline and dictionary integration
- [ ] Progress dashboard, charts, reports and class leaderboards
- [ ] Frontend, `/pipeline`, `/architecture` and `/compare` pages
- [x] Historical fixture seed and local typing pipeline tests
- [ ] Reviewed PRs, frontend integration and deployment
- [ ] Presentation and defense

### Development evidence
| Feature | Screenshot |
|---|---|
| Database tables | [03_database_tables.png](docs/screenshots/03_database_tables.png) |
| Registration | [07_registered_student.png](docs/screenshots/07_registered_student.png) |
| Instructor provisioning | [16_instructor_account_created.png](docs/screenshots/16_instructor_account_created.png) |
| Classroom creation | [18_instructor_classroom_created.png](docs/screenshots/18_instructor_classroom_created.png) |
| Student enrollment | [19_live_student_enrollment.png](docs/screenshots/19_live_student_enrollment.png) |
| Classroom security | [20_live_classroom_security.png](docs/screenshots/20_live_classroom_security.png) |
| Passage creation | [22_practice_text_created.png](docs/screenshots/22_practice_text_created.png) |
| Passage modification | [23_practice_text_updated.png](docs/screenshots/23_practice_text_updated.png) |
| Passage authorization | [24_practice_text_security.png](docs/screenshots/24_practice_text_security.png) |
| Passage deletion | [25_practice_text_deleted.png](docs/screenshots/25_practice_text_deleted.png) |
| Fixed benchmarks | [26_fixed_benchmark_passages.png](docs/screenshots/26_fixed_benchmark_passages.png) |
| Seed verification | [27_seed_verification.png](docs/screenshots/27_seed_verification.png) |
| Security tests | [28_security_test_results.png](docs/screenshots/28_security_test_results.png) |
| Final foundation tests | [29_final_backend_test_results.png](docs/screenshots/29_final_backend_test_results.png) |
| Typing test workspace, dashboard, pipeline | Pending screenshots |

All current development evidence is in [docs/screenshots/](docs/screenshots/). These are backend development screenshots, not evidence of a completed graphical interface.

## 4. Tech Stack

| Layer | Technology | Status |
|---|---|---|
| Language and runtime | Python 3.11+ target; development uses 3.13.15 | Local verified |
| Web framework | Flask 3.1.3 | Implemented |
| Database | SQLite / proposed PostgreSQL | SQLite verified; PostgreSQL pending |
| ORM and migrations | Flask-SQLAlchemy 3.1.1, SQLAlchemy 2.1.9, Flask-Migrate 4.1.0, Alembic | Implemented |
| Authentication and security | Flask-Login, Flask-WTF, Werkzeug | Implemented foundation |
| Frontend | HTML5, CSS3, vanilla JavaScript, Jinja, Mermaid | Planned |
| Data visualization | Matplotlib | Planned |
| Testing | Python unittest and unittest.mock | Implemented foundation |
| External API | Free Dictionary API | Planned integration |
| Hosting | Render / Gunicorn and Neon PostgreSQL | Proposed; not deployed |

The installed package versions are recorded in [requirements.txt](requirements.txt). Run `python -m pip list` to inspect the environment. The pinned packages were tested in the developer's environment; compatibility with every Python 3.11+ version and a fresh clone has not yet been independently verified. Production drivers and server packages are pending integration.

## 5. System Architecture

The current working foundation is Flask routes → services → SQLAlchemy models → SQLite. The interactive architecture page (`docs/architecture.html` and `/architecture`) is planned, not yet implemented.

```mermaid
flowchart TB
    U["Users: Student & Instructor (Browser)"] -->|Local HTTP / future HTTPS| H["Delivery: Flask local / planned Render and Gunicorn"]
    H --> FE["Frontend: planned templates, CSS, JS, Mermaid"]
    FE -->|REST API /api/*| BE["Flask routes and services; planned typing pipeline"]
    U -->|Current JSON API| BE
    BE -->|SQL / ORM| DB[("SQLite / planned PostgreSQL")]
    BE -.->|Planned HTTPS GET and cache| EXT["Free Dictionary API"]
```

The diagram combines verified foundation layers and planned integration layers. Member 3 will complete the interactive diagram, deployment/process flows and responsive architecture page.

## 6. Processing Pipeline

The same six stages process authorized web submissions, fictional CLI files and historical seed fixtures.

```mermaid
flowchart LR
    A[Acquire] --> B[Validate] --> C[Clean] --> D[Process]
    D --> E[(Store)] --> F[Serve]
    B -->|Invalid| X[Log failure and skip remaining stages]
```

| Stage / module | Input | Output |
|---|---|---|
| Acquire — `pipeline/acquire.py` | HTTP envelope or fixture | Authorized attempt context and immutable target |
| Validate — `pipeline/validate.py` | Attempt context | Validated sequence, timing and events, or error |
| Clean — `pipeline/clean.py` | Validated events | Replayed buffer, counts and error dictionary; preserve scored spaces |
| Process — `pipeline/process.py` | Replay and elapsed time | Score result and rank eligibility |
| Store — `pipeline/store.py` | Score result | Atomic persisted result and errors |
| Serve — `pipeline/serve.py` | Persisted result | Authorized JSON and report links |

See [the pipeline guide](docs/pipeline.md) for the request contract, stage logging and CLI. The live Pipeline page is pending.

## 7. Course Topics Map

| Syllabus topic | Current code evidence |
|---|---|
| Basic elements, variables, data types, arithmetic | `scripts/seed.py` — `seed_memberships()` |
| Strings, selection and loops | `services/text_service.py` — `validate_text()`; `scripts/seed.py` — `seed_users()` |
| Lists, tuples and dictionaries | `scripts/seed.py` — `TOPICS`, `PASSAGE_TEMPLATES`; `routes/auth.py` — rate-limit buckets |
| Functions, modules and sets | `services/text_service.py` — `DIFFICULTIES`, `list_texts()`; `models/`, `routes/`, `services/` |
| Exceptions | `exceptions.py` — `ApiError`; `routes/auth.py` — `register_auth()` |
| OOP and inheritance | `models/user.py` — `User`; `models/practice_text.py` — `PracticeText`, `archive()`; SQLAlchemy model inheritance |
| Polymorphism and custom exceptions | `pipeline/base.py` and the six stage subclasses |
| JSON and file I/O | `pipeline/run.py` — fixture reader and result writer |
| Testing | `tests/` — unittest test cases |
| Git and GitHub | Feature branches, meaningful commits and planned reviewed PRs |

Full syllabus coverage is pending. Recursive report aggregation and course-specific protected/private attributes must be mapped to actual implemented functions, not merely proposed filenames. The final group must review all syllabus items against the instructor guide.

## 8. RESTful API

Current API base: `/api`. The table describes implemented endpoints; request/response examples show shapes and illustrative values, not additional live test evidence. JSON error format: `{"error":"message","code":"stable_code"}`.

| Method | Path | Request example | Success response example | Role |
|---|---|---|---|---|
| GET | `/api/health` | — | 200 `{"status":"ok","database":"connected"}` | Public |
| GET | `/api/auth/csrf` | — | 200 `{"csrf_token":"..."}` | Public |
| POST | `/api/users` | `{"full_name":"Demo Student","email":"demo@example.com","password":"<private>"}` | 201 `{"id":1,"full_name":"Demo Student","role":"student"}` | Public, student only |
| POST | `/api/auth/login` | `{"email":"demo@example.com","password":"<private>"}` | 200 `{"id":1,"full_name":"Demo Student","role":"student"}` | Public |
| POST | `/api/auth/logout` | `{}` | 204 empty | Authenticated |
| GET | `/api/me` | — | 200 `{"id":1,"full_name":"Demo Student","role":"student"}` | Authenticated |
| GET | `/api/classes` | — | 200 paginated `items` containing authorized classes | Authenticated |
| POST | `/api/classes` | `{"class_name":"Typing Class","section":"DEMO"}` | 201 class ID, name, section and private join code | Instructor |
| POST | `/api/class-memberships` | `{"join_code":"<private>"}` | 201 `{"id":61,"class_id":21,"student_id":1}` | Student |
| GET | `/api/classes/{id}/members` | — | 200 paginated `items` with student_id and full_name | Class owner |
| GET | `/api/practice-texts` | Query: `difficulty=beginner` | 200 paginated passage summaries | Authenticated |
| GET | `/api/practice-texts/{id}` | — | 200 id, title, content, difficulty, active and benchmark flags | Authorized user |
| POST | `/api/practice-texts` | `{"title":"Practice","content":"Regular typing practice improves accuracy.","difficulty":"beginner"}` | 201 passage summary and Location header | Instructor |
| PUT | `/api/practice-texts/{id}` | Same full fields as POST | 200 updated passage with content | Owner of non-benchmark |
| DELETE | `/api/practice-texts/{id}` | No body | 204 unused text deleted, or 200 `{"id":31,"is_active":false}` if referenced | Owner of non-benchmark |

- Use `Content-Type: application/json` for POST/PUT and `X-CSRFToken` on state-changing requests. Obtain a fresh CSRF token after login and keep the session cookie.
- Pagination returns `items`, `page`, `per_page`, `total`; defaults are 1 and 20, maximum page size 100.
- Practice text filters: `difficulty=beginner|intermediate|advanced`, `mode=practice|ranked`, `scope=all|owned` (owned for instructors; not combined with ranked). The ranked list contains active benchmarks.
- Expected errors include 400 invalid input/CSRF, 401 unauthenticated, 403 forbidden, 404 missing/inaccessible, 409 conflict, 413 oversized request, 415 incorrect content type, 429 throttled, and 503 database unavailable.
- The [pipeline guide](docs/pipeline.md) describes the implemented attempt, pipeline and dictionary endpoints. Analytics/report endpoints are pending.

## 9. External APIs

| API | Link | Purpose | API key |
|---|---|---|---|
| Free Dictionary API | https://dictionaryapi.dev/ | Word definitions for typing-related learning | No API key |

Dictionary lookups use a persistent cache, throttling, response limits and fallback to stale definitions during provider failures. The automated tests mock provider responses.

## 10. Installation and Run (Local)

Windows PowerShell, from a fresh clone:

```powershell
git clone https://github.com/JesseZero2/typetrack-cs27.git
cd typetrack-cs27
# Until the foundation PR is merged:
git switch feature/project-foundation
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pip list
Copy-Item .env.example .env
python -c "import secrets; print(secrets.token_hex(32))"
```

Put the generated random value in `SECRET_KEY` in the private `.env` file. Leave `APP_ENV=development` and `DATABASE_URL` blank for local SQLite. Choose a private demo password of 12–128 characters or enter it interactively when seeding. Do not overwrite an existing `.env` when updating a clone.

```powershell
python -m flask --app app db upgrade
python -m scripts.seed
python -m scripts.verify_seed
python -m unittest discover -s tests -v
python -m flask --app app run --port 8000
```

Open http://127.0.0.1:8000 and http://127.0.0.1:8000/api/health. The current server returns JSON, not a completed UI. Stop it with Ctrl+C. Run `python -m pipeline.run` to replay the local practice fixture after seeding.

## 11. Environment Variables

See [.env.example](.env.example). Store actual values privately.

| Variable | Purpose / local default |
|---|---|
| `APP_ENV` | `development`; use `production` only with appropriate hosting |
| `SECRET_KEY` | Required private random Flask session signing secret |
| `DATABASE_URL` | Empty for local SQLite (`sqlite:///typing_trainer.db`, in Flask instance directory); production requires PostgreSQL |
| `DEMO_PASSWORD` | Private seed-account password; blank prompts interactively in local development |
| `DICTIONARY_API_BASE_URL` | `https://api.dictionaryapi.dev/api/v2/entries/en` |

Do not commit `.env`, private database files, real passwords, join codes or session tokens. Existing seed account passwords are not replaced by reseeding.

## 12. Database Schema and Sample Data

### Database schema (nine tables)

```mermaid
erDiagram
    USERS ||--o{ CLASSES : owns
    USERS ||--o{ CLASS_MEMBERSHIPS : enrolls
    CLASSES ||--o{ CLASS_MEMBERSHIPS : includes
    USERS ||--o{ PRACTICE_TEXTS : creates
    USERS ||--o{ TYPING_ATTEMPTS : performs
    CLASSES o|--o{ TYPING_ATTEMPTS : associates
    PRACTICE_TEXTS ||--o{ TYPING_ATTEMPTS : references
    TYPING_ATTEMPTS ||--o{ CHARACTER_ERRORS : records
    USERS o|--o{ PIPELINE_RUNS : initiates
    TYPING_ATTEMPTS o|--o{ PIPELINE_RUNS : associates
    PIPELINE_RUNS ||--o{ PIPELINE_STAGE_LOGS : contains
    DICTIONARY_CACHE {
        string word PK
    }
```

Simplified logical ERD based on Blueprint v1.0, pages 9–12: not a full column-level schema. Models and migrations are the physical schema source of truth. Review the full ERD during integration.

| Table | Purpose | Verified foundation seed count |
|---|---|---:|
| `users` | Student and instructor accounts | 20 students + 20 instructors |
| `classes` | Instructor-owned classrooms | 20 |
| `class_memberships` | Enrollments | 60 |
| `practice_texts` | Passages and fixed benchmarks | 30 |
| `typing_attempts` | Assessments and immutable snapshots | Historical fixtures pending |
| `character_errors` | Expected/actual character counts | Historical fixtures pending |
| `pipeline_runs` | Pipeline execution records | Real fixture runs pending |
| `pipeline_stage_logs` | Per-stage evidence | Real fixture logs pending |
| `dictionary_cache` | Dictionary responses | Real lookups pending |

Counts describe the fictional seed subset, not all local records. Separate manually created demo users/classes may exist. Group historical data must be generated through the working engine, not invented database rows. Blueprint targets: 120 completed fixture attempts, at least 240 grouped error rows, 120 real pipeline runs and 720 stage logs. The dictionary cache is populated only through real lookups.

### Fixed benchmarks (included in the 30 passages)

| Difficulty | Key | Revision |
|---|---|---:|
| Beginner | `cs27-beginner` | 1 |
| Intermediate | `cs27-intermediate` | 1 |
| Advanced | `cs27-advanced` | 1 |

### Historical typing fixtures

Run `python -m scripts.seed --typing` and `python -m scripts.verify_seed --typing` for 120 completed fictional attempts, 240 grouped character errors, 120 pipeline runs and 720 stage logs.

### Seed and test accounts

```powershell
python -m scripts.seed
python -m scripts.verify_seed
python -m scripts.provision_instructor
```

| Role | Example fictional seed account | Password |
|---|---|---|
| Student | `seed.student01@example.com` | Configured when seeding; shared privately |
| Instructor | `seed.instructor01@example.com` | Configured when seeding; shared privately |

Public registration cannot create instructors. Authorized maintainers use the provisioning CLI. Seed accounts are fictional and passwords are hashed. No actual passwords in this README.

## 13. Testing

```powershell
python -m unittest discover -s tests -v
python -m scripts.verify_seed
```

Verified December 4, 2026 at backend commit `978fdcd`:

- 115 automated tests passed, no failures or errors, in 94.113 seconds.
- 20/20 foundation seed verification checks passed.
- Local live authentication, classroom and practice text workflows exercised.
- Tests cover model constraints, registration, sessions, roles, ownership, CRUD, archiving, seeding, benchmark metadata, CSRF and authentication throttling/configuration.

![Final backend tests](docs/screenshots/29_final_backend_test_results.png)

See [test-results.txt](docs/test-results.txt). The Member 2 transcript contains the combined suite and the [pipeline guide](docs/pipeline.md) documents fixture replay. Live dictionary, frontend integration and hosted persistence are pending.

## 14. Deployment

Proposed: Render free web service with durable Neon PostgreSQL storage, subject to account/provider checks. The proposed URL is not confirmed live.

- Planned build: install pinned dependencies, including the future production driver and Gunicorn.
- Planned start: apply migrations, run controlled repeatable seed, and serve the Flask application factory (e.g. `gunicorn 'app:create_app()'`). Final command and dependencies require testing.
- Set production environment and secrets privately; use HTTPS and a TLS database connection. Secure session cookies are configured for production.
- Authentication throttling is currently in-memory, per process and per IP (20 login and 10 registration requests per 60 seconds). Shared rate-limit storage and trusted proxy setup require review if appropriate for hosting.
- Free-tier sleep, quotas and local storage durability are not yet verified in this deployment. Record observed limits and restart persistence during integration.

Do not deploy with debug mode, local SQLite as persistent production storage, or public real credentials. Actual online verification and final deployment commands remain pending.

## 15. AI Slop vs. Engineered Comparison

The original comparison structure is retained below as an **evaluation plan**, not measured results. Preserve the actual unreviewed baseline before implementing improvements; compare the same UI and feature using matched screenshots and tests.

| Criterion | Baseline to inspect | Engineered target / evidence |
|---|---|---|
| Code structure | Monolithic or duplicated code | Modular models, routes, services, pipeline, templates and tests |
| Readability | Generic names or duplicated blocks | Clear names, docstrings and shared helpers |
| Validation | Unvalidated client input | Dedicated validation and rejected invalid cases |
| Error handling | Unhandled failures | Consistent JSON errors and friendly UI states |
| Security | Unsafe secret handling or queries | Private configuration, password hashes and authorized ORM operations |
| Accessibility | Labels, contrast and keyboard issues | Semantic HTML, labels, keyboard navigation |
| Responsiveness | Fixed-width layout | Desktop and mobile comparison |
| Performance | Repeated external calls | Cache and bounded network requests |
| Tests | Actual baseline test outcomes | Engineered test outcomes on matched cases |
| Documentation | Actual baseline documentation | Complete README and architecture page |

Actual baseline preservation, screenshots, measured comparison and `/compare` are pending. No invented before/after evidence.

## 16. AI Usage Disclosure

- ChatGPT assisted Member 1 with planning, code generation/guidance, debugging, test design, code review and documentation.
- The developer executed the local application and tests, collected screenshots, and managed Git commits.
- Codex assisted Member 2 with pipeline implementation, test execution and documentation. Member 2 should review the implementation, reproduce the tests and explain the results before submission.

## 17. Contributors

| Name | GitHub username | Role |
|---|---|---|
| Member 1 — official name to confirm | [@JesseZero2](https://github.com/JesseZero2) | Backend/database foundation, auth, migrations, seeding and CRUD; deployment coordination |
| Member 2 — name to confirm | Username to confirm | Typing/scoring engine, pipeline, character error analysis, dictionary integration and tests |
| Jake Bernal | [@JakeBernal](https://github.com/JakeBernal) | Frontend UI/UX, architecture, analytics and testing/integration |

Member 1 branch: `feature/project-foundation`. Each member must use their own account, make meaningful commits, open their own PR and review another member's PR. Confirm official roster and workstream allocations before final submission.

This README combines Jake's documentation draft (main commit `ea9dfa7`) with verified backend evidence and the group design baseline. Remaining planned sections must be updated as implementation and integration evidence becomes available.
