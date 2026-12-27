
from core.database import get_connection
from core.audit import record_audit_log
from core.exceptions import (
    ValidationError,
    AccountError,
    NotFoundError
)

from modules.transactions import (
    validate_account_id,
    validate_amount,
    validate_description,
    get_active_account,
    generate_unique_reference,
    create_transaction_record
)


# ==============================================
# TRANSFER CONFIGURATION
# ==============================================

ACCOUNT_NUMBER_LENGTH = 12


# ==============================================
# VALIDATE DESTINATION ACCOUNT NUMBER
# ==============================================

def validate_destination_account_number(account_number):

    if not isinstance(account_number, str):
        raise ValidationError(
            "Account number must be text."
        )

    account_number = account_number.strip()

    if (
        len(account_number) != ACCOUNT_NUMBER_LENGTH
        or not account_number.isdigit()
    ):
        raise ValidationError(
            "Invalid destination account number."
        )

    return account_number


# ==============================================
# VERIFY CUSTOMER STATUS
# ==============================================

def verify_customer_status(connection, customer_id):

    customer = connection.execute(
        """
        SELECT id, status

        FROM customers

        WHERE id = ?
        """,
        (customer_id,)
    ).fetchone()

    if customer is None:
        raise NotFoundError(
            "Account owner does not exist."
        )

    if customer["status"] != "ACTIVE":
        raise AccountError(
            "Inactive customers cannot perform transfers."
        )

    return customer


# ==============================================
# VERIFY SAVED BENEFICIARY
# ==============================================

def verify_beneficiary(
    connection,
    customer_id,
    destination_account_number
):

    beneficiary = connection.execute(
        """
        SELECT id

        FROM beneficiaries

        WHERE customer_id = ?
        AND account_number = ?
        """,
        (
            customer_id,
            destination_account_number
        )
    ).fetchone()

    if beneficiary is None:
        raise AccountError(
            "Please add this account as a beneficiary first."
        )

    return beneficiary


# ==============================================
# FUND TRANSFER
# ==============================================

def transfer_funds(
    source_account_id,
    destination_account_number,
    amount_paise,
    description=None
):

    # Validate source account ID

    source_account_id = validate_account_id(
        source_account_id
    )

    # Validate destination account number

    destination_account_number = (
        validate_destination_account_number(
            destination_account_number
        )
    )

    # Validate transfer amount

    amount_paise = validate_amount(
        amount_paise
    )

    # Validate description

    description = validate_description(
        description
    )

    with get_connection() as connection:

        # Start one atomic transaction

        connection.execute(
            "BEGIN IMMEDIATE"
        )

        # Verify source account

        source_account = get_active_account(
            connection,
            source_account_id
        )

        # Verify source customer

        verify_customer_status(
            connection,
            source_account["customer_id"]
        )

        # Verify saved beneficiary

        verify_beneficiary(
            connection,
            source_account["customer_id"],
            destination_account_number
        )

        # Find destination account

        destination_account = connection.execute(
            """
            SELECT
                id,
                customer_id,
                account_number

            FROM accounts

            WHERE account_number = ?
            """,
            (destination_account_number,)
        ).fetchone()

        if destination_account is None:
            raise NotFoundError(
                "Destination bank account does not exist."
            )

        destination_account_id = destination_account["id"]

        # Prevent transfers to the same account

        if destination_account_id == source_account_id:
            raise AccountError(
                "You cannot transfer money to your own account."
            )

        # Verify destination account status

        destination_account = get_active_account(
            connection,
            destination_account_id
        )

        # Verify destination customer status

        verify_customer_status(
            connection,
            destination_account["customer_id"]
        )

        # Check available balance

        if source_account["balance_paise"] < amount_paise:
            raise AccountError(
                "Insufficient account balance."
            )

        # Generate unique transaction reference

        reference_number = generate_unique_reference(
            connection
        )

        # Debit source account

        cursor = connection.execute(
            """
            UPDATE accounts

            SET balance_paise = balance_paise - ?,
                updated_at = CURRENT_TIMESTAMP

            WHERE id = ?
            AND status = 'ACTIVE'
            AND balance_paise >= ?
            """,
            (
                amount_paise,
                source_account_id,
                amount_paise
            )
        )

        if cursor.rowcount != 1:
            raise AccountError(
                "Unable to debit the source account."
            )

        # Credit destination account

        cursor = connection.execute(
            """
            UPDATE accounts

            SET balance_paise = balance_paise + ?,
                updated_at = CURRENT_TIMESTAMP

            WHERE id = ?
            AND status = 'ACTIVE'
            """,
            (
                amount_paise,
                destination_account_id
            )
        )

        if cursor.rowcount != 1:
            raise AccountError(
                "Unable to credit the destination account."
            )

        # Create transfer transaction record

        transaction_id = create_transaction_record(
            connection=connection,
            reference_number=reference_number,
            transaction_type="TRANSFER",
            source_account_id=source_account_id,
            destination_account_id=destination_account_id,
            amount_paise=amount_paise,
            description=description or "Bank fund transfer"
        )

        # Create audit log

        record_audit_log(
            connection=connection,
            actor_type="CUSTOMER",
            actor_id=source_account["customer_id"],
            action="FUND_TRANSFER",
            description=(
                f"Transfer of {amount_paise} paise "
                f"from account {source_account['account_number']} "
                f"to account {destination_account['account_number']}. "
                f"Reference: {reference_number}"
            )
        )

        # Get updated source balance

        source_balance = connection.execute(
            """
            SELECT balance_paise

            FROM accounts

            WHERE id = ?
            """,
            (source_account_id,)
        ).fetchone()

        # Get updated destination balance

        destination_balance = connection.execute(
            """
            SELECT balance_paise

            FROM accounts

            WHERE id = ?
            """,
            (destination_account_id,)
        ).fetchone()

        # Get transaction date

        transaction = connection.execute(
            """
            SELECT created_at

            FROM transactions

            WHERE id = ?
            """,
            (transaction_id,)
        ).fetchone()

        # Return transfer result

        return {
            "transaction_id": transaction_id,
            "reference_number": reference_number,
            "transaction_type": "TRANSFER",

            "source_account_id": source_account_id,
            "source_account_number": (
                source_account["account_number"]
            ),

            "destination_account_id": destination_account_id,
            "destination_account_number": (
                destination_account["account_number"]
            ),

            "amount_paise": amount_paise,

            "source_balance_paise": (
                source_balance["balance_paise"]
            ),

            "destination_balance_paise": (
                destination_balance["balance_paise"]
            ),

            "created_at": transaction["created_at"],
            "status": "SUCCESS"
        }
