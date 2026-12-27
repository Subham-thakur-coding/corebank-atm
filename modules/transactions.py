
import secrets
from datetime import date

from modules.atm_inventory import dispense_cash
from core.database import get_connection
from core.audit import record_audit_log
from core.exceptions import (
    ValidationError,
    AccountError,
    NotFoundError
)


# ==============================================
# TRANSACTION CONFIGURATION
# ==============================================

MIN_TRANSACTION_PAISE = 100

MAX_WITHDRAWAL_PAISE = 1_000_000

DAILY_WITHDRAWAL_LIMIT_PAISE = 2_500_000

DEFAULT_HISTORY_LIMIT = 50

TRANSACTION_TYPES = (
    "DEPOSIT",
    "WITHDRAWAL"
)


# ==============================================
# TRANSACTION REFERENCE GENERATOR
# ==============================================

def generate_transaction_reference():

    return "TXN" + secrets.token_hex(8).upper()


# ==============================================
# TRANSACTION AMOUNT VALIDATION
# ==============================================

def validate_amount(amount_paise):

    if (
        isinstance(amount_paise, bool)
        or not isinstance(amount_paise, int)
    ):
        raise ValidationError(
            "Transaction amount must be an integer in paise."
        )

    if amount_paise < MIN_TRANSACTION_PAISE:

        raise ValidationError(
            "Minimum transaction amount is ₹1."
        )

    return amount_paise


# ==============================================
# ACCOUNT ID VALIDATION
# ==============================================

def validate_account_id(account_id):

    if (
        isinstance(account_id, bool)
        or not isinstance(account_id, int)
        or account_id <= 0
    ):
        raise ValidationError("Invalid account ID.")

    return account_id


# ==============================================
# TRANSACTION DESCRIPTION VALIDATION
# ==============================================

def validate_description(description):

    if description is None:
        return None

    if not isinstance(description, str):

        raise ValidationError(
            "Transaction description must be text."
        )

    description = description.strip()

    if len(description) > 250:

        raise ValidationError(
            "Transaction description cannot exceed 250 characters."
        )

    return description or None


# ==============================================
# UNIQUE TRANSACTION REFERENCE
# ==============================================

def generate_unique_reference(connection):

    for attempt in range(5):

        reference_number = generate_transaction_reference()

        existing = connection.execute(
            """
            SELECT id

            FROM transactions

            WHERE reference_number = ?
            """,
            (reference_number,)
        ).fetchone()

        if existing is None:
            return reference_number

    raise RuntimeError(
        "Unable to generate a unique transaction reference."
    )


# ==============================================
# GET ACTIVE ACCOUNT
# ==============================================

def get_active_account(connection, account_id):

    account = connection.execute(
        """
        SELECT
            id,
            customer_id,
            account_number,
            balance_paise,
            status

        FROM accounts

        WHERE id = ?
        """,
        (account_id,)
    ).fetchone()

    if account is None:

        raise NotFoundError(
            "Bank account does not exist."
        )

    if account["status"] != "ACTIVE":

        raise AccountError(
            "Only active accounts can perform transactions."
        )

    return account


# ==============================================
# CREATE TRANSACTION RECORD
# ==============================================

def create_transaction_record(
    connection,
    reference_number,
    transaction_type,
    source_account_id,
    destination_account_id,
    amount_paise,
    description
):

    cursor = connection.execute(
        """
        INSERT INTO transactions (
            reference_number,
            transaction_type,
            source_account_id,
            destination_account_id,
            amount_paise,
            status,
            description
        )

        VALUES (?, ?, ?, ?, ?, 'SUCCESS', ?)
        """,
        (
            reference_number,
            transaction_type,
            source_account_id,
            destination_account_id,
            amount_paise,
            description
        )
    )

    return cursor.lastrowid


# ==============================================
# CASH DEPOSIT
# ==============================================

def deposit(account_id, amount_paise, description=None):

    account_id = validate_account_id(account_id)

    amount_paise = validate_amount(amount_paise)

    description = validate_description(description)

    with get_connection() as connection:

        # Lock the database for this operation.
        # This prevents simultaneous balance updates.

        connection.execute("BEGIN IMMEDIATE")

        # Verify account

        account = get_active_account(
            connection,
            account_id
        )

        # Generate reference

        reference_number = generate_unique_reference(
            connection
        )

        # Update account balance

        connection.execute(
            """
            UPDATE accounts

            SET balance_paise = balance_paise + ?,
                updated_at = CURRENT_TIMESTAMP

            WHERE id = ?
            AND status = 'ACTIVE'
            """,
            (
                amount_paise,
                account_id
            )
        )

        # Create transaction record

        transaction_id = create_transaction_record(
            connection=connection,
            reference_number=reference_number,
            transaction_type="DEPOSIT",
            source_account_id=None,
            destination_account_id=account_id,
            amount_paise=amount_paise,
            description=description or "Cash deposit"
        )

        # Record audit log

        record_audit_log(
            connection=connection,
            actor_type="CUSTOMER",
            actor_id=account["customer_id"],
            action="CASH_DEPOSIT",
            description=(
                f"Cash deposit of {amount_paise} paise "
                f"into account {account['account_number']}. "
                f"Reference: {reference_number}"
            )
        )

        # Get updated balance

        updated_account = connection.execute(
            """
            SELECT balance_paise

            FROM accounts

            WHERE id = ?
            """,
            (account_id,)
        ).fetchone()

        return {
            "transaction_id": transaction_id,
            "reference_number": reference_number,
            "transaction_type": "DEPOSIT",
            "account_id": account_id,
            "amount_paise": amount_paise,
            "balance_paise": updated_account["balance_paise"],
            "status": "SUCCESS"
        }


# ==============================================
# DAILY WITHDRAWAL LIMIT
# ==============================================

def get_or_create_daily_limit(connection, account_id, today):

    connection.execute(
        """
        INSERT OR IGNORE INTO daily_limits (
            account_id,
            limit_date,
            withdrawal_limit_paise,
            withdrawn_paise
        )

        VALUES (?, ?, ?, 0)
        """,
        (
            account_id,
            today,
            DAILY_WITHDRAWAL_LIMIT_PAISE
        )
    )

    daily_limit = connection.execute(
        """
        SELECT
            id,
            withdrawal_limit_paise,
            withdrawn_paise

        FROM daily_limits

        WHERE account_id = ?
        AND limit_date = ?
        """,
        (
            account_id,
            today
        )
    ).fetchone()

    return daily_limit



# ==============================================
# CASH WITHDRAWAL WITH PHYSICAL CASH DISPENSING
# ==============================================

def withdraw(account_id, amount_paise, description=None):

    account_id = validate_account_id(account_id)

    amount_paise = validate_amount(amount_paise)

    description = validate_description(description)

    # Check per-transaction limit

    if amount_paise > MAX_WITHDRAWAL_PAISE:

        raise AccountError(
            "Maximum withdrawal per transaction is ₹10,000."
        )

    # ATM supports ₹100, ₹200 and ₹500 notes.
    # Therefore, the amount must be a multiple of ₹100.

    if amount_paise % 10000 != 0:

        raise AccountError(
            "ATM can dispense withdrawal amounts "
            "in multiples of ₹100."
        )

    today = date.today().isoformat()

    with get_connection() as connection:

        # Start one atomic database transaction.

        connection.execute("BEGIN IMMEDIATE")

        # Verify customer account.

        account = get_active_account(
            connection,
            account_id
        )

        # Check available account balance.

        if account["balance_paise"] < amount_paise:

            raise AccountError(
                "Insufficient account balance."
            )

        # Check daily withdrawal limit.

        daily_limit = get_or_create_daily_limit(
            connection,
            account_id,
            today
        )

        remaining_limit = (
            daily_limit["withdrawal_limit_paise"]
            - daily_limit["withdrawn_paise"]
        )

        if amount_paise > remaining_limit:

            raise AccountError(
                "Daily withdrawal limit exceeded. "
                "Maximum daily limit is ₹25,000."
            )

        # Calculate and reserve the physical cash.
        # This operation uses the same database transaction.
        # If anything later fails, the inventory update rolls back.

        dispensed_notes = dispense_cash(
            connection,
            amount_paise
        )

        # Update daily withdrawal usage.

        cursor = connection.execute(
            """
            UPDATE daily_limits

            SET withdrawn_paise = withdrawn_paise + ?

            WHERE id = ?

            AND withdrawn_paise + ?
                <= withdrawal_limit_paise
            """,
            (
                amount_paise,
                daily_limit["id"],
                amount_paise
            )
        )

        if cursor.rowcount != 1:

            raise AccountError(
                "Daily withdrawal limit exceeded."
            )

        # Deduct money from customer account.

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
                account_id,
                amount_paise
            )
        )

        if cursor.rowcount != 1:

            raise AccountError(
                "Unable to complete withdrawal."
            )

        # Generate transaction reference.

        reference_number = generate_unique_reference(
            connection
        )

        # Create transaction record.

        transaction_id = create_transaction_record(
            connection=connection,
            reference_number=reference_number,
            transaction_type="WITHDRAWAL",
            source_account_id=account_id,
            destination_account_id=None,
            amount_paise=amount_paise,
            description=description or "ATM cash withdrawal"
        )

        # Record customer audit log.

        record_audit_log(
            connection=connection,
            actor_type="CUSTOMER",
            actor_id=account["customer_id"],
            action="CASH_WITHDRAWAL",
            description=(
                f"Cash withdrawal of {amount_paise} paise "
                f"from account {account['account_number']}. "
                f"Reference: {reference_number}. "
                f"Notes dispensed: {dispensed_notes}"
            )
        )

        # Get updated account balance.

        updated_account = connection.execute(
            """
            SELECT balance_paise

            FROM accounts

            WHERE id = ?
            """,
            (account_id,)
        ).fetchone()

        # Return complete withdrawal result.

        return {
            "transaction_id": transaction_id,
            "reference_number": reference_number,
            "transaction_type": "WITHDRAWAL",
            "account_id": account_id,
            "amount_paise": amount_paise,
            "balance_paise": updated_account["balance_paise"],
            "dispensed_notes": dispensed_notes,
            "daily_withdrawn_paise": (
                daily_limit["withdrawn_paise"]
                + amount_paise
            ),
            "remaining_daily_limit_paise": (
                remaining_limit - amount_paise
            ),
            "status": "SUCCESS"
        }



# ==============================================
# GET TRANSACTION BY REFERENCE
# ==============================================

def get_transaction_by_reference(reference_number):

    if (
        not isinstance(reference_number, str)
        or not reference_number.strip()
    ):
        raise ValidationError(
            "Invalid transaction reference."
        )

    reference_number = reference_number.strip().upper()

    with get_connection() as connection:

        transaction = connection.execute(
            """
            SELECT *

            FROM transactions

            WHERE reference_number = ?
            """,
            (reference_number,)
        ).fetchone()

        if transaction is None:
            return None

        return dict(transaction)


# ==============================================
# GET ACCOUNT TRANSACTION HISTORY
# ==============================================

def get_account_transactions(
    account_id,
    limit=DEFAULT_HISTORY_LIMIT
):

    account_id = validate_account_id(account_id)

    if (
        isinstance(limit, bool)
        or not isinstance(limit, int)
        or not 1 <= limit <= 500
    ):
        raise ValidationError(
            "Transaction history limit must be between 1 and 500."
        )

    with get_connection() as connection:

        account = connection.execute(
            """
            SELECT id

            FROM accounts

            WHERE id = ?
            """,
            (account_id,)
        ).fetchone()

        if account is None:

            raise NotFoundError(
                "Bank account does not exist."
            )

        transactions = connection.execute(
            """
            SELECT *

            FROM transactions

            WHERE source_account_id = ?
            OR destination_account_id = ?

            ORDER BY created_at DESC, id DESC

            LIMIT ?
            """,
            (
                account_id,
                account_id,
                limit
            )
        ).fetchall()

        return [
            dict(transaction)
            for transaction in transactions
        ]


# ==============================================
# GET DAILY WITHDRAWAL USAGE
# ==============================================

def get_daily_withdrawal_usage(account_id, limit_date=None):

    account_id = validate_account_id(account_id)

    if limit_date is None:
        limit_date = date.today().isoformat()

    if not isinstance(limit_date, str):

        raise ValidationError(
            "Invalid withdrawal limit date."
        )

    try:
        date.fromisoformat(limit_date)

    except ValueError:

        raise ValidationError(
            "Date must use YYYY-MM-DD format."
        )

    with get_connection() as connection:

        account = connection.execute(
            """
            SELECT id

            FROM accounts

            WHERE id = ?
            """,
            (account_id,)
        ).fetchone()

        if account is None:

            raise NotFoundError(
                "Bank account does not exist."
            )

        daily_limit = connection.execute(
            """
            SELECT
                account_id,
                limit_date,
                withdrawal_limit_paise,
                withdrawn_paise

            FROM daily_limits

            WHERE account_id = ?
            AND limit_date = ?
            """,
            (
                account_id,
                limit_date
            )
        ).fetchone()

        if daily_limit is None:

            return {
                "account_id": account_id,
                "limit_date": limit_date,
                "withdrawal_limit_paise": (
                    DAILY_WITHDRAWAL_LIMIT_PAISE
                ),
                "withdrawn_paise": 0,
                "remaining_paise": (
                    DAILY_WITHDRAWAL_LIMIT_PAISE
                )
            }

        return {
            "account_id": account_id,
            "limit_date": daily_limit["limit_date"],
            "withdrawal_limit_paise": (
                daily_limit["withdrawal_limit_paise"]
            ),
            "withdrawn_paise": daily_limit["withdrawn_paise"],
            "remaining_paise": (
                daily_limit["withdrawal_limit_paise"]
                - daily_limit["withdrawn_paise"]
            )
        }


# ==============================================
# CASH DEPOSIT CONFIGURATION
# ==============================================

CASH_DENOMINATIONS_PAISE = {
    100: 10000,
    200: 20000,
    500: 50000,
}


# ==============================================
# VALIDATE CASH NOTES
# ==============================================

def validate_cash_notes(notes):

    if not isinstance(notes, dict):
        raise ValidationError(
            "Cash notes must be provided as a dictionary."
        )

    if not notes:
        raise ValidationError(
            "Please provide at least one cash note."
        )

    total_amount_paise = 0
    validated_notes = {}

    for denomination, note_count in notes.items():

        # Validate denomination

        if (
            isinstance(denomination, bool)
            or not isinstance(denomination, int)
            or denomination not in CASH_DENOMINATIONS_PAISE
        ):
            raise ValidationError(
                "Accepted denominations are ₹100, ₹200 and ₹500."
            )

        # Validate note count

        if (
            isinstance(note_count, bool)
            or not isinstance(note_count, int)
            or note_count < 0
        ):
            raise ValidationError(
                "Note count must be a non-negative integer."
            )

        validated_notes[denomination] = note_count

        total_amount_paise += (
            CASH_DENOMINATIONS_PAISE[denomination] * note_count
        )

    if total_amount_paise <= 0:
        raise ValidationError(
            "Deposit must contain at least one note."
        )

    return validated_notes, total_amount_paise


# ==============================================
# CASH DEPOSIT WITH INVENTORY UPDATE
# ==============================================

def deposit_cash(account_id, notes, description=None):

    # Validate account

    account_id = validate_account_id(account_id)

    # Validate notes and calculate total

    validated_notes, amount_paise = validate_cash_notes(notes)

    # Validate description

    description = validate_description(description)

    with get_connection() as connection:

        # Start one atomic database transaction

        connection.execute("BEGIN IMMEDIATE")

        # Verify destination account

        account = get_active_account(
            connection,
            account_id
        )

        # Create inventory rows for accepted denominations
        # Existing note counts will not be overwritten.

        for denomination_paise in CASH_DENOMINATIONS_PAISE.values():

            connection.execute(
                """
                INSERT OR IGNORE INTO atm_inventory (
                    denomination_paise,
                    note_count
                )
                VALUES (?, 0)
                """,
                (denomination_paise,)
            )

        # Update physical ATM cash inventory

        for denomination, note_count in validated_notes.items():

            if note_count == 0:
                continue

            denomination_paise = (
                CASH_DENOMINATIONS_PAISE[denomination]
            )

            cursor = connection.execute(
                """
                UPDATE atm_inventory

                SET note_count = note_count + ?,
                    updated_at = CURRENT_TIMESTAMP

                WHERE denomination_paise = ?
                """,
                (
                    note_count,
                    denomination_paise
                )
            )

            if cursor.rowcount != 1:
                raise AccountError(
                    "Unable to update ATM cash inventory."
                )

        # Generate unique transaction reference

        reference_number = generate_unique_reference(
            connection
        )

        # Credit customer's account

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
                account_id
            )
        )

        if cursor.rowcount != 1:
            raise AccountError(
                "Unable to credit the bank account."
            )

        # Create transaction record

        transaction_id = create_transaction_record(
            connection=connection,
            reference_number=reference_number,
            transaction_type="DEPOSIT",
            source_account_id=None,
            destination_account_id=account_id,
            amount_paise=amount_paise,
            description=description or "ATM cash deposit"
        )

        # Record audit log

        record_audit_log(
            connection=connection,
            actor_type="CUSTOMER",
            actor_id=account["customer_id"],
            action="ATM_CASH_DEPOSIT",
            description=(
                f"ATM cash deposit of {amount_paise} paise "
                f"into account {account['account_number']}. "
                f"Reference: {reference_number}"
            )
        )

        # Get updated account balance

        updated_account = connection.execute(
            """
            SELECT balance_paise

            FROM accounts

            WHERE id = ?
            """,
            (account_id,)
        ).fetchone()

        # Get transaction creation date

        transaction = connection.execute(
            """
            SELECT created_at

            FROM transactions

            WHERE id = ?
            """,
            (transaction_id,)
        ).fetchone()

        # Return deposit result

        return {
            "transaction_id": transaction_id,
            "reference_number": reference_number,
            "transaction_type": "DEPOSIT",
            "account_id": account_id,
            "account_number": account["account_number"],
            "notes": validated_notes,
            "amount_paise": amount_paise,
            "balance_paise": updated_account["balance_paise"],
            "created_at": transaction["created_at"],
            "status": "SUCCESS"
        }


# ==============================================
# GENERATE DEPOSIT RECEIPT
# ==============================================

def generate_deposit_receipt(deposit_result):

    if not isinstance(deposit_result, dict):
        raise ValidationError(
            "Invalid deposit receipt details."
        )

    required_fields = (
        "reference_number",
        "account_number",
        "amount_paise",
        "balance_paise",
        "created_at",
        "notes"
    )

    for field in required_fields:

        if field not in deposit_result:
            raise ValidationError(
                "Incomplete deposit receipt details."
            )

    amount_rupees = deposit_result["amount_paise"] / 100
    balance_rupees = deposit_result["balance_paise"] / 100

    receipt_lines = [
        "========================================",
        "             COREBANK ATM",
        "           CASH DEPOSIT RECEIPT",
        "========================================",
        f"Reference : {deposit_result['reference_number']}",
        f"Account   : {deposit_result['account_number']}",
        f"Date      : {deposit_result['created_at']}",
        "----------------------------------------",
        "           CASH DETAILS",
        "----------------------------------------"
    ]

    for denomination in sorted(deposit_result["notes"]):

        note_count = deposit_result["notes"][denomination]

        if note_count > 0:

            receipt_lines.append(
                f"Rs. {denomination} x {note_count}"
            )

    receipt_lines.extend([
        "----------------------------------------",
        f"Deposit Amount : Rs. {amount_rupees:.2f}",
        f"New Balance    : Rs. {balance_rupees:.2f}",
        "Transaction    : SUCCESS",
        "========================================",
        "       Thank you for banking with us!",
        "========================================"
    ])

    return "\n".join(receipt_lines)
