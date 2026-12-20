# Backup and Restore

## PostgreSQL
- Backup: `pg_dump -Fc -U scml -h localhost scml > backups/scml.dump`
- Restore: `pg_restore -U scml -h localhost -d scml backups/scml.dump`

## Object storage
- Mirror the bucket with S3-compatible tooling (for R2/MinIO):
  - `mc mirror --overwrite local/scml backups/scml-files`
  - restore: `mc mirror --overwrite backups/scml-files local/scml`

Run backups on a schedule, store them off-host, and test restores regularly.
