
import secrets

from core.database import get_connection

from core.exceptions import ValidationError
from core.audit import record_audit_log


# ==============================================
# ACCOUNT CONFIGURATION
# ==============================================

ACCOUNT_NUMBER_LENGTH = 12

ACCOUNT_TYPES = (
    "SAVINGS",
    "CURRENT"
)

ACCOUNT_STATUSES = (
    "ACTIVE",
    "FROZEN",
    "CLOSED"
)


# ==============================================
# ACCOUNT NUMBER GENERATOR
# ==============================================

def generate_account_number():

    return "".join(
        str(secrets.randbelow(10))
        for _ in range(ACCOUNT_NUMBER_LENGTH)
    )


# ==============================================
# ACCOUNT TYPE VALIDATION
# ==============================================

def validate_account_type(account_type):

    if not isinstance(account_type, str):
        raise ValidationError("Invalid account type.")

    account_type = account_type.strip().upper()

    if account_type not in ACCOUNT_TYPES:

        raise ValidationError(
            "Account type must be SAVINGS or CURRENT."
        )

    return account_type


# ==============================================
# CUSTOMER VALIDATION
# ==============================================

def validate_customer(customer_id):

    if (
        isinstance(customer_id, bool)
        or not isinstance(customer_id, int)
        or customer_id <= 0
    ):
        raise ValidationError("Invalid customer ID.")

    with get_connection() as connection:

        customer = connection.execute(
            """
            SELECT id, status

            FROM customers

            WHERE id = ?
            """,
            (customer_id,)
        ).fetchone()

        if customer is None:
            raise ValidationError(
                "Customer does not exist."
            )

        if customer["status"] != "ACTIVE":
            raise ValidationError(
                "Only active customers can open bank accounts."
            )

        return customer


# ==============================================
# CREATE BANK ACCOUNT
# ==============================================

def create_account(customer_id, account_type="SAVINGS", admin_id=None):

    account_type = validate_account_type(account_type)

    with get_connection() as connection:

        # If an administrator is opening the account, verify
        # their active status and administrator role first.
        if admin_id is not None:

            if (
                isinstance(admin_id, bool)
                or not isinstance(admin_id, int)
                or admin_id <= 0
            ):
                raise ValidationError("Invalid administrator ID.")

            admin = connection.execute(
                """
                SELECT id, role, status

                FROM admin_users

                WHERE id = ?
                """,
                (admin_id,)
            ).fetchone()

            if (
                admin is None
                or admin["status"] != "ACTIVE"
                or admin["role"] not in ("ADMIN", "SUPER_ADMIN")
            ):
                raise ValidationError(
                    "Only an active administrator can open an account."
                )

        # Check customer

        customer = connection.execute(
            """
            SELECT id, status

            FROM customers

            WHERE id = ?
            """,
            (customer_id,)
        ).fetchone()

        if customer is None:

            raise ValidationError(
                "Customer does not exist."
            )

        if customer["status"] != "ACTIVE":

            raise ValidationError(
                "Only active customers can open bank accounts."
            )

        # Generate unique account number

        for attempt in range(5):

            account_number = generate_account_number()

            existing_account = connection.execute(
                """
                SELECT id

                FROM accounts

                WHERE account_number = ?
                """,
                (account_number,)
            ).fetchone()

            if existing_account is None:
                break

        else:

            raise RuntimeError(
                "Unable to generate a unique account number."
            )

        # Create account

        cursor = connection.execute(
            """
            INSERT INTO accounts (

                customer_id,
                account_number,
                account_type,
                balance_paise,
                status

            )

            VALUES (?, ?, ?, ?, ?)
            """,
            (
                customer_id,
                account_number,
                account_type,
                0,
                "ACTIVE"
            )
        )

        account_id = cursor.lastrowid

        # Retrieve newly created account

        account = connection.execute(
            """
            SELECT *

            FROM accounts

            WHERE id = ?
            """,
            (account_id,)
        ).fetchone()

        # Record an audit entry when an administrator opens the account.
        # This is part of the same database transaction as account creation.
        if admin_id is not None:

            record_audit_log(
                connection=connection,
                actor_type="ADMIN",
                actor_id=admin_id,
                action="ACCOUNT_OPENED",
                description=(
                    f"Administrator opened {account_type} account "
                    f"{account['account_number']} for customer ID "
                    f"{customer_id}."
                )
            )

        return dict(account)


# ==============================================
# GET ACCOUNT BY ID
# ==============================================

def get_account_by_id(account_id):

    if (
        isinstance(account_id, bool)
        or not isinstance(account_id, int)
        or account_id <= 0
    ):
        raise ValidationError("Invalid account ID.")

    with get_connection() as connection:

        account = connection.execute(
            """
            SELECT

                a.*,
                c.full_name,
                c.customer_number

            FROM accounts a

            INNER JOIN customers c
                ON a.customer_id = c.id

            WHERE a.id = ?

            """,
            (account_id,)
        ).fetchone()

        if account is None:
            return None

        return dict(account)


# ==============================================
# GET ACCOUNT BY ACCOUNT NUMBER
# ==============================================

def get_account_by_number(account_number):

    if not isinstance(account_number, str):
        raise ValidationError("Invalid account number.")

    account_number = account_number.strip()

    if (
        len(account_number) != ACCOUNT_NUMBER_LENGTH
        or not account_number.isdigit()
    ):
        raise ValidationError("Invalid account number.")

    with get_connection() as connection:

        account = connection.execute(
            """
            SELECT

                a.*,
                c.full_name,
                c.customer_number

            FROM accounts a

            INNER JOIN customers c
                ON a.customer_id = c.id

            WHERE a.account_number = ?

            """,
            (account_number,)
        ).fetchone()

        if account is None:
            return None

        return dict(account)


# ==============================================
# GET CUSTOMER ACCOUNTS
# ==============================================

def get_customer_accounts(customer_id):

    if (
        isinstance(customer_id, bool)
        or not isinstance(customer_id, int)
        or customer_id <= 0
    ):
        raise ValidationError("Invalid customer ID.")

    with get_connection() as connection:

        customer = connection.execute(
            """
            SELECT id

            FROM customers

            WHERE id = ?
            """,
            (customer_id,)
        ).fetchone()

        if customer is None:
            raise ValidationError(
                "Customer does not exist."
            )

        accounts = connection.execute(
            """
            SELECT *

            FROM accounts

            WHERE customer_id = ?

            ORDER BY id DESC

            """,
            (customer_id,)
        ).fetchall()

        return [
            dict(account)
            for account in accounts
        ]


# ==============================================
# LIST ALL BANK ACCOUNTS
# ==============================================

def list_accounts(limit=100):

    if (
        isinstance(limit, bool)
        or not isinstance(limit, int)
        or not 1 <= limit <= 1000
    ):
        raise ValidationError(
            "Account limit must be between 1 and 1000."
        )

    with get_connection() as connection:

        accounts = connection.execute(
            """
            SELECT

                a.*,
                c.full_name,
                c.customer_number

            FROM accounts a

            INNER JOIN customers c
                ON a.customer_id = c.id

            ORDER BY a.id DESC

            LIMIT ?

            """,
            (limit,)
        ).fetchall()

        return [
            dict(account)
            for account in accounts
        ]


# ==============================================
# ACCOUNT BALANCE ENQUIRY
# ==============================================

def get_account_balance(account_number):

    account = get_account_by_number(account_number)

    if account is None:
        return None

    return account["balance_paise"]


# ==============================================
# CHANGE ACCOUNT STATUS
# ==============================================

def set_account_status(account_id, status):

    if not isinstance(status, str):
        raise ValidationError("Invalid account status.")

    status = status.strip().upper()

    if status not in ACCOUNT_STATUSES:

        raise ValidationError(
            "Status must be ACTIVE, FROZEN or CLOSED."
        )

    if (
        isinstance(account_id, bool)
        or not isinstance(account_id, int)
        or account_id <= 0
    ):
        raise ValidationError("Invalid account ID.")

    with get_connection() as connection:

        account = connection.execute(
            """
            SELECT id, status

            FROM accounts

            WHERE id = ?

            """,
            (account_id,)
        ).fetchone()

        if account is None:
            return None

        current_status = account["status"]

        # Closed accounts cannot be reopened.

        if current_status == "CLOSED" and status != "CLOSED":

            raise ValidationError(
                "A closed bank account cannot be reactivated."
            )

        # Avoid unnecessary updates.

        if current_status == status:

            return dict(
                connection.execute(
                    """
                    SELECT *

                    FROM accounts

                    WHERE id = ?
                    """,
                    (account_id,)
                ).fetchone()
            )

        connection.execute(
            """
            UPDATE accounts

            SET status = ?,
                updated_at = CURRENT_TIMESTAMP

            WHERE id = ?

            """,
            (
                status,
                account_id
            )
        )

        updated_account = connection.execute(
            """
            SELECT *

            FROM accounts

            WHERE id = ?

            """,
            (account_id,)
        ).fetchone()

        return dict(updated_account)
