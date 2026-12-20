# Smart Course Material Library (SCML)

SCML is a complete academic course-material platform with a FastAPI backend, Telegram bot, React/TypeScript admin dashboard, PostgreSQL database, and local or S3-compatible file storage.

## System Overview

The platform supports:

- Multi-university academic structures
- Faculties, colleges, institutes, departments, academic years, semesters, courses, and chapters
- Telegram student registration
- Role-based access for students, contributors, moderators, university administrators, and super administrators
- Course and resource browsing
- Full-text-style resource and course search
- Pending, approved, and rejected uploads
- Copyright attestation and file validation
- Moderator approval and rejection workflows
- Contributor points
- Resource requests and fulfillment
- Notifications and announcements
- Download tracking
- Audit records
- Dashboard administration
- Telegram bot journeys
- Local and VPS deployment

## Repository Structure

```text
lls/
|-- backend/
|   |-- api/routes/          FastAPI HTTP endpoints
|   |-- models/              SQLAlchemy database models
|   |-- schemas/             Pydantic request and response schemas
|   |-- security/            JWT, Telegram identity, RBAC, audit, rate limiting
|   |-- services/            Academic, upload, moderation, search, and notification logic
|   |-- main.py              FastAPI application entry point
|   |-- config.py            Environment configuration
|   `-- db.py                SQLAlchemy engine and sessions
|-- bot/
|   |-- handlers/            Telegram commands and callbacks
|   |-- keyboards/           Inline keyboards
|   |-- states/              Telegram registration and upload state machines
|   |-- services/api.py      HTTP client for the backend
|   `-- main.py              Aiogram polling entry point
|-- admin-dashboard/
|   `-- src/
|       |-- pages/           Login, overview, academic structure, resources, moderation, students, settings
|       |-- layouts/         Dashboard navigation
|       |-- services/        API client and JWT handling
|       `-- hooks/           React API-loading hooks
|-- database/
|   |-- migrations/          Alembic migrations
|   `-- seeds/amu.py         Complete Arba Minch University seed
|-- storage/                 Local or S3-compatible storage configuration
|-- uploads/                 Local upload staging and published files
|-- tests/
|   |-- backend/             FastAPI and service tests
|   |-- bot/                 Telegram journey tests
|   |-- dashboard/           Dashboard component tests
|   `-- e2e/                 Playwright browser journeys
|-- docker-compose.yml       Local PostgreSQL and storage stack
|-- deploy/                  Production deployment configuration
`-- docs/                    Runbook, deployment, backup, and status documentation
```

## Requirements

- Windows 10/11, Linux, or macOS
- Python 3.12 or newer
- Node.js 20 or newer
- PostgreSQL 16 for production
- SQLite is supported for local development
- Docker and Docker Compose for the full local stack
- Telegram bot token from BotFather

## First-Time Setup

### 1. Configure environment variables

Create `.env` in the repository root:

```env
DATABASE_URL=sqlite:///./scml.db
SECRET_KEY=replace-with-a-long-random-secret
SUPERADMIN_EMAIL=admin@scml.local
SUPERADMIN_PASSWORD=replace-with-a-secure-password

STORAGE_BACKEND=local
STORAGE_LOCAL_PATH=./uploads

TELEGRAM_BOT_TOKEN=
API_BASE_URL=http://127.0.0.1:8000
PUBLIC_BASE_URL=http://127.0.0.1:8000
CORS_ORIGINS=http://127.0.0.1:5173

STORAGE_S3_BUCKET=
STORAGE_S3_REGION=
STORAGE_S3_ACCESS_KEY=
STORAGE_S3_SECRET_KEY=
```

Never commit `.env`. It is ignored by Git.

For production PostgreSQL:

```env
DATABASE_URL=postgresql+psycopg://USER:PASSWORD@HOST:5432/scml
STORAGE_BACKEND=s3
STORAGE_S3_BUCKET=your-bucket
STORAGE_S3_REGION=your-region
STORAGE_S3_ACCESS_KEY=your-access-key
STORAGE_S3_SECRET_KEY=your-secret-key
```

### 2. Create the Python environment

```powershell
Set-Location C:\Users\hp\Documents\lls
python -m venv .venv
& .\.venv\Scripts\python.exe -m pip install --upgrade pip
& .\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
& .\.venv\Scripts\python.exe -m pip install -r bot\requirements.txt
& .\.venv\Scripts\python.exe -m pip install pytest pytest-asyncio httpx respx ruff
```

### 3. Initialize the database

```powershell
& .\.venv\Scripts\python.exe -m alembic upgrade head
& .\.venv\Scripts\python.exe -m database.seeds.amu
```

The AMU seed creates:

- 13 academic units
- 71 AMU departments
- Academic Years 1 through 5
- Two semesters for each year
- The baseline Software Engineering courses

The seed is rerunnable and does not intentionally create duplicate academic units.

### 4. Start the backend

```powershell
& .\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

Important URLs:

- API root: `http://127.0.0.1:8000`
- Health: `http://127.0.0.1:8000/health`
- Readiness: `http://127.0.0.1:8000/ready`
- Swagger: `http://127.0.0.1:8000/docs`
- OpenAPI: `http://127.0.0.1:8000/openapi.json`

### 5. Start the admin dashboard

```powershell
Set-Location C:\Users\hp\Documents\lls\admin-dashboard
npm.cmd install
npm.cmd run dev -- --host 127.0.0.1 --port 5173
```

Dashboard:

- `http://127.0.0.1:5173`

Default local administrator:

- Email: `admin@scml.local`
- Password: `change-me-now`

Change the default password and `SECRET_KEY` before production use.

### 6. Start the Telegram bot

Create a bot with `@BotFather`, copy the generated token, then set:

```env
TELEGRAM_BOT_TOKEN=your-telegram-bot-token
API_BASE_URL=http://127.0.0.1:8000
```

Start exactly one polling process:

```powershell
Set-Location C:\Users\hp\Documents\lls
& .\.venv\Scripts\python.exe -m bot.main
```

Do not run two bot processes with the same token. Telegram polling rejects duplicate active consumers with `getUpdates` conflicts.

Open `@fresh78bot` or the bot username generated for the project and send:

```text
/start
```

## Admin Dashboard Guide

### Login

Sign in from `http://127.0.0.1:5173/login`.

Role access:

| Role | Access |
|---|---|
| Super administrator | All universities and academic structures |
| University administrator | Assigned university |
| Moderator | Moderation, resources, and students |
| Contributor | Uploads and related workflows |
| Student | Student/profile and Telegram workflows |

### Academic Structure

Open **Academic Structure** to manage:

1. Universities
2. Faculties or colleges
3. Departments
4. Academic years
5. Semesters

Creation order:

```text
University
  -> Faculty or College
      -> Department
          -> Academic Year
              -> Semester
                  -> Course
                      -> Chapter
                          -> Resource
```

The university and academic forms also show the currently selected data in dropdowns. Every semester belongs to an academic year and department through the seeded data model.

### Resources

Open **Resources** to:

- Select a university
- Select a faculty or college
- Select a department
- Select an academic year
- Select a semester
- Create courses
- Create chapters
- Select a course and category
- Enter a title and description
- Choose a file
- Confirm the copyright attestation
- Submit a pending resource
- Archive published resources

Supported upload types:

- PDF
- DOC
- DOCX
- PPT
- PPTX
- TXT
- XLSX
- ZIP

Files are checked for:

- Empty content
- Maximum configured size
- Extension support
- File signature consistency
- Malicious or executable signatures
- Copyright attestation

### Moderation

Open **Moderation Queue** to approve or reject uploads.

Approve:

1. Copies the staged file to published storage
2. Creates a published resource
3. Creates a current resource file
4. Updates the upload status
5. Records the moderation decision
6. Awards contributor points
7. Sends a notification
8. Deletes staging storage

Reject:

1. Requires a rejection reason of at least three characters
2. Updates the upload status
3. Records the decision and reason
4. Deletes staged storage
5. Sends a notification

### Students

Open **Students** to view:

- Name
- Email
- Telegram ID
- Role
- Contributor points
- Active status
- Ban status

Use **Ban** or **Unban** to control the account.

### Settings

Open **Settings** to manage:

- Announcement text
- Upload enable/disable state
- Points awarded per approved upload
- University settings

## Telegram Bot Guide

### Commands

| Command | Purpose |
|---|---|
| `/start` | Register or restart student profile setup |
| `/editname` | Change the student's full name |
| `/removename` | Remove the student's stored full name |
| `/profile` | View student profile and relevant-course summary |
| `/courses` | List courses for the student's semester |
| `/course <course-id>` | View a course dashboard |
| `/search <query>` | Search courses and published resources |
| `/download <resource-id>` | Request a signed download URL |
| `/upload` | Start a staged resource upload |
| `/requests` | List the student's resource requests |
| `/request <course-id>|<title>` | Create a resource request |
| `/cancelrequest <request-id>` | Cancel an open resource request |
| `/notifications` | Show notification preferences or updates |
| `/settings` | Open available bot settings |
| `/menu` | Show the persistent interactive main menu |
| `/help` | Show formatted usage guidance |

The persistent menu provides quick buttons for:

- Student profile
- Relevant courses
- Search
- Upload
- Resource requests
- Notification preferences
- Help

### Registration Journey

1. Send `/start`
2. Enter the student's full name
3. Choose a university
4. Choose a faculty
5. Choose a department
6. Choose an academic year
7. Choose a semester
8. The backend validates the complete hierarchy
9. The profile is created or updated

The registration flow is:

```text
University
  -> Faculty or College
      -> Department
          -> Academic Year
              -> Semester
                  -> Registration Complete
```

Navigation buttons provide:

- **Back** at each hierarchy step
- **Cancel** to clear registration state
- `/start` to restart from the beginning

During registration:

- Use **Back** to return to the university or department selection
- Use **Cancel** to stop registration and clear the current state
- Send `/editname` to change a stored student name
- Send `/removename` to remove a stored student name

### Upload Journey

1. Send `/upload`
2. Choose a relevant course
3. Choose a category
4. Enter a material title
5. Confirm copyright ownership or permission
6. Send the file as a Telegram document
7. The backend stages it as pending
8. A moderator approves or rejects it

### Search and Download Journey

1. Send `/search data structures`
2. Read matching courses and resources
3. Use `/download <resource-id>` for an approved resource
4. Open the returned signed URL

## API Guide

Authentication:

```text
Authorization: Bearer <access-token>
```

Telegram identity:

```text
X-Telegram-Id: <telegram-user-id>
```

Core endpoint groups:

| Group | Examples |
|---|---|
| Authentication | `POST /api/v1/auth/login`, `GET /api/v1/auth/me` |
| Universities | `GET/POST /api/v1/universities` |
| Faculties | `GET/POST /api/v1/faculties` |
| Departments | `GET/POST /api/v1/departments` |
| Academic years | `GET/POST /api/v1/years` |
| Semesters | `GET/POST /api/v1/semesters` |
| Courses | `GET/POST /api/v1/courses` |
| Chapters | `GET/POST /api/v1/chapters` |
| Students | `GET/PATCH /api/v1/students/me`, `POST /api/v1/students/register` |
| Search | `GET /api/v1/search` |
| Uploads | `POST /api/v1/uploads`, `GET /api/v1/uploads/mine` |
| Moderation | `GET /api/v1/moderation/queue`, approve/reject endpoints |
| Resources | `GET /api/v1/resources/{id}`, access and archive endpoints |
| Requests | `GET/POST /api/v1/requests`, cancel endpoint |
| Notifications | `GET /api/v1/notifications`, mark-read endpoint |
| Students administration | `GET/PATCH /api/v1/admin/students` |
| Analytics | `GET /api/v1/analytics/overview` |
| Settings | `GET/PATCH /api/v1/settings` |

## Resource Lifecycle

```text
User submits file
  -> Authentication and tenant validation
  -> Copyright attestation check
  -> Size, type, signature, and malware checks
  -> Duplicate check
  -> Staging storage
  -> Pending upload status
  -> Moderator queue
  -> Approved or rejected

Approved:
  -> Publish resource and resource file
  -> Add contributor points
  -> Notify contributor
  -> Delete staging copy
  -> Make available through search and download

Rejected:
  -> Store rejection reason
  -> Delete staging copy
  -> Notify contributor
```

Pending uploads are never public resources.

## Security Model

- JWT authentication for dashboard users
- Telegram ID authentication for bot students
- Super administrator, university administrator, moderator, contributor, and student roles
- University-level tenant isolation
- Moderator course assignments
- Pending-upload privacy
- Copyright attestation
- File validation
- Audit logging for administrative and moderation actions
- Rate limiting
- Safe file names
- Signed, expiring file download URLs
- Secret values loaded from environment variables

Rotate Telegram, JWT, database, and storage credentials when they are exposed or before production launch.

## Local Validation

### Python and bot tests

```powershell
Set-Location C:\Users\hp\Documents\lls
& .\.venv\Scripts\python.exe -m compileall -q backend bot database tests
& .\.venv\Scripts\ruff.exe check backend bot tests
& .\.venv\Scripts\python.exe -m pytest -q tests/backend tests/bot
```

### Dashboard tests

```powershell
Set-Location C:\Users\hp\Documents\lls\admin-dashboard
npm.cmd run lint
npm.cmd run typecheck
npm.cmd test
npm.cmd run build
```

### Playwright tests

With the backend and dashboard running:

```powershell
Set-Location C:\Users\hp\Documents\lls
$env:E2E_NO_WEBSERVER='1'
npm.cmd run test:e2e
```

## Docker Deployment

Start infrastructure and application containers:

```powershell
docker compose up --build
```

Apply migrations and seed data in the configured environment:

```powershell
docker compose exec backend alembic upgrade head
docker compose exec backend python -m database.seeds.amu
```

## VPS Release Checklist

Before deployment:

1. Replace all default credentials
2. Generate a strong `SECRET_KEY`
3. Revoke and replace any exposed Telegram token
4. Configure PostgreSQL
5. Configure S3-compatible storage
6. Set production `PUBLIC_BASE_URL`
7. Set production CORS origins
8. Configure HTTPS and reverse proxy
9. Apply migrations
10. Seed AMU or import the approved university dataset
11. Create required university administrators
12. Create moderator assignments
13. Configure upload limits
14. Configure backup schedules
15. Configure health monitoring
16. Run migration, backend, bot, dashboard, and E2E tests
17. Verify approved uploads are publicly downloadable
18. Verify rejected and pending uploads remain private

## Operational URLs

| Service | Local URL |
|---|---|
| Admin dashboard | `http://127.0.0.1:5173` |
| Backend API | `http://127.0.0.1:8000` |
| Swagger API docs | `http://127.0.0.1:8000/docs` |
| Health endpoint | `http://127.0.0.1:8000/health` |
| Readiness endpoint | `http://127.0.0.1:8000/ready` |

## Troubleshooting

### Port 8000 is already in use

```powershell
Get-NetTCPConnection -State Listen -LocalPort 8000
```

Stop duplicate backend processes and start only one backend instance.

### Telegram returns a getUpdates conflict

Run only one bot process for the token.

Stop duplicate bot processes, then start:

```powershell
& .\.venv\Scripts\python.exe -m bot.main
```

### Upload returns HTTP 500

Verify local storage exists:

```powershell
New-Item -ItemType Directory -Force -Path C:\Users\hp\Documents\lls\uploads
```

For S3 storage, verify bucket, region, credentials, and permissions.

### Telegram callback says `BUTTON_DATA_INVALID`

Telegram callback payloads must fit within 64 bytes. The registration flow uses short callback IDs and stores the academic-year mapping in FSM state.

### Dashboard cannot call the backend

Check:

- Backend is running on port 8000
- `VITE_API_BASE_URL` matches the backend
- CORS origin includes the dashboard URL
- Browser token is valid
