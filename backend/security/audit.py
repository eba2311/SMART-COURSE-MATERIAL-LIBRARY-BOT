import json

from backend.models.accounts import AuditLog


def record_audit(db, *, principal, action: str, entity_type: str, entity_id: str | None = None,
                 metadata: dict | None = None, ip_address: str | None = None) -> AuditLog:
    entry = AuditLog(
        actor_user_id=principal.user_id,
        university_id=principal.university_id,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        metadata_json=json.dumps(metadata or {}),
        ip_address=ip_address,
    )
    db.add(entry)
    return entry
