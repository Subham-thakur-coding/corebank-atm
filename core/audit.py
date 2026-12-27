
from core.exceptions import ValidationError


# ==============================================
# AUDIT CONFIGURATION
# ==============================================

AUDIT_ACTOR_TYPES = (
    "CUSTOMER",
    "ADMIN",
    "SYSTEM"
)


# ==============================================
# RECORD AUDIT LOG
# ==============================================

def record_audit_log(
    connection,
    actor_type,
    actor_id,
    action,
    description=None,
    ip_address=None
):
    # Validate actor type

    if not isinstance(actor_type, str):
        raise ValidationError("Invalid audit actor type.")

    actor_type = actor_type.strip().upper()

    if actor_type not in AUDIT_ACTOR_TYPES:
        raise ValidationError(
            "Actor type must be CUSTOMER, ADMIN or SYSTEM."
        )

    # Validate actor ID

    if actor_id is not None:
        if (
            isinstance(actor_id, bool)
            or not isinstance(actor_id, int)
            or actor_id <= 0
        ):
            raise ValidationError("Invalid audit actor ID.")

    # Validate action

    if not isinstance(action, str) or not action.strip():
        raise ValidationError("Audit action is required.")

    action = action.strip()

    # Validate optional description

    if description is not None:
        if not isinstance(description, str):
            raise ValidationError("Invalid audit description.")

    # Validate optional IP address

    if ip_address is not None:
        if not isinstance(ip_address, str):
            raise ValidationError("Invalid IP address.")

    # Insert audit record

    cursor = connection.execute(
        """
        INSERT INTO audit_logs (
            actor_type,
            actor_id,
            action,
            description,
            ip_address
        )
        VALUES (?, ?, ?, ?, ?)
        """,
        (
            actor_type,
            actor_id,
            action,
            description,
            ip_address
        )
    )

    return cursor.lastrowid
