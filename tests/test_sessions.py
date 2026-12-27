
import unittest
import tempfile

from pathlib import Path
from datetime import timedelta

import core.database as database

from modules.customers import register_customer
from modules.accounts import create_account
from modules.cards import issue_card

from modules.sessions import (
    create_session,
    get_session,
    validate_session,
    logout_session,
    expire_inactive_sessions,
    hash_session_token,
    get_current_time,
    format_datetime
)

from core.exceptions import (
    AuthenticationError,
    ValidationError
)


class SessionManagementTests(unittest.TestCase):

    def setUp(self):

        self.temp_dir = tempfile.TemporaryDirectory()

        self.original_database_path = database.DATABASE_PATH
        self.original_database_dir = database.DATABASE_DIR

        database.DATABASE_DIR = Path(self.temp_dir.name)

        database.DATABASE_PATH = (
            database.DATABASE_DIR / "test_atm.db"
        )

        database.initialize_database()

        # Create test customer.

        customer = register_customer(
            full_name="Test Customer",
            email="test@example.com",
            phone="9876543210"
        )

        self.customer_id = customer["id"]

        # Create test account.

        account = create_account(
            self.customer_id,
            "SAVINGS"
        )

        self.account_id = account["id"]

        # Issue ATM card.

        card = issue_card(self.account_id)

        self.card_id = card["id"]

        # Authentication details used by create_session().

        self.authenticated_customer = {
            "customer_id": self.customer_id,
            "account_id": self.account_id,
            "card_id": self.card_id
        }

        # Create a test session.

        self.session = create_session(
            self.authenticated_customer
        )

        self.session_token = self.session["session_token"]

    def tearDown(self):

        database.DATABASE_PATH = self.original_database_path
        database.DATABASE_DIR = self.original_database_dir

        self.temp_dir.cleanup()

    # ======================================
    # CREATE SESSION TESTS
    # ======================================

    def test_create_session(self):

        self.assertIsNotNone(
            self.session["session_id"]
        )

        self.assertTrue(
            self.session_token
        )

        self.assertEqual(
            self.session["status"],
            "ACTIVE"
        )


    def test_session_token_is_hashed(self):

        expected_hash = hash_session_token(
            self.session_token
        )

        with database.get_connection() as connection:

            stored_session = connection.execute(
                """
                SELECT session_token_hash

                FROM atm_sessions

                WHERE id = ?
                """,
                (self.session["session_id"],)
            ).fetchone()

        self.assertIsNotNone(stored_session)

        self.assertEqual(
            stored_session["session_token_hash"],
            expected_hash
        )

        self.assertNotEqual(
            stored_session["session_token_hash"],
            self.session_token
        )


    def test_invalid_session_details(self):

        with self.assertRaises(ValidationError):

            create_session(None)

    # ======================================
    # VALIDATE SESSION TESTS
    # ======================================

    def test_validate_session(self):

        result = validate_session(
            self.session_token
        )

        self.assertEqual(
            result["status"],
            "ACTIVE"
        )

        self.assertEqual(
            result["customer_id"],
            self.customer_id
        )

        self.assertEqual(
            result["account_id"],
            self.account_id
        )

    def test_invalid_session_token(self):

        with self.assertRaises(AuthenticationError):

            validate_session("invalid-session-token")

    def test_empty_session_token(self):

        with self.assertRaises(ValidationError):

            validate_session("")

    def test_expired_session(self):

        token_hash = hash_session_token(
            self.session_token
        )

        expired_time = get_current_time() - timedelta(minutes=5)

        with database.get_connection() as connection:

            connection.execute(
                """
                UPDATE atm_sessions

                SET expires_at = ?

                WHERE session_token_hash = ?
                """,
                (
                    format_datetime(expired_time),
                    token_hash
                )
            )

        with self.assertRaises(AuthenticationError):

            validate_session(self.session_token)

        stored_session = get_session(
            self.session_token
        )

        self.assertEqual(
            stored_session["status"],
            "EXPIRED"
        )

    # ======================================
    # LOGOUT TESTS
    # ======================================

    def test_logout_session(self):

        result = logout_session(
            self.session_token
        )

        self.assertTrue(result)

        stored_session = get_session(
            self.session_token
        )

        self.assertEqual(
            stored_session["status"],
            "LOGGED_OUT"
        )

    def test_logout_already_logged_out_session(self):

        logout_session(self.session_token)

        result = logout_session(
            self.session_token
        )

        self.assertFalse(result)

    # ======================================
    # AUTOMATIC EXPIRY TESTS
    # ======================================

    def test_expire_inactive_sessions(self):

        token_hash = hash_session_token(
            self.session_token
        )

        expired_time = get_current_time() - timedelta(minutes=5)

        with database.get_connection() as connection:

            connection.execute(
                """
                UPDATE atm_sessions

                SET expires_at = ?

                WHERE session_token_hash = ?
                """,
                (
                    format_datetime(expired_time),
                    token_hash
                )
            )

        expired_count = expire_inactive_sessions()

        self.assertEqual(expired_count, 1)

        stored_session = get_session(
            self.session_token
        )

        self.assertEqual(
            stored_session["status"],
            "EXPIRED"
        )


if __name__ == "__main__":

    unittest.main()
