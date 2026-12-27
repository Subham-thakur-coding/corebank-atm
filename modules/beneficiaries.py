
import sqlite3

from core.database import get_connection
from core.audit import record_audit_log
from core.exceptions import (
    ValidationError,
    NotFoundError,
)


ACCOUNT_NUMBER_LENGTH = 12


# ==========================================
# VALIDATE CUSTOMER ID
# ==========================================

def validate_customer_id(customer_id):

    if (
        isinstance(customer_id, bool)
        or not isinstance(customer_id, int)
        or customer_id <= 0
    ):
        raise ValidationError("Invalid customer ID.")

    return True


# ==========================================
# VALIDATE BENEFICIARY NAME
# ==========================================

def validate_beneficiary_name(beneficiary_name):

    if not isinstance(beneficiary_name, str):
        raise ValidationError("Beneficiary name must be text.")

    beneficiary_name = beneficiary_name.strip()

    if not beneficiary_name:
        raise ValidationError("Beneficiary name is required.")

    if len(beneficiary_name) > 100:
        raise ValidationError(
            "Beneficiary name cannot exceed 100 characters."
        )

    return beneficiary_name


# ==========================================
# VALIDATE ACCOUNT NUMBER
# ==========================================

def validate_beneficiary_account_number(account_number):

    if not isinstance(account_number, str):
        raise ValidationError("Account number must be text.")

    account_number = account_number.strip()

    if (
        len(account_number) != ACCOUNT_NUMBER_LENGTH
        or not account_number.isdigit()
    ):
        raise ValidationError(
            "Account number must contain exactly 12 digits."
        )

    return account_number


# ==========================================
# ADD BENEFICIARY
# ==========================================

def add_beneficiary(
    customer_id,
    beneficiary_name,
    account_number
):
    """Add a bank account to a customer's beneficiary list."""

    validate_customer_id(customer_id)

    beneficiary_name = validate_beneficiary_name(
        beneficiary_name
    )

    account_number = validate_beneficiary_account_number(
        account_number
    )

    with get_connection() as connection:

        # Check customer.
        customer = connection.execute(
            """
            SELECT id, status
            FROM customers
            WHERE id = ?
            """,
            (customer_id,)
        ).fetchone()

        if customer is None:
            raise NotFoundError("Customer not found.")

        if customer["status"] != "ACTIVE":
            raise ValidationError(
                "Only active customers can add beneficiaries."
            )

        # Check destination account.
        account = connection.execute(
            """
            SELECT
                a.id,
                a.account_number,
                a.customer_id,
                a.status,
                c.full_name,
                c.status AS customer_status

            FROM accounts a

            INNER JOIN customers c
                ON a.customer_id = c.id

            WHERE a.account_number = ?
            """,
            (account_number,)
        ).fetchone()

        if account is None:
            raise NotFoundError(
                "Beneficiary bank account not found."
            )

        if account["status"] != "ACTIVE":
            raise ValidationError(
                "Beneficiary bank account is not active."
            )

        if account["customer_status"] != "ACTIVE":
            raise ValidationError(
                "Beneficiary account owner is not active."
            )

        # Prevent adding own bank accounts.
        if account["customer_id"] == customer_id:
            raise ValidationError(
                "You cannot add your own bank account as a beneficiary."
            )

        # Check duplicate beneficiary.
        existing = connection.execute(
            """
            SELECT id
            FROM beneficiaries
            WHERE customer_id = ?
            AND account_number = ?
            """,
            (customer_id, account_number)
        ).fetchone()

        if existing is not None:
            raise ValidationError(
                "This beneficiary has already been added."
            )

        # Save beneficiary.
        try:

            cursor = connection.execute(
                """
                INSERT INTO beneficiaries (
                    customer_id,
                    beneficiary_name,
                    account_number
                )
                VALUES (?, ?, ?)
                """,
                (
                    customer_id,
                    beneficiary_name,
                    account_number
                )
            )

        except sqlite3.IntegrityError as error:

            raise ValidationError(
                "This beneficiary already exists."
            ) from error

        beneficiary_id = cursor.lastrowid

        # Create audit log.
        record_audit_log(
            connection=connection,
            actor_type="CUSTOMER",
            actor_id=customer_id,
            action="BENEFICIARY_ADDED",
            description=(
                f"Beneficiary added: {beneficiary_name}, "
                f"account ending {account_number[-4:]}"
            )
        )

        # Return saved beneficiary.
        beneficiary = connection.execute(
            """
            SELECT *
            FROM beneficiaries
            WHERE id = ?
            """,
            (beneficiary_id,)
        ).fetchone()

        return dict(beneficiary)


# ==========================================
# GET BENEFICIARY BY ID
# ==========================================

def get_beneficiary_by_id(customer_id, beneficiary_id):

    validate_customer_id(customer_id)

    if (
        isinstance(beneficiary_id, bool)
        or not isinstance(beneficiary_id, int)
        or beneficiary_id <= 0
    ):
        raise ValidationError("Invalid beneficiary ID.")

    with get_connection() as connection:

        beneficiary = connection.execute(
            """
            SELECT *
            FROM beneficiaries
            WHERE id = ?
            AND customer_id = ?
            """,
            (
                beneficiary_id,
                customer_id
            )
        ).fetchone()

        if beneficiary is None:
            raise NotFoundError("Beneficiary not found.")

        return dict(beneficiary)


# ==========================================
# LIST CUSTOMER BENEFICIARIES
# ==========================================

def get_customer_beneficiaries(customer_id):

    validate_customer_id(customer_id)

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
            raise NotFoundError("Customer not found.")

        beneficiaries = connection.execute(
            """
            SELECT *
            FROM beneficiaries
            WHERE customer_id = ?
            ORDER BY id DESC
            """,
            (customer_id,)
        ).fetchall()

        return [
            dict(beneficiary)
            for beneficiary in beneficiaries
        ]


# ==========================================
# SEARCH BENEFICIARIES
# ==========================================

def search_beneficiaries(customer_id, search_term):

    validate_customer_id(customer_id)

    if not isinstance(search_term, str):
        raise ValidationError("Search term must be text.")

    search_term = search_term.strip()

    if not search_term:
        raise ValidationError("Search term is required.")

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
            raise NotFoundError("Customer not found.")

        search_value = f"%{search_term}%"

        beneficiaries = connection.execute(
            """
            SELECT *
            FROM beneficiaries
            WHERE customer_id = ?
            AND (
                beneficiary_name LIKE ?
                OR account_number LIKE ?
            )
            ORDER BY id DESC
            """,
            (
                customer_id,
                search_value,
                search_value
            )
        ).fetchall()

        return [
            dict(beneficiary)
            for beneficiary in beneficiaries
        ]


# ==========================================
# DELETE BENEFICIARY
# ==========================================

def delete_beneficiary(customer_id, beneficiary_id):

    validate_customer_id(customer_id)

    if (
        isinstance(beneficiary_id, bool)
        or not isinstance(beneficiary_id, int)
        or beneficiary_id <= 0
    ):
        raise ValidationError("Invalid beneficiary ID.")

    with get_connection() as connection:

        beneficiary = connection.execute(
            """
            SELECT *
            FROM beneficiaries
            WHERE id = ?
            AND customer_id = ?
            """,
            (
                beneficiary_id,
                customer_id
            )
        ).fetchone()

        if beneficiary is None:
            raise NotFoundError("Beneficiary not found.")

        connection.execute(
            """
            DELETE FROM beneficiaries
            WHERE id = ?
            AND customer_id = ?
            """,
            (
                beneficiary_id,
                customer_id
            )
        )

        record_audit_log(
            connection=connection,
            actor_type="CUSTOMER",
            actor_id=customer_id,
            action="BENEFICIARY_DELETED",
            description=(
                f"Beneficiary deleted: "
                f"{beneficiary['beneficiary_name']}, "
                f"account ending {beneficiary['account_number'][-4:]}"
            )
        )

        return True
