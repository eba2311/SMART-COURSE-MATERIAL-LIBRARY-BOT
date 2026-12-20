# Deployment

## VPS prerequisites
- Docker Engine + Compose plugin
- Domain + TLS reverse proxy (Caddy/Nginx)
- PostgreSQL backups and S3/R2 bucket credentials

## Steps
1. Clone repository and configure `.env` with production secrets.
2. Set `STORAGE_BACKEND=s3` and Cloudflare R2 credentials.
3. Build and start services: `docker compose up -d --build`.
4. Apply migrations: `docker compose run --rm backend alembic upgrade head`.
5. Create system admin via env-configured bootstrap superadmin.
6. Configure Telegram webhook/polling and bot token.
7. Verify `/health` and `/ready`, then run smoke tests.

## Security checklist
- Replace all default secrets.
- Restrict database and object storage network access.
- Enable HTTPS at the proxy.
- Keep audit logs and backups.
