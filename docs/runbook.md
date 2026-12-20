# Runbook

## Start locally

1. `cp .env.example .env` and set secrets.
2. `docker compose up --build`
3. Apply migrations: `alembic upgrade head`
4. Seed demo data (optional): `python -m database.seeds.amu`

## Verification checklist

1. `GET /health` returns `200`; `GET /ready` reports database and storage readiness.
2. Sign in to the dashboard with the bootstrap super admin account.
3. Confirm moderators see only assigned courses/universities in `/api/v1/moderation/queue`.
4. Confirm university admins cannot read or update another university's settings.
5. Confirm staged uploads are absent from `/api/v1/search` until approved.
6. Confirm invalid extensions, wrong magic bytes, EICAR signatures, and oversized files are rejected.
7. Confirm download access uses short-lived signed URLs and records a download.

## Common issues

- API 500 on upload: check storage backend settings and bucket permissions.
- 401 from bot: ensure `X-Telegram-Id` is sent by the bot API client.
- Pending uploads not visible: expected; publish only after moderator approval.
- Tenant access denied: verify admin `university_id` scope and moderator assignments.
- Dashboard redirects to `/login`: check token expiry and decoded `role` claim.
- E2E tests cannot start: ensure Compose is healthy or set `E2E_NO_WEBSERVER=1`.

## Quality gates

- Backend: `ruff check .`, `mypy .`, `pytest -q`
- Bot: `ruff check .`, `pytest -q`
- Dashboard: `npm run lint && npm run typecheck && npm test`
- Browser journeys: `npm install && npm run test:e2e`

## Recovery

- Follow `docs/backup-and-restore.md` for database and object-storage restores.
- Follow `docs/deployment.md` for VPS service restarts and rolling configuration changes.
