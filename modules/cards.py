
import calendar
import secrets
from datetime import date

from core.database import get_connection
from core.security import hash_pin, verify_pin
from core.exceptions import ValidationError, NotFoundError


CARD_NUMBER_LENGTH = 16
CARD_VALIDITY_YEARS = 5

CARD_STATUSES = ("ACTIVE", "BLOCKED", "EXPIRED")


# ==========================================
# CARD NUMBER GENERATION
# ==========================================

def generate_card_number():
    """Generate a random 16-digit ATM card number."""

    return "".join(
        str(secrets.randbelow(10))
        for _ in range(CARD_NUMBER_LENGTH)
    )


def generate_atm_pin():
    """Generate a random 4-digit ATM PIN."""

    return f"{secrets.randbelow(10000):04d}"


def validate_card_number(card_number):
    """Validate a 16-digit ATM card number."""

    if not isinstance(card_number, str):
        raise ValidationError("Card number must be text.")

    if len(card_number) != CARD_NUMBER_LENGTH:
        raise ValidationError("Card number must contain 16 digits.")

    if not card_number.isdigit():
        raise ValidationError("Card number must contain digits only.")

    return True


# ==========================================
# ISSUE ATM CARD
# ==========================================

def issue_card(account_id):
    """Issue a new ATM card for an active bank account."""

    if isinstance(account_id, bool) or not isinstance(account_id, int):
        raise ValidationError("Invalid account ID.")

    if account_id <= 0:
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
            raise ValidationError("Bank account not found.")

        if account["status"] != "ACTIVE":
            raise ValidationError(
                "ATM card cannot be issued for an inactive account."
            )

        existing_card = connection.execute(
            """
            SELECT id
            FROM atm_cards
            WHERE account_id = ?
            AND status = 'ACTIVE'
            """,
            (account_id,)
        ).fetchone()

        if existing_card:
            raise ValidationError(
                "This account already has an active ATM card."
            )

        # Generate a unique card number.
        card_number = None

        for _ in range(5):

            generated_number = generate_card_number()

            existing_number = connection.execute(
                """
                SELECT id
                FROM atm_cards
                WHERE card_number = ?
                """,
                (generated_number,)
            ).fetchone()

            if existing_number is None:
                card_number = generated_number
                break

        if card_number is None:
            raise ValidationError(
                "Unable to generate a unique card number. Try again."
            )

        # Generate the initial PIN.
        initial_pin = generate_atm_pin()

        # hash_pin() returns a dictionary, not a tuple.
        pin_data = hash_pin(initial_pin)

        pin_salt = pin_data["salt"]
        pin_hash = pin_data["hash"]

        # Calculate expiry date safely, including leap years.
        today = date.today()

        target_year = today.year + CARD_VALIDITY_YEARS

        target_day = min(
            today.day,
            calendar.monthrange(target_year, today.month)[1]
        )

        expiry_date = date(
            target_year,
            today.month,
            target_day
        )

        cursor = connection.execute(
            """
            INSERT INTO atm_cards (
                account_id,
                card_number,
                pin_salt,
                pin_hash,
                expiry_date,
                status
            )
            VALUES (?, ?, ?, ?, ?, 'ACTIVE')
            """,
            (
                account_id,
                card_number,
                pin_salt,
                pin_hash,
                expiry_date.isoformat()
            )
        )

        return {
            "id": cursor.lastrowid,
            "card_id": cursor.lastrowid,
            "card_number": card_number,
            "initial_pin": initial_pin,
            "expiry_date": expiry_date.isoformat(),
            "status": "ACTIVE"
        }


# ==========================================
# GET CARD BY ID
# ==========================================

def get_card_by_id(card_id):
    """Get ATM card information using card ID."""

    if isinstance(card_id, bool) or not isinstance(card_id, int):
        raise ValidationError("Invalid card ID.")

    if card_id <= 0:
        raise ValidationError("Invalid card ID.")

    with get_connection() as connection:

        card = connection.execute(
            """
            SELECT
                id,
                id AS card_id,
                account_id,
                card_number,
                status,
                expiry_date,
                created_at
            FROM atm_cards
            WHERE id = ?
            """,
            (card_id,)
        ).fetchone()

        if card is None:
            raise NotFoundError("ATM card not found.")

        return dict(card)


# ==========================================
# GET CARD BY CARD NUMBER
# ==========================================

def get_card_by_number(card_number):
    """Get ATM card information using card number."""

    validate_card_number(card_number)

    with get_connection() as connection:

        card = connection.execute(
            """
            SELECT
                id,
                id AS card_id,
                account_id,
                card_number,
                status,
                expiry_date,
                created_at
            FROM atm_cards
            WHERE card_number = ?
            """,
            (card_number,)
        ).fetchone()

        if card is None:
            raise NotFoundError("ATM card not found.")

        return dict(card)


# ==========================================
# GET ALL CARDS FOR AN ACCOUNT
# ==========================================

def get_account_cards(account_id):
    """Get all ATM cards associated with a bank account."""

    if isinstance(account_id, bool) or not isinstance(account_id, int):
        raise ValidationError("Invalid account ID.")

    if account_id <= 0:
        raise ValidationError("Invalid account ID.")

    with get_connection() as connection:

        cards = connection.execute(
            """
            SELECT
                id,
                id AS card_id,
                account_id,
                card_number,
                status,
                expiry_date,
                created_at
            FROM atm_cards
            WHERE account_id = ?
            ORDER BY id DESC
            """,
            (account_id,)
        ).fetchall()

        return [dict(card) for card in cards]


# ==========================================
# VERIFY ATM PIN
# ==========================================

def verify_card_pin(card_number, pin):
    """Verify the PIN associated with an active ATM card."""

    validate_card_number(card_number)

    with get_connection() as connection:

        card = connection.execute(
            """
            SELECT
                id,
                pin_salt,
                pin_hash,
                status,
                expiry_date
            FROM atm_cards
            WHERE card_number = ?
            """,
            (card_number,)
        ).fetchone()

        if card is None:
            raise NotFoundError("ATM card not found.")

        # Inactive cards cannot be used.
        if card["status"] != "ACTIVE":
            return False

        expiry_date = date.fromisoformat(card["expiry_date"])

        if expiry_date < date.today():
            return False

        # verify_pin() returns True or False.
        return verify_pin(
            pin,
            card["pin_salt"],
            card["pin_hash"]
        )


# ==========================================
# CHANGE ATM PIN
# ==========================================

def change_card_pin(card_number, old_pin, new_pin):
    """Change the PIN of an active ATM card."""

    validate_card_number(card_number)

    if (
        not isinstance(new_pin, str)
        or len(new_pin) != 4
        or not new_pin.isdigit()
    ):
        raise ValidationError(
            "New PIN must contain exactly 4 digits."
        )

    if old_pin == new_pin:
        raise ValidationError(
            "New PIN must be different from the old PIN."
        )

    with get_connection() as connection:

        card = connection.execute(
            """
            SELECT
                id,
                pin_salt,
                pin_hash,
                status,
                expiry_date
            FROM atm_cards
            WHERE card_number = ?
            """,
            (card_number,)
        ).fetchone()

        if card is None:
            raise NotFoundError("ATM card not found.")

        if card["status"] != "ACTIVE":
            raise ValidationError("ATM card is not active.")

        expiry_date = date.fromisoformat(card["expiry_date"])

        if expiry_date < date.today():
            raise ValidationError("ATM card has expired.")

        if not verify_pin(
            old_pin,
            card["pin_salt"],
            card["pin_hash"]
        ):
            raise ValidationError("Current PIN is incorrect.")

        # hash_pin() returns a dictionary.
        new_pin_data = hash_pin(new_pin)

        new_salt = new_pin_data["salt"]
        new_hash = new_pin_data["hash"]

        connection.execute(
            """
            UPDATE atm_cards
            SET
                pin_salt = ?,
                pin_hash = ?,
                failed_attempts = 0,
                blocked_until = NULL
            WHERE id = ?
            """,
            (
                new_salt,
                new_hash,
                card["id"]
            )
        )

        return True


# ==========================================
# CHANGE CARD STATUS
# ==========================================

def set_card_status(card_id, status):
    """Change the status of an ATM card."""

    if isinstance(card_id, bool) or not isinstance(card_id, int):
        raise ValidationError("Invalid card ID.")

    if card_id <= 0:
        raise ValidationError("Invalid card ID.")

    if not isinstance(status, str):
        raise ValidationError("Invalid card status.")

    status = status.upper().strip()

    if status not in CARD_STATUSES:
        raise ValidationError("Invalid card status.")

    with get_connection() as connection:

        card = connection.execute(
            """
            SELECT
                id,
                account_id,
                status,
                expiry_date
            FROM atm_cards
            WHERE id = ?
            """,
            (card_id,)
        ).fetchone()

        if card is None:
            raise NotFoundError("ATM card not found.")

        # Expired cards cannot be reactivated.
        if card["status"] == "EXPIRED" and status != "EXPIRED":
            raise ValidationError(
                "An expired card cannot be reactivated."
            )

        if status == "ACTIVE":

            expiry_date = date.fromisoformat(card["expiry_date"])

            if expiry_date < date.today():
                raise ValidationError(
                    "An expired card cannot be activated."
                )

            # One active card per bank account.
            existing_active_card = connection.execute(
                """
                SELECT id
                FROM atm_cards
                WHERE account_id = ?
                AND status = 'ACTIVE'
                AND id != ?
                """,
                (
                    card["account_id"],
                    card_id
                )
            ).fetchone()

            if existing_active_card:
                raise ValidationError(
                    "Another active card already exists for this account."
                )

        connection.execute(
            """
            UPDATE atm_cards
            SET status = ?
            WHERE id = ?
            """,
            (
                status,
                card_id
            )
        )

        updated_card = connection.execute(
            """
            SELECT
                id,
                id AS card_id,
                account_id,
                card_number,
                status,
                expiry_date,
                created_at
            FROM atm_cards
            WHERE id = ?
            """,
            (card_id,)
        ).fetchone()

        return dict(updated_card)


# ==========================================
# LIST ALL ATM CARDS
# ==========================================

def list_cards(limit=1000):
    """Get ATM cards with their customer and account information."""

    if isinstance(limit, bool) or not isinstance(limit, int):
        raise ValidationError("Invalid card list limit.")

    if limit < 1 or limit > 1000:
        raise ValidationError(
            "Card list limit must be between 1 and 1000."
        )

    with get_connection() as connection:

        cards = connection.execute(
            """
            SELECT
                cards.id,
                cards.id AS card_id,
                cards.account_id,
                cards.card_number,
                cards.status,
                cards.expiry_date,
                cards.created_at,

                accounts.account_number,
                accounts.account_type,

                customers.full_name,
                customers.customer_number

            FROM atm_cards AS cards

            INNER JOIN accounts
                ON accounts.id = cards.account_id

            INNER JOIN customers
                ON customers.id = accounts.customer_id

            ORDER BY cards.id DESC

            LIMIT ?
            """,
            (limit,)
        ).fetchall()

        return [dict(card) for card in cards]
