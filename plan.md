# Implementation Plan: Smart Course Material Library (SCML)

**Date**: 2026-12-17 | **Spec**: Pasted text #1 (SCML structured project plan)

## Summary

Build an MVP Telegram academic library with a shared FastAPI backend, PostgreSQL database, cloud object storage, and a React/TypeScript admin dashboard. The system will support multi-university academic structure, Telegram student profiles, course/resource browsing, uploads with moderator approval, basic search and filters, resource requests, role-based administration, notifications, and production security controls.

## Technical Context

**Language/Version**: Python 3.12, TypeScript 5.x
**Primary Dependencies**: aiogram, FastAPI, SQLAlchemy, Alembic, Pydantic, React, React Router, Tailwind CSS
**Storage**: PostgreSQL for metadata and relationships; Cloudflare R2 for permanent files; Redis/Celery deferred to post-MVP
**Testing**: pytest for backend/bot, Vitest/React Testing Library for dashboard, Playwright for critical browser journeys
**Target Platform**: Telegram Bot API, Linux VPS, modern browsers
**Performance Goals**: Core hierarchy and search results return within 2 seconds under normal MVP load
**Constraints**: Multi-university isolation, Telegram identity verification, no unauthorized copyrighted copies, malware/type/size checks on uploads, all administrative actions audited

## Constitution Check

*GATE: Must pass. Re-check after design review.*

- **No project constitution available**: WARNING - the source plan is the only supplied requirement artifact.
- **Multi-university isolation**: PASS - tenant/university scoping is required.
- **Security by design**: PASS - identity, RBAC, upload scanning, secrets, audit, and privacy controls are included.
- **No unauthorized copyrighted content**: PASS - only authorized links or legal copies are permitted.
- **Separation of concerns**: PASS - bot, API, dashboard, database, and storage remain separate concerns.
- **MVP-first**: PASS - AI search, leaderboard, favorites, and mobile app are deferred.

## Applied Guidelines

- **Guideline**: none matched
- **Rules Used**: This is a greenfield architecture rather than a framework migration, so no migration guideline applies.
- **Reference**: `guidelines` lookup contract

## Implementation Steps

### Step 1: Establish repository, shared contracts, and environments
- **Requirements**: REQ-018, REQ-019
- **Design inputs**: Source plan sections 10-11
- **Description**: Create bot, backend, dashboard, database, storage, tests, and docs structure. Add dependency manifests, environment templates, Docker Compose, and CI checks.

### Step 2: Define the persistence model and migrations
- **Requirements**: REQ-001, REQ-002, REQ-018
- **Design inputs**: Source plan sections 2 and 8
- **Description**: Implement SQLAlchemy models and Alembic migrations for hierarchy, resources, accounts, roles, uploads, moderation, downloads, requests, notifications, and ratings.

### Step 3: Build API foundations and identity/security boundaries
- **Requirements**: REQ-015, REQ-016, REQ-018
- **Design inputs**: Source plan sections 9 and 10
- **Description**: Build FastAPI setup, Pydantic schemas, repositories/services, Telegram identity verification, admin login, RBAC, rate limiting, audit logging, and error handling.

### Step 4: Implement academic structure and public browsing
- **Requirements**: REQ-001, REQ-002, REQ-004
- **Design inputs**: Source plan sections 2 and 11
- **Description**: Add API endpoints for university/faculty/department/year/semester/course/chapter navigation with active-public filtering and university scoping.

### Step 5: Implement student profile and personal dashboard
- **Requirements**: REQ-003, REQ-004
- **Design inputs**: Source plan section 4
- **Description**: Create Telegram-account registration, profile selection, relevant-course defaults, personal dashboard, settings, and public cross-department exploration.

### Step 6: Implement course resource browsing and file delivery
- **Requirements**: REQ-005, REQ-006, REQ-015
- **Design inputs**: Source plan sections 3 and 8
- **Description**: Add category/chapter resource APIs, file metadata, signed object-storage URLs, download history, and problem reporting. Expose only published resources.

### Step 7: Implement search and advanced filters
- **Requirements**: REQ-007
- **Design inputs**: Source plan section 6
- **Description**: Add full-text search over course code/name, resource title, chapter/topic, category, university, and department, plus hierarchy filters.

### Step 8: Implement upload, review, and contributor points
- **Requirements**: REQ-008, REQ-009, REQ-015, REQ-016
- **Design inputs**: Source plan sections 5 and 9
- **Description**: Build upload flow, staging, type/size/malware validation, pending review, moderation decisions, audit logs, duplicate checks, and approval-only points.

### Step 9: Implement resource requests
- **Requirements**: REQ-010
- **Design inputs**: Source plan section 6
- **Description**: Add request creation, duplicate detection, status transitions, contributor notification hooks, submission linking, fulfillment, cancellation, and requester notification.

### Step 10: Build Telegram bot journeys
- **Requirements**: REQ-003, REQ-004, REQ-005, REQ-006, REQ-007, REQ-008, REQ-010
- **Design inputs**: Source plan sections 4-6 and 10
- **Description**: Implement aiogram handlers, keyboards, states, middlewares, and API clients for registration, browsing, search, downloads, uploads, requests, profile, and settings.

### Step 11: Build the React admin dashboard
- **Requirements**: REQ-011, REQ-012, REQ-013, REQ-014, REQ-017
- **Design inputs**: Source plan section 7
- **Description**: Build secure dashboard login, role-aware navigation, overview analytics, academic structure management, moderation, student management, settings, and notification controls.

### Step 12: Add notifications, observability, deployment, and release validation
- **Requirements**: REQ-014, REQ-016, REQ-019, REQ-020
- **Design inputs**: Source plan sections 7, 9, and 11
- **Description**: Add notification preferences and delivery hooks, metrics, health checks, backup/restore procedures, VPS deployment, secrets handling, smoke tests, and release acceptance checks.

## Project Structure

```text
smart-course-material-library/
├── bot/
│   ├── handlers/  keyboards/  middlewares/  states/  services/
│   └── main.py
├── backend/
│   ├── api/  models/  schemas/  services/  repositories/  security/
│   └── main.py
├── admin-dashboard/
│   ├── src/components/  src/pages/  src/layouts/  src/services/  src/hooks/
│   └── package.json
├── database/migrations/  database/seeds/
├── storage/
├── tests/backend/  tests/bot/  tests/dashboard/  tests/e2e/
├── docs/
├── docker-compose.yml
├── .env.example
├── .gitignore
└── README.md
```

## Testing Strategy

- **appType**: mixed (Telegram messaging, REST API, SPA dashboard)
- **Critical user journeys**:
  1. A student registers and reaches relevant courses.
  2. A student navigates university -> department -> course -> category -> chapter -> file and downloads it.
  3. A contributor uploads a file and a moderator approves or rejects it.
  4. A student searches and submits a missing-material request.
  5. A university admin manages only their university and a moderator reviews only assigned courses.
- **primaryValidationStack**: Docker Compose with PostgreSQL and S3-compatible storage; pytest; Vitest; Playwright
- **fallbackMatrix**:
  - `infra-tier`: Testcontainers/PostgreSQL -> local PostgreSQL or SQLite for non-PostgreSQL-specific tests
  - `browser-tier`: Playwright -> Vitest component tests plus manual browser smoke check
- **Environment requirements**: Docker, Python 3.12, Node.js 20+, PostgreSQL 16, Playwright browsers
- **knownGaps**: SQLite does not validate PostgreSQL full-text or row-level tenant behavior; component-only dashboard validation does not cover browser navigation.
- **Test data strategy**: deterministic seed fixtures, UUID-isolated records, transaction rollback, explicit cleanup
- **Acceptance criteria**: PASS when critical journeys complete, tenant isolation is proven, pending uploads never appear publicly, and invalid files are blocked.
- **Validation review expectations**: Confirm API authorization, Telegram identity checks, audit logs, storage lifecycle, migration reversibility, and dashboard role visibility.

## Task Breakdown

### Phase 1: Setup

- [x] T001 [Plan:1.1] Create repository structure from `Project Structure` in `smart-course-material-library/`
- [x] T002 [P] [Plan:1.1] Add Python dependencies and tool configuration in `backend/pyproject.toml` and `bot/pyproject.toml`
- [x] T003 [P] [Plan:1.1] Add React/TypeScript dependencies and build configuration in `admin-dashboard/package.json` and `admin-dashboard/tsconfig.json`
- [x] T004 [Plan:1.1] Add local PostgreSQL and S3-compatible storage configuration in `docker-compose.yml`
- [x] T005 [Plan:1.1] Add environment templates and secret placeholders in `.env.example`
- [x] T006 [Plan:1.1] Add CI commands for Python, TypeScript, migrations, and security checks in `.github/workflows/ci.yml`

### Phase 2: Foundational data and security

- [x] T007 [Plan:2.1] Create SQLAlchemy base, session, and repository primitives in `backend/models/base.py` and `backend/repositories/base.py`
- [x] T008 [P] [Plan:2.1] Create university/faculty/department models in `backend/models/academic.py`
- [x] T009 [P] [Plan:2.1] Create year/semester/course/chapter models in `backend/models/academic.py`
- [x] T010 [P] [Plan:2.1] Create resource/category/file/version models in `backend/models/resources.py`
- [x] T011 [P] [Plan:2.1] Create user/role/upload/moderation models in `backend/models/accounts.py` and `backend/models/contributions.py`
- [x] T012 [P] [Plan:2.1] Create download/request/notification/rating models in `backend/models/activity.py`
- [x] T013 [Plan:2.1] Add initial Alembic migration and indexes in `database/migrations/versions/0001_initial.py`
- [x] T014 [Plan:2.1] Add seed data for Arba Minch University in `database/seeds/amu.py`
- [x] T015 [Plan:3.1] Add FastAPI app, settings, and health endpoint in `backend/main.py` and `backend/config.py`
- [x] T016 [Plan:3.1] Add Pydantic error envelope and exception handlers in `backend/api/errors.py`
- [x] T017 [Plan:3.1] Implement Telegram identity verification middleware in `backend/security/telegram.py`
- [x] T018 [Plan:3.1] Implement role authorization and university scope guards in `backend/security/rbac.py`
- [x] T019 [Plan:3.1] Add rate limiting and audit logging in `backend/security/rate_limit.py` and `backend/security/audit.py`

### Phase 3: Academic structure and student browsing

- [x] T020 [US1] [Plan:4.1] Implement hierarchy repositories/services in `backend/repositories/academic.py` and `backend/services/academic.py`
- [x] T021 [US1] [Plan:4.1] Add public hierarchy endpoints in `backend/api/routes/academic.py`
- [x] T022 [US1] [Plan:5.1] Implement Telegram registration/profile service in `backend/services/students.py`
- [x] T023 [US1] [Plan:5.1] Add student profile endpoints in `backend/api/routes/students.py`
- [x] T024 [US1] [Plan:5.1,10.1] Implement `/start`, registration states, and keyboards in `bot/handlers/start.py`, `bot/states/registration.py`, and `bot/keyboards/registration.py`
- [x] T025 [US1] [Plan:4.1,10.1] Implement hierarchy navigation handlers in `bot/handlers/universities.py`, `bot/handlers/departments.py`, and `bot/handlers/courses.py`
- [x] T026 [US1] [Plan:5.1,10.1] Add personal dashboard/settings handlers in `bot/handlers/profile.py`

### Phase 4: Resources and downloads

- [x] T027 [US2] [Plan:6.1] Implement resource/category/chapter repositories in `backend/repositories/resources.py`
- [x] T028 [US2] [Plan:6.1] Implement published-resource service and tenant checks in `backend/services/resources.py`
- [x] T029 [US2] [Plan:6.1] Add course dashboard/chapter endpoints in `backend/api/routes/resources.py`
- [x] T030 [US2] [Plan:6.1] Implement signed object-storage URL generation in `backend/services/storage.py`
- [x] T031 [US2] [Plan:6.1] Add download-history recording/listing in `backend/services/downloads.py`
- [x] T032 [US2] [Plan:6.1,10.1] Implement resource/file delivery handlers in `bot/handlers/resources.py`
- [x] T033 [US2] [Plan:6.1] Add problem-report endpoint/action in `backend/api/routes/reports.py` and `bot/handlers/resources.py`

### Phase 5: Search, uploads, and requests

- [x] T034 [US3] [Plan:7.1] Add PostgreSQL full-text search/filter query in `backend/repositories/search.py`
- [x] T035 [US3] [Plan:7.1,10.1] Add search endpoints and bot handlers in `backend/api/routes/search.py` and `bot/handlers/search.py`
- [x] T036 [US4] [Plan:8.1] Implement upload metadata, staging, and malware/type/size validation in `backend/services/uploads.py`
- [x] T037 [US4] [Plan:8.1] Add pending upload/moderation endpoints in `backend/api/routes/uploads.py`
- [x] T038 [US4] [Plan:8.1] Implement moderation decision service/audit log in `backend/services/moderation.py`
- [x] T039 [US4] [Plan:8.1,10.1] Add upload states/handlers in `bot/handlers/uploads.py` and `bot/states/upload.py`
- [x] T040 [US4] [Plan:8.1] Implement approval-only contributor points in `backend/services/contributor_points.py`
- [x] T041 [US5] [Plan:9.1] Implement request creation, duplicate detection, and status transitions in `backend/services/requests.py`
- [x] T042 [US5] [Plan:9.1,10.1] Add request endpoints and bot handlers in `backend/api/routes/requests.py` and `bot/handlers/requests.py`
- [x] T043 [US5] [Plan:9.1] Add request-to-upload linking and fulfillment hooks in `backend/services/requests.py`

### Phase 6: Admin dashboard

- [x] T044 [US6] [Plan:11.1] Add dashboard auth, API client, and role-aware routing in `admin-dashboard/src/services/auth.ts` and `admin-dashboard/src/App.tsx`
- [x] T045 [US6] [Plan:11.1] Build overview/analytics page in `admin-dashboard/src/pages/Overview.tsx`
- [x] T046 [US6] [Plan:11.1] Build university/academic structure pages in `admin-dashboard/src/pages/AcademicStructure.tsx`
- [x] T047 [US6] [Plan:11.1] Build moderation queue with approve/reject actions in `admin-dashboard/src/pages/Moderation.tsx`
- [x] T048 [US6] [Plan:11.1] Build resource management/archive pages in `admin-dashboard/src/pages/Resources.tsx`
- [x] T049 [US6] [Plan:11.1] Build student management/contribution history in `admin-dashboard/src/pages/Students.tsx`
- [x] T050 [US6] [Plan:11.1] Build settings and notification controls in `admin-dashboard/src/pages/Settings.tsx`

### Phase 7: Notifications, deployment, and quality

- [x] T051 [Plan:12.1] Implement notification preference/delivery services in `backend/services/notifications.py`
- [x] T052 [Plan:12.1] Add notification APIs and bot settings controls in `backend/api/routes/notifications.py` and `bot/handlers/settings.py`
- [x] T053 [Plan:12.1] Add metrics, health/readiness checks, and tracing in `backend/observability.py`
- [x] T054 [Plan:12.1] Add backup/restore documentation in `docs/backup-and-restore.md`
- [x] T055 [Plan:12.1] Add VPS deployment configuration in `deploy/` and `docs/deployment.md`
- [x] T056 [Plan:12.1] Add backend/bot security and moderation tests in `tests/backend/` and `tests/bot/`
- [x] T057 [Plan:12.1] Add dashboard role and moderation tests in `tests/dashboard/`
- [x] T058 [Plan:12.1] Add Playwright critical journey tests in `tests/e2e/critical-journeys.spec.ts`
- [x] T059 [Plan:12.1] Add setup, architecture, and runbook docs in `README.md` and `docs/runbook.md`

## Requirement Mapping

| REQ ID | Description | Plan Items | Implementation Evidence |
|--------|-------------|------------|------------------------|
| REQ-001 | Multi-university academic hierarchy with tenant isolation | 2.1, 4.1 | `backend/models/academic.py`, `backend/api/routes/academic.py` |
| REQ-002 | Configurable years and semesters by department | 2.1, 4.1 | `backend/models/academic.py`, migration |
| REQ-003 | Telegram student registration and profile | 5.1, 10.1 | `backend/services/students.py`, `bot/handlers/start.py` |
| REQ-004 | Hierarchy and relevant-course browsing | 4.1, 5.1, 10.1 | `backend/services/academic.py`, `bot/handlers/courses.py` |
| REQ-005 | Resource categories, chapters, and course dashboard | 6.1, 10.1 | `backend/services/resources.py`, `bot/handlers/resources.py` |
| REQ-006 | Secure file delivery and download history | 6.1, 10.1 | `backend/services/storage.py`, `backend/services/downloads.py` |
| REQ-007 | Basic search and advanced filters | 7.1, 10.1 | `backend/repositories/search.py`, `bot/handlers/search.py` |
| REQ-008 | Upload, validation, pending review, and moderation | 8.1, 10.1 | `backend/services/uploads.py`, `backend/services/moderation.py` |
| REQ-009 | Contributor points awarded only after approval | 8.1 | `backend/services/contributor_points.py` |
| REQ-010 | Resource requests and fulfillment lifecycle | 9.1, 10.1 | `backend/services/requests.py`, `bot/handlers/requests.py` |
| REQ-011 | Role-based admin dashboard | 11.1 | `admin-dashboard/src/App.tsx`, `admin-dashboard/src/services/auth.ts` |
| REQ-012 | University and academic structure management | 11.1 | `admin-dashboard/src/pages/AcademicStructure.tsx` |
| REQ-013 | Resource moderation and management | 11.1 | `admin-dashboard/src/pages/Moderation.tsx`, `admin-dashboard/src/pages/Resources.tsx` |
| REQ-014 | Notification preferences and delivery | 11.1, 12.1 | `backend/services/notifications.py`, `bot/handlers/settings.py` |
| REQ-015 | Cloud storage, upload safety, and copyright controls | 6.1, 8.1 | `backend/services/storage.py`, `backend/services/uploads.py` |
| REQ-016 | Authentication, RBAC, audit, privacy, and abuse controls | 3.1, 8.1, 12.1 | `backend/security/telegram.py`, `backend/security/rbac.py`, `backend/security/audit.py` |
| REQ-017 | Overview analytics and operational visibility | 11.1, 12.1 | `admin-dashboard/src/pages/Overview.tsx`, `backend/observability.py` |
| REQ-018 | PostgreSQL persistence, migrations, and data integrity | 1.1, 2.1, 3.1 | `database/migrations/versions/0001_initial.py`, `backend/models/base.py` |
| REQ-019 | Reproducible local and VPS deployment | 1.1, 12.1 | `docker-compose.yml`, `deploy/`, `docs/deployment.md` |
| REQ-020 | MVP acceptance, security, and release quality | 12.1 | `tests/backend/`, `tests/bot/`, `tests/dashboard/`, `tests/e2e/` |

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| No constitution or upstream design artifacts supplied | The source plan is the only requirement/design input | Creating architecture or data-model artifacts is outside this plan-generation task |
| Redis/Celery deferred | MVP can use synchronous notification hooks and API calls | A queue adds infrastructure and operational complexity before volume is known |
| Cloudflare R2 chosen for production storage | Source plan recommends R2/Supabase and R2 has S3-compatible APIs | Supabase is viable but would couple storage behavior to another platform |