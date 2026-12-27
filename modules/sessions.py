
import hashlib
import secrets

from datetime import datetime, timedelta, timezone

from core.database import get_connection
from core.exceptions import AuthenticationError, ValidationError


# ==========================================
# SESSION CONFIGURATION
# ==========================================

SESSION_TIMEOUT_MINUTES = 2


# ==========================================
# DATE AND TIME HELPERS
# ==========================================

def get_current_time():

    return datetime.now(timezone.utc)


def format_datetime(value):

    return value.isoformat(timespec="seconds")


def parse_datetime(value):

    return datetime.fromisoformat(value)


# ==========================================
# SESSION TOKEN HELPERS
# ==========================================

def generate_session_token():

    return secrets.token_urlsafe(32)


def hash_session_token(token):

    return hashlib.sha256(
        token.encode("utf-8")
    ).hexdigest()


# ==========================================
# CREATE ATM SESSION
# ==========================================

def create_session(authenticated_customer):

    if not isinstance(authenticated_customer, dict):
        raise ValidationError("Invalid authentication details.")

    required_fields = [
        "customer_id",
        "account_id",
        "card_id"
    ]

    for field in required_fields:

        if field not in authenticated_customer:
            raise ValidationError("Invalid authentication details.")

        if not isinstance(authenticated_customer[field], int):
            raise ValidationError("Invalid authentication details.")

    now = get_current_time()

    expires_at = now + timedelta(
        minutes=SESSION_TIMEOUT_MINUTES
    )

    session_token = generate_session_token()

    token_hash = hash_session_token(session_token)

    with get_connection() as connection:

        # Verify that the customer, account and card
        # are still active before creating a session.

        result = connection.execute(
            """
            SELECT
                c.id AS customer_id,
                a.id AS account_id,
                ac.id AS card_id

            FROM customers c

            INNER JOIN accounts a
                ON a.customer_id = c.id

            INNER JOIN atm_cards ac
                ON ac.account_id = a.id

            WHERE c.id = ?
            AND a.id = ?
            AND ac.id = ?

            AND c.status = 'ACTIVE'
            AND a.status = 'ACTIVE'
            AND ac.status = 'ACTIVE'
            """,
            (
                authenticated_customer["customer_id"],
                authenticated_customer["account_id"],
                authenticated_customer["card_id"]
            )
        ).fetchone()

        if result is None:
            raise AuthenticationError(
                "Customer, account or card is not active."
            )

        cursor = connection.execute(
            """
            INSERT INTO atm_sessions (
                session_token_hash,
                customer_id,
                account_id,
                card_id,
                created_at,
                last_activity_at,
                expires_at,
                status
            )

            VALUES (?, ?, ?, ?, ?, ?, ?, 'ACTIVE')
            """,
            (
                token_hash,
                authenticated_customer["customer_id"],
                authenticated_customer["account_id"],
                authenticated_customer["card_id"],
                format_datetime(now),
                format_datetime(now),
                format_datetime(expires_at)
            )
        )

        session_id = cursor.lastrowid

    return {
        "session_id": session_id,
        "session_token": session_token,
        "customer_id": authenticated_customer["customer_id"],
        "account_id": authenticated_customer["account_id"],
        "card_id": authenticated_customer["card_id"],
        "created_at": format_datetime(now),
        "expires_at": format_datetime(expires_at),
        "status": "ACTIVE"
    }


# ==========================================
# GET SESSION
# ==========================================

def get_session(session_token):

    if not isinstance(session_token, str) or not session_token:
        raise ValidationError("Invalid session token.")

    token_hash = hash_session_token(session_token)

    with get_connection() as connection:

        session = connection.execute(
            """
            SELECT
                id AS session_id,
                customer_id,
                account_id,
                card_id,
                created_at,
                last_activity_at,
                expires_at,
                ended_at,
                status

            FROM atm_sessions

            WHERE session_token_hash = ?
            """,
            (token_hash,)
        ).fetchone()

        if session is None:
            return None

        return dict(session)


# ==========================================
# VALIDATE ATM SESSION
# ==========================================



def validate_session(session_token):

    if not isinstance(session_token, str) or not session_token:
        raise ValidationError("Invalid session token.")

    token_hash = hash_session_token(session_token)

    now = get_current_time()

    error_message = None
    session_result = None

    with get_connection() as connection:

        session = connection.execute(
            """
            SELECT
                s.id AS session_id,
                s.customer_id,
                s.account_id,
                s.card_id,
                s.created_at,
                s.last_activity_at,
                s.expires_at,
                s.status,

                c.full_name AS customer_name,
                c.status AS customer_status,

                a.account_number,
                a.balance_paise,
                a.status AS account_status,

                ac.status AS card_status

            FROM atm_sessions s

            INNER JOIN customers c
                ON s.customer_id = c.id

            INNER JOIN accounts a
                ON s.account_id = a.id

            INNER JOIN atm_cards ac
                ON s.card_id = ac.id

            WHERE s.session_token_hash = ?
            """,
            (token_hash,)
        ).fetchone()

        if session is None:
            error_message = "Session not found."

        elif session["status"] != "ACTIVE":
            error_message = "Session is no longer active."

        else:

            expires_at = parse_datetime(session["expires_at"])

            if expires_at <= now:

                connection.execute(
                    """
                    UPDATE atm_sessions

                    SET status = 'EXPIRED',
                        ended_at = ?

                    WHERE id = ?
                    """,
                    (
                        format_datetime(now),
                        session["session_id"]
                    )
                )

                error_message = (
                    "Your ATM session has expired. Please login again."
                )

            elif (
                session["customer_status"] != "ACTIVE"
                or session["account_status"] != "ACTIVE"
                or session["card_status"] != "ACTIVE"
            ):

                connection.execute(
                    """
                    UPDATE atm_sessions

                    SET status = 'LOGGED_OUT',
                        ended_at = ?

                    WHERE id = ?
                    """,
                    (
                        format_datetime(now),
                        session["session_id"]
                    )
                )

                error_message = (
                    "Your customer, account or card is inactive."
                )

            else:

                new_expiry = now + timedelta(
                    minutes=SESSION_TIMEOUT_MINUTES
                )

                connection.execute(
                    """
                    UPDATE atm_sessions

                    SET last_activity_at = ?,
                        expires_at = ?

                    WHERE id = ?
                    """,
                    (
                        format_datetime(now),
                        format_datetime(new_expiry),
                        session["session_id"]
                    )
                )

                session_result = {
                    "session_id": session["session_id"],
                    "customer_id": session["customer_id"],
                    "customer_name": session["customer_name"],
                    "account_id": session["account_id"],
                    "account_number": session["account_number"],
                    "balance_paise": session["balance_paise"],
                    "card_id": session["card_id"],
                    "status": "ACTIVE",
                    "expires_at": format_datetime(new_expiry)
                }

    # Raise errors only after leaving the database context.
    # This allows the database updates to commit.

    if error_message:
        raise AuthenticationError(error_message)

    return session_result




# ==========================================
# LOGOUT ATM SESSION
# ==========================================

def logout_session(session_token):

    if not isinstance(session_token, str) or not session_token:
        raise ValidationError("Invalid session token.")

    token_hash = hash_session_token(session_token)

    now = get_current_time()

    with get_connection() as connection:

        cursor = connection.execute(
            """
            UPDATE atm_sessions

            SET status = 'LOGGED_OUT',
                ended_at = ?

            WHERE session_token_hash = ?
            AND status = 'ACTIVE'
            """,
            (
                format_datetime(now),
                token_hash
            )
        )

        return cursor.rowcount > 0


# ==========================================
# EXPIRE INACTIVE SESSIONS
# ==========================================

def expire_inactive_sessions():

    now = get_current_time()

    with get_connection() as connection:

        cursor = connection.execute(
            """
            UPDATE atm_sessions

            SET status = 'EXPIRED',
                ended_at = ?

            WHERE status = 'ACTIVE'
            AND expires_at <= ?
            """,
            (
                format_datetime(now),
                format_datetime(now)
            )
        )

        return cursor.rowcount
