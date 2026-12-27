
from datetime import datetime, timedelta, timezone

from core.database import get_connection

from core.security import verify_pin

from core.exceptions import (
    AuthenticationError,
    CardBlockedError
)


# ==========================================
# AUTHENTICATION CONFIGURATION
# ==========================================

MAX_PIN_ATTEMPTS = 3

LOCKOUT_MINUTES = 15


# ==========================================
# DATE AND TIME HELPERS
# ==========================================

def get_current_time():

    return datetime.now(timezone.utc)


def format_datetime(value):

    return value.isoformat(timespec="seconds")


# ==========================================
# MASK CARD NUMBER
# ==========================================

def mask_card_number(card_number):

    if not isinstance(card_number, str):
        return "UNKNOWN"

    if len(card_number) < 4:
        return "UNKNOWN"

    return "*" * (len(card_number) - 4) + card_number[-4:]


# ==========================================
# RECORD LOGIN ATTEMPT
# ==========================================

def record_login_attempt(
    connection,
    card_number,
    success,
    description
):

    connection.execute(
        """
        INSERT INTO login_attempts (
            card_number,
            success,
            description
        )

        VALUES (?, ?, ?)
        """,
        (
            mask_card_number(card_number),
            int(success),
            description
        )
    )


# ==========================================
# AUTHENTICATE ATM CARD
# ==========================================

def authenticate_card(card_number, pin):

    if not isinstance(card_number, str):
        raise AuthenticationError("Invalid card credentials.")

    card_number = card_number.strip()

    if not card_number.isdigit() or not 12 <= len(card_number) <= 19:
        raise AuthenticationError("Invalid card credentials.")

    if not isinstance(pin, str) or not pin.isdigit() or len(pin) != 4:
        raise AuthenticationError("Invalid card credentials.")

    error_message = None

    authenticated_customer = None

    now = get_current_time()

    with get_connection() as connection:

        # ==================================
        # FIND CARD AND RELATED ACCOUNT
        # ==================================

        query = """

            SELECT

                ac.id AS card_id,
                ac.card_number,
                ac.pin_salt,
                ac.pin_hash,
                ac.failed_attempts,
                ac.blocked_until,
                ac.status AS card_status,

                a.id AS account_id,
                a.account_number,
                a.balance_paise,
                a.status AS account_status,

                c.id AS customer_id,
                c.full_name,
                c.status AS customer_status

            FROM atm_cards ac

            INNER JOIN accounts a
                ON ac.account_id = a.id

            INNER JOIN customers c
                ON a.customer_id = c.id

            WHERE ac.card_number = ?

        """

        card = connection.execute(
            query,
            (card_number,)
        ).fetchone()

        # ==================================
        # CARD NOT FOUND
        # ==================================

        if card is None:

            record_login_attempt(
                connection,
                card_number,
                False,
                "Invalid card credentials"
            )

            error_message = "Invalid card credentials."

        # ==================================
        # CARD STATUS CHECK
        # ==================================

        elif card["card_status"] != "ACTIVE":

            record_login_attempt(
                connection,
                card_number,
                False,
                "Card is not active"
            )

            error_message = "This ATM card is blocked or inactive."

        # ==================================
        # ACCOUNT STATUS CHECK
        # ==================================

        elif card["account_status"] != "ACTIVE":

            record_login_attempt(
                connection,
                card_number,
                False,
                "Account is not active"
            )

            error_message = "Your bank account is not active."

        # ==================================
        # CUSTOMER STATUS CHECK
        # ==================================

        elif card["customer_status"] != "ACTIVE":

            record_login_attempt(
                connection,
                card_number,
                False,
                "Customer is not active"
            )

            error_message = "Customer account is not active."

        else:

            # ==================================
            # TEMPORARY LOCKOUT CHECK
            # ==================================

            blocked_until = card["blocked_until"]

            if blocked_until:

                lockout_time = datetime.fromisoformat(
                    blocked_until
                )

                if lockout_time > now:

                    record_login_attempt(
                        connection,
                        card_number,
                        False,
                        "Temporary card lockout"
                    )

                    error_message = (
                        "Card temporarily locked. "
                        "Please try again later."
                    )

                else:

                    # Temporary lockout has expired.

                    connection.execute(
                        """
                        UPDATE atm_cards

                        SET failed_attempts = 0,
                            blocked_until = NULL

                        WHERE id = ?
                        """,
                        (card["card_id"],)
                    )

            # ==================================
            # PIN VERIFICATION
            # ==================================

            if error_message is None:

                pin_valid = verify_pin(
                    pin,
                    card["pin_salt"],
                    card["pin_hash"]
                )

                if not pin_valid:

                    attempts = card["failed_attempts"]

                    # A previous lockout may have expired.

                    if blocked_until:

                        lockout_time = datetime.fromisoformat(
                            blocked_until
                        )

                        if lockout_time <= now:
                            attempts = 0

                    attempts += 1

                    if attempts >= MAX_PIN_ATTEMPTS:

                        new_lockout = now + timedelta(
                            minutes=LOCKOUT_MINUTES
                        )

                        connection.execute(
                            """
                            UPDATE atm_cards

                            SET failed_attempts = ?,
                                blocked_until = ?

                            WHERE id = ?
                            """,
                            (
                                attempts,
                                format_datetime(new_lockout),
                                card["card_id"]
                            )
                        )

                        record_login_attempt(
                            connection,
                            card_number,
                            False,
                            "Card temporarily locked after failed PIN attempts"
                        )

                        error_message = (
                            "Maximum PIN attempts reached. "
                            "Your card is temporarily locked for 15 minutes."
                        )

                    else:

                        connection.execute(
                            """
                            UPDATE atm_cards

                            SET failed_attempts = ?

                            WHERE id = ?
                            """,
                            (
                                attempts,
                                card["card_id"]
                            )
                        )

                        record_login_attempt(
                            connection,
                            card_number,
                            False,
                            "Incorrect ATM PIN"
                        )

                        remaining = MAX_PIN_ATTEMPTS - attempts

                        error_message = (
                            f"Incorrect PIN. "
                            f"{remaining} attempts remaining."
                        )

                else:

                    # ==================================
                    # SUCCESSFUL AUTHENTICATION
                    # ==================================

                    connection.execute(
                        """
                        UPDATE atm_cards

                        SET failed_attempts = 0,
                            blocked_until = NULL

                        WHERE id = ?
                        """,
                        (card["card_id"],)
                    )

                    record_login_attempt(
                        connection,
                        card_number,
                        True,
                        "ATM card authentication successful"
                    )

                    authenticated_customer = {

                        "customer_id": card["customer_id"],

                        "customer_name": card["full_name"],

                        "account_id": card["account_id"],

                        "account_number": card["account_number"],

                        "balance_paise": card["balance_paise"],

                        "card_id": card["card_id"]

                    }

    # Raise errors only AFTER the connection context
    # has completed and recorded the failed attempt.

    if error_message:

        if "temporarily locked" in error_message.lower():
            raise CardBlockedError(error_message)

        raise AuthenticationError(error_message)

    return authenticated_customer
