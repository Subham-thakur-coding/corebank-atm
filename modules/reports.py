
from datetime import datetime

from core.database import get_connection
from core.exceptions import ValidationError


# ==============================================
# REPORT CONFIGURATION
# ==============================================

DEFAULT_REPORT_LIMIT = 50
MAX_REPORT_LIMIT = 500

REPORT_ACTOR_TYPES = (
    "CUSTOMER",
    "ADMIN",
    "SYSTEM"
)


# ==============================================
# VALIDATE DATE
# ==============================================

def validate_report_date(value, field_name):
    if value is None:
        return None

    if not isinstance(value, str):
        raise ValidationError(
            f"Invalid {field_name}. Use YYYY-MM-DD format."
        )

    value = value.strip()

    try:
        parsed_date = datetime.strptime(
            value,
            "%Y-%m-%d"
        )

        # Reject dates that do not exactly match the format.
        if parsed_date.strftime("%Y-%m-%d") != value:
            raise ValueError

    except ValueError:
        raise ValidationError(
            f"Invalid {field_name}. Use a valid YYYY-MM-DD date."
        )

    return value


# ==============================================
# VALIDATE ACTOR TYPE
# ==============================================

def validate_report_actor_type(actor_type):
    if actor_type is None:
        return None

    if not isinstance(actor_type, str):
        raise ValidationError("Invalid actor type.")

    actor_type = actor_type.strip().upper()

    if actor_type not in REPORT_ACTOR_TYPES:
        raise ValidationError(
            "Actor type must be CUSTOMER, ADMIN or SYSTEM."
        )

    return actor_type


# ==============================================
# VALIDATE ACTOR ID
# ==============================================

def validate_report_actor_id(actor_id):
    if actor_id is None:
        return None

    if (
        isinstance(actor_id, bool)
        or not isinstance(actor_id, int)
        or actor_id <= 0
    ):
        raise ValidationError("Invalid actor ID.")

    return actor_id


# ==============================================
# VALIDATE ACTION SEARCH
# ==============================================

def validate_report_action(action):
    if action is None:
        return None

    if not isinstance(action, str):
        raise ValidationError("Invalid audit action.")

    action = action.strip()

    if not action:
        raise ValidationError("Audit action cannot be empty.")

    if len(action) > 100:
        raise ValidationError(
            "Audit action search cannot exceed 100 characters."
        )

    return action


# ==============================================
# VALIDATE PAGINATION
# ==============================================

def validate_report_pagination(limit, offset):

    if (
        isinstance(limit, bool)
        or not isinstance(limit, int)
        or not 1 <= limit <= MAX_REPORT_LIMIT
    ):
        raise ValidationError(
            f"Report limit must be between 1 and {MAX_REPORT_LIMIT}."
        )

    if (
        isinstance(offset, bool)
        or not isinstance(offset, int)
        or offset < 0
    ):
        raise ValidationError(
            "Report offset must be a non-negative integer."
        )

    return limit, offset


# ==============================================
# GET AUDIT LOG REPORT
# ==============================================

def get_audit_log_report(
    start_date=None,
    end_date=None,
    actor_type=None,
    actor_id=None,
    action=None,
    limit=DEFAULT_REPORT_LIMIT,
    offset=0
):

    # Validate filters.

    start_date = validate_report_date(
        start_date,
        "start date"
    )

    end_date = validate_report_date(
        end_date,
        "end date"
    )

    actor_type = validate_report_actor_type(actor_type)

    actor_id = validate_report_actor_id(actor_id)

    action = validate_report_action(action)

    limit, offset = validate_report_pagination(
        limit,
        offset
    )

    # Validate date range.

    if (
        start_date is not None
        and end_date is not None
        and start_date > end_date
    ):
        raise ValidationError(
            "Start date cannot be later than end date."
        )

    # Build SQL filters safely.

    conditions = []
    parameters = []

    if start_date is not None:
        conditions.append(
            "created_at >= ?"
        )

        parameters.append(start_date)

    if end_date is not None:
        conditions.append(
            "created_at < date(?, '+1 day')"
        )

        parameters.append(end_date)

    if actor_type is not None:
        conditions.append(
            "actor_type = ?"
        )

        parameters.append(actor_type)

    if actor_id is not None:
        conditions.append(
            "actor_id = ?"
        )

        parameters.append(actor_id)

    if action is not None:
        conditions.append(
            "action LIKE ? COLLATE NOCASE"
        )

        parameters.append(f"%{action}%")

    where_clause = ""

    if conditions:
        where_clause = "WHERE " + " AND ".join(conditions)

    # Execute report queries.

    with get_connection() as connection:

        # Get total matching records.

        count_query = f"""
            SELECT COUNT(*) AS total

            FROM audit_logs

            {where_clause}
        """

        total_result = connection.execute(
            count_query,
            parameters
        ).fetchone()

        total = total_result["total"]

        # Get paginated audit records.

        report_query = f"""
            SELECT
                id,
                actor_type,
                actor_id,
                action,
                description,
                ip_address,
                created_at

            FROM audit_logs

            {where_clause}

            ORDER BY created_at DESC, id DESC

            LIMIT ?
            OFFSET ?
        """

        report_parameters = parameters + [
            limit,
            offset
        ]

        rows = connection.execute(
            report_query,
            report_parameters
        ).fetchall()

        items = [
            dict(row)
            for row in rows
        ]

    return {
        "items": items,
        "total": total,
        "limit": limit,
        "offset": offset,
        "returned": len(items)
    }


# ==============================================
# TRANSACTION REPORT CONFIGURATION
# ==============================================

REPORT_TRANSACTION_TYPES = (
    "DEPOSIT",
    "WITHDRAWAL",
    "TRANSFER",
    "ADJUSTMENT"
)

REPORT_TRANSACTION_STATUSES = (
    "PENDING",
    "SUCCESS",
    "FAILED",
    "REVERSED"
)


# ==============================================
# VALIDATE TRANSACTION TYPE
# ==============================================

def validate_report_transaction_type(transaction_type):

    if transaction_type is None:
        return None

    if not isinstance(transaction_type, str):
        raise ValidationError("Invalid transaction type.")

    transaction_type = transaction_type.strip().upper()

    if transaction_type not in REPORT_TRANSACTION_TYPES:
        raise ValidationError("Invalid transaction type.")

    return transaction_type


# ==============================================
# VALIDATE TRANSACTION STATUS
# ==============================================

def validate_report_transaction_status(status):

    if status is None:
        return None

    if not isinstance(status, str):
        raise ValidationError("Invalid transaction status.")

    status = status.strip().upper()

    if status not in REPORT_TRANSACTION_STATUSES:
        raise ValidationError("Invalid transaction status.")

    return status


# ==============================================
# VALIDATE ACCOUNT ID
# ==============================================

def validate_report_account_id(account_id):

    if account_id is None:
        return None

    if (
        isinstance(account_id, bool)
        or not isinstance(account_id, int)
        or account_id <= 0
    ):
        raise ValidationError("Invalid account ID.")

    return account_id


# ==============================================
# GET TRANSACTION REPORT
# ==============================================

def get_transaction_report(
    start_date=None,
    end_date=None,
    transaction_type=None,
    status=None,
    account_id=None,
    limit=DEFAULT_REPORT_LIMIT,
    offset=0
):

    # Validate dates.

    start_date = validate_report_date(
        start_date,
        "start date"
    )

    end_date = validate_report_date(
        end_date,
        "end date"
    )

    # Validate transaction filters.

    transaction_type = validate_report_transaction_type(
        transaction_type
    )

    status = validate_report_transaction_status(status)

    account_id = validate_report_account_id(account_id)

    # Validate pagination.

    limit, offset = validate_report_pagination(
        limit,
        offset
    )

    # Validate date range.

    if (
        start_date is not None
        and end_date is not None
        and start_date > end_date
    ):
        raise ValidationError(
            "Start date cannot be later than end date."
        )

    # Build SQL conditions.

    conditions = []
    parameters = []

    if start_date is not None:

        conditions.append(
            "created_at >= ?"
        )

        parameters.append(start_date)

    if end_date is not None:

        conditions.append(
            "created_at < date(?, '+1 day')"
        )

        parameters.append(end_date)

    if transaction_type is not None:

        conditions.append(
            "transaction_type = ?"
        )

        parameters.append(transaction_type)

    if status is not None:

        conditions.append(
            "status = ?"
        )

        parameters.append(status)

    if account_id is not None:

        conditions.append(
            """
            (
                source_account_id = ?
                OR destination_account_id = ?
            )
            """
        )

        parameters.extend([
            account_id,
            account_id
        ])

    # Build WHERE clause.

    where_clause = ""

    if conditions:

        where_clause = (
            "WHERE " + " AND ".join(conditions)
        )

    # Execute report queries.

    with get_connection() as connection:

        # Count matching transactions.

        count_query = f"""
            SELECT COUNT(*) AS total

            FROM transactions

            {where_clause}
        """

        total_result = connection.execute(
            count_query,
            parameters
        ).fetchone()

        total = total_result["total"]

        # Fetch transaction records.

        report_query = f"""
            SELECT
                id,
                reference_number,
                transaction_type,
                source_account_id,
                destination_account_id,
                amount_paise,
                status,
                description,
                created_at

            FROM transactions

            {where_clause}

            ORDER BY created_at DESC, id DESC

            LIMIT ?
            OFFSET ?
        """

        report_parameters = parameters + [
            limit,
            offset
        ]

        rows = connection.execute(
            report_query,
            report_parameters
        ).fetchall()

        items = [
            dict(row)
            for row in rows
        ]

    return {
        "items": items,
        "total": total,
        "limit": limit,
        "offset": offset,
        "returned": len(items)
    }


# ==============================================
# DAILY TRANSACTION SUMMARY
# ==============================================

def get_daily_transaction_summary(report_date=None):

    # Use today's date when no date is provided.

    if report_date is None:

        report_date = datetime.now().strftime("%Y-%m-%d")

    # Validate report date.

    report_date = validate_report_date(
        report_date,
        "report date"
    )

    # Fetch daily summary.

    with get_connection() as connection:

        # Overall daily totals.

        totals_query = """
            SELECT
                COUNT(*) AS total_transactions,

                COALESCE(
                    SUM(amount_paise),
                    0
                ) AS total_amount_paise,

                SUM(
                    CASE
                        WHEN status = 'SUCCESS' THEN 1
                        ELSE 0
                    END
                ) AS successful_transactions,

                COALESCE(
                    SUM(
                        CASE
                            WHEN status = 'SUCCESS'
                            THEN amount_paise
                            ELSE 0
                        END
                    ),
                    0
                ) AS successful_amount_paise

            FROM transactions

            WHERE created_at >= ?

            AND created_at < date(?, '+1 day')
        """

        totals = connection.execute(
            totals_query,
            (report_date, report_date)
        ).fetchone()

        # Breakdown by transaction type and status.

        breakdown_query = """
            SELECT
                transaction_type,
                status,

                COUNT(*) AS transaction_count,

                COALESCE(
                    SUM(amount_paise),
                    0
                ) AS total_amount_paise

            FROM transactions

            WHERE created_at >= ?

            AND created_at < date(?, '+1 day')

            GROUP BY
                transaction_type,
                status

            ORDER BY
                transaction_type,
                status
        """

        rows = connection.execute(
            breakdown_query,
            (report_date, report_date)
        ).fetchall()

        breakdown = [
            dict(row)
            for row in rows
        ]

    return {
        "report_date": report_date,
        "total_transactions": totals["total_transactions"],
        "total_amount_paise": totals["total_amount_paise"],
        "successful_transactions": totals["successful_transactions"] or 0,
        "successful_amount_paise": totals["successful_amount_paise"],
        "breakdown": breakdown
    }


# ==============================================
# CASH INVENTORY REPORT
# ==============================================

def get_cash_inventory_report():

    # Import existing inventory reporting function.

    from modules.atm_inventory import get_inventory

    # Fetch current ATM inventory.

    inventory = get_inventory()

    # Return a clean reporting structure.

    return {
        "items": inventory["items"],
        "total_notes": inventory["total_notes"],
        "total_cash_paise": inventory["total_cash_paise"]
    }


# ==============================================
# ADMINISTRATOR ACTIVITY REPORT
# ==============================================

def validate_report_admin_id(admin_id):

    if (
        not isinstance(admin_id, int)
        or isinstance(admin_id, bool)
        or admin_id <= 0
    ):
        raise ValidationError(
            "Administrator ID must be a positive integer."
        )

    return admin_id


def get_admin_activity_report(
    start_date=None,
    end_date=None,
    admin_id=None,
    action=None,
    limit=DEFAULT_REPORT_LIMIT,
    offset=0
):

    # Validate dates.

    start_date = validate_report_date(
        start_date,
        "start date"
    )

    end_date = validate_report_date(
        end_date,
        "end date"
    )

    # Validate date range.

    if (
        start_date is not None
        and end_date is not None
        and start_date > end_date
    ):
        raise ValidationError(
            "Start date cannot be after end date."
        )

    # Validate administrator ID.

    if admin_id is not None:
        admin_id = validate_report_admin_id(admin_id)

    # Validate action.

    if action is not None:
        action = validate_report_action(action)

    # Validate pagination.

    limit, offset = validate_report_pagination(
        limit,
        offset
    )

    # Build query filters.

    conditions = [
        "al.actor_type = 'ADMIN'"
    ]

    parameters = []

    if start_date is not None:

        conditions.append(
            "al.created_at >= ?"
        )

        parameters.append(start_date)

    if end_date is not None:

        conditions.append(
            "al.created_at < date(?, '+1 day')"
        )

        parameters.append(end_date)

    if admin_id is not None:

        conditions.append(
            "al.actor_id = ?"
        )

        parameters.append(admin_id)

    if action is not None:

        conditions.append(
            "al.action LIKE ? COLLATE NOCASE"
        )

        parameters.append(f"%{action}%")

    where_clause = " AND ".join(conditions)

    # Fetch administrator activity.

    with get_connection() as connection:

        count_query = f"""
            SELECT COUNT(*)
            FROM audit_logs AS al

            LEFT JOIN admin_users AS au
                ON au.id = al.actor_id

            WHERE {where_clause}
        """

        total = connection.execute(
            count_query,
            parameters
        ).fetchone()[0]

        report_query = f"""
            SELECT
                al.id,
                al.actor_id AS admin_id,
                au.username,
                au.full_name,
                au.role,
                au.status AS admin_status,
                al.action,
                al.description,
                al.ip_address,
                al.created_at

            FROM audit_logs AS al

            LEFT JOIN admin_users AS au
                ON au.id = al.actor_id

            WHERE {where_clause}

            ORDER BY
                al.created_at DESC,
                al.id DESC

            LIMIT ?
            OFFSET ?
        """

        rows = connection.execute(
            report_query,
            parameters + [limit, offset]
        ).fetchall()

        items = [
            dict(row)
            for row in rows
        ]

    return {
        "items": items,
        "total": total,
        "limit": limit,
        "offset": offset,
        "returned": len(items)
    }
