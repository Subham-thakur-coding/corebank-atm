
import tempfile
import unittest

from pathlib import Path
from unittest.mock import patch

import core.database as database

from core.exceptions import (
    ValidationError,
    AccountError,
    NotFoundError
)

from modules.transfers import (
    transfer_funds,
    validate_destination_account_number
)


class FundTransferTests(unittest.TestCase):

    def setUp(self):

        # Create temporary database directory

        self.temp_directory = tempfile.TemporaryDirectory()

        self.original_database_path = database.DATABASE_PATH
        self.original_database_dir = database.DATABASE_DIR

        database.DATABASE_DIR = Path(
            self.temp_directory.name
        )

        database.DATABASE_PATH = (
            database.DATABASE_DIR / "test_atm.db"
        )

        # Initialize temporary database

        database.initialize_database()

        # Create source and destination customers

        with database.get_connection() as connection:

            connection.execute(
                """
                INSERT INTO customers (
                    customer_number,
                    full_name,
                    status
                )
                VALUES (?, ?, ?)
                """,
                ("CB1000000001", "Source Customer", "ACTIVE")
            )

            connection.execute(
                """
                INSERT INTO customers (
                    customer_number,
                    full_name,
                    status
                )
                VALUES (?, ?, ?)
                """,
                ("CB1000000002", "Destination Customer", "ACTIVE")
            )

            # Get customer IDs

            customers = connection.execute(
                """
                SELECT id, customer_number

                FROM customers

                ORDER BY id
                """
            ).fetchall()

            self.source_customer_id = customers[0]["id"]
            self.destination_customer_id = customers[1]["id"]

            # Create source account with ₹20,000

            connection.execute(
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
                    self.source_customer_id,
                    "100000000001",
                    "SAVINGS",
                    2_000_000,
                    "ACTIVE"
                )
            )

            # Create destination account with ₹5,000

            connection.execute(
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
                    self.destination_customer_id,
                    "200000000002",
                    "SAVINGS",
                    500_000,
                    "ACTIVE"
                )
            )

            # Get account IDs

            accounts = connection.execute(
                """
                SELECT id, account_number

                FROM accounts

                ORDER BY id
                """
            ).fetchall()

            self.source_account_id = accounts[0]["id"]
            self.destination_account_id = accounts[1]["id"]

            # Add destination as a saved beneficiary

            connection.execute(
                """
                INSERT INTO beneficiaries (
                    customer_id,
                    beneficiary_name,
                    account_number
                )
                VALUES (?, ?, ?)
                """,
                (
                    self.source_customer_id,
                    "Destination Customer",
                    "200000000002"
                )
            )

    def tearDown(self):

        # Restore original database settings

        database.DATABASE_PATH = self.original_database_path
        database.DATABASE_DIR = self.original_database_dir

        # Remove temporary database

        self.temp_directory.cleanup()

    # ==========================================
    # HELPER METHODS
    # ==========================================

    def get_balance(self, account_id):

        with database.get_connection() as connection:

            account = connection.execute(
                """
                SELECT balance_paise

                FROM accounts

                WHERE id = ?
                """,
                (account_id,)
            ).fetchone()

            return account["balance_paise"]

    def get_transaction_count(self):

        with database.get_connection() as connection:

            result = connection.execute(
                """
                SELECT COUNT(*) AS total

                FROM transactions
                """
            ).fetchone()

            return result["total"]

    def get_audit_count(self):

        with database.get_connection() as connection:

            result = connection.execute(
                """
                SELECT COUNT(*) AS total

                FROM audit_logs
                """
            ).fetchone()

            return result["total"]

    # ==========================================
    # VALIDATION TESTS
    # ==========================================

    def test_valid_destination_account_number(self):

        result = validate_destination_account_number(
            "200000000002"
        )

        self.assertEqual(
            result,
            "200000000002"
        )

    def test_invalid_destination_account_number(self):

        with self.assertRaises(ValidationError):

            validate_destination_account_number(
                "12345"
            )

    def test_destination_account_number_must_be_text(self):

        with self.assertRaises(ValidationError):

            validate_destination_account_number(
                200000000002
            )

    # ==========================================
    # SUCCESSFUL TRANSFER TESTS
    # ==========================================

    def test_successful_transfer(self):

        result = transfer_funds(
            source_account_id=self.source_account_id,
            destination_account_number="200000000002",
            amount_paise=300_000
        )

        self.assertEqual(
            result["status"],
            "SUCCESS"
        )

        self.assertEqual(
            result["transaction_type"],
            "TRANSFER"
        )

        self.assertEqual(
            result["amount_paise"],
            300_000
        )

        self.assertEqual(
            self.get_balance(self.source_account_id),
            1_700_000
        )

        self.assertEqual(
            self.get_balance(self.destination_account_id),
            800_000
        )

    def test_transfer_creates_transaction(self):

        result = transfer_funds(
            self.source_account_id,
            "200000000002",
            300_000
        )

        with database.get_connection() as connection:

            transaction = connection.execute(
                """
                SELECT *

                FROM transactions

                WHERE id = ?
                """,
                (result["transaction_id"],)
            ).fetchone()

        self.assertIsNotNone(transaction)

        self.assertEqual(
            transaction["transaction_type"],
            "TRANSFER"
        )

        self.assertEqual(
            transaction["source_account_id"],
            self.source_account_id
        )

        self.assertEqual(
            transaction["destination_account_id"],
            self.destination_account_id
        )

        self.assertEqual(
            transaction["amount_paise"],
            300_000
        )

        self.assertEqual(
            transaction["status"],
            "SUCCESS"
        )

    def test_transfer_creates_audit_log(self):

        transfer_funds(
            self.source_account_id,
            "200000000002",
            300_000
        )

        with database.get_connection() as connection:

            audit = connection.execute(
                """
                SELECT *

                FROM audit_logs

                WHERE action = 'FUND_TRANSFER'
                """
            ).fetchone()

        self.assertIsNotNone(audit)

        self.assertEqual(
            audit["actor_type"],
            "CUSTOMER"
        )

        self.assertEqual(
            audit["actor_id"],
            self.source_customer_id
        )

    def test_transfer_returns_updated_balances(self):

        result = transfer_funds(
            self.source_account_id,
            "200000000002",
            300_000
        )

        self.assertEqual(
            result["source_balance_paise"],
            1_700_000
        )

        self.assertEqual(
            result["destination_balance_paise"],
            800_000
        )

    # ==========================================
    # ACCOUNT VALIDATION TESTS
    # ==========================================

    def test_transfer_rejects_missing_source_account(self):

        with self.assertRaises(NotFoundError):

            transfer_funds(
                9999,
                "200000000002",
                300_000
            )

    def test_transfer_rejects_missing_destination_account(self):

        # Add a beneficiary entry for a nonexistent account

        with database.get_connection() as connection:

            connection.execute(
                """
                INSERT INTO beneficiaries (
                    customer_id,
                    beneficiary_name,
                    account_number
                )
                VALUES (?, ?, ?)
                """,
                (
                    self.source_customer_id,
                    "Unknown Account",
                    "300000000003"
                )
            )

        with self.assertRaises(NotFoundError):

            transfer_funds(
                self.source_account_id,
                "300000000003",
                300_000
            )

    def test_transfer_rejects_inactive_source_account(self):

        with database.get_connection() as connection:

            connection.execute(
                """
                UPDATE accounts

                SET status = 'FROZEN'

                WHERE id = ?
                """,
                (self.source_account_id,)
            )

        with self.assertRaises(AccountError):

            transfer_funds(
                self.source_account_id,
                "200000000002",
                300_000
            )

    def test_transfer_rejects_inactive_destination_account(self):

        with database.get_connection() as connection:

            connection.execute(
                """
                UPDATE accounts

                SET status = 'FROZEN'

                WHERE id = ?
                """,
                (self.destination_account_id,)
            )

        with self.assertRaises(AccountError):

            transfer_funds(
                self.source_account_id,
                "200000000002",
                300_000
            )

    def test_transfer_rejects_inactive_source_customer(self):

        with database.get_connection() as connection:

            connection.execute(
                """
                UPDATE customers

                SET status = 'INACTIVE'

                WHERE id = ?
                """,
                (self.source_customer_id,)
            )

        with self.assertRaises(AccountError):

            transfer_funds(
                self.source_account_id,
                "200000000002",
                300_000
            )

    def test_transfer_rejects_inactive_destination_customer(self):

        with database.get_connection() as connection:

            connection.execute(
                """
                UPDATE customers

                SET status = 'INACTIVE'

                WHERE id = ?
                """,
                (self.destination_customer_id,)
            )

        with self.assertRaises(AccountError):

            transfer_funds(
                self.source_account_id,
                "200000000002",
                300_000
            )

    # ==========================================
    # BENEFICIARY VALIDATION TESTS
    # ==========================================

    def test_transfer_rejects_non_beneficiary(self):

        with self.assertRaises(AccountError):

            transfer_funds(
                self.source_account_id,
                "300000000003",
                300_000
            )

    def test_customer_cannot_transfer_to_own_account(self):

        # Add own account as a beneficiary for this test

        with database.get_connection() as connection:

            connection.execute(
                """
                INSERT INTO beneficiaries (
                    customer_id,
                    beneficiary_name,
                    account_number
                )
                VALUES (?, ?, ?)
                """,
                (
                    self.source_customer_id,
                    "Own Account",
                    "100000000001"
                )
            )

        with self.assertRaises(AccountError):

            transfer_funds(
                self.source_account_id,
                "100000000001",
                300_000
            )

    # ==========================================
    # BALANCE VALIDATION TESTS
    # ==========================================

    def test_transfer_rejects_insufficient_balance(self):

        with self.assertRaises(AccountError):

            transfer_funds(
                self.source_account_id,
                "200000000002",
                3_000_000
            )

        self.assertEqual(
            self.get_balance(self.source_account_id),
            2_000_000
        )

        self.assertEqual(
            self.get_balance(self.destination_account_id),
            500_000
        )

    def test_transfer_rejects_invalid_amount(self):

        with self.assertRaises(ValidationError):

            transfer_funds(
                self.source_account_id,
                "200000000002",
                0
            )

    # ==========================================
    # ATOMIC ROLLBACK TESTS
    # ==========================================

    def test_transfer_rolls_back_if_audit_fails(self):

        with patch(
            "modules.transfers.record_audit_log",
            side_effect=RuntimeError(
                "Simulated audit failure"
            )
        ):

            with self.assertRaises(RuntimeError):

                transfer_funds(
                    self.source_account_id,
                    "200000000002",
                    300_000
                )

        # Both balances must remain unchanged

        self.assertEqual(
            self.get_balance(self.source_account_id),
            2_000_000
        )

        self.assertEqual(
            self.get_balance(self.destination_account_id),
            500_000
        )

        # No transaction should remain

        self.assertEqual(
            self.get_transaction_count(),
            0
        )

        # No audit entry should remain

        self.assertEqual(
            self.get_audit_count(),
            0
        )


if __name__ == "__main__":

    unittest.main()
