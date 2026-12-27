
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import core.database as database

from core.exceptions import (
    ValidationError,
    NotFoundError,
    AccountError
)

from modules.transactions import (
    deposit_cash,
    validate_cash_notes,
    generate_deposit_receipt
)


class CashDepositTests(unittest.TestCase):

    def setUp(self):

        # Create a temporary database for every test.

        self.temp_directory = tempfile.TemporaryDirectory()

        self.original_database_path = database.DATABASE_PATH
        self.original_database_dir = database.DATABASE_DIR

        database.DATABASE_DIR = Path(self.temp_directory.name)

        database.DATABASE_PATH = (
            database.DATABASE_DIR / "test_atm.db"
        )

        database.initialize_database()

        # Create a test customer and bank account.

        with database.get_connection() as connection:

            cursor = connection.execute(
                """
                INSERT INTO customers (
                    customer_number,
                    full_name,
                    email,
                    phone
                )
                VALUES (?, ?, ?, ?)
                """,
                (
                    "CB1000000001",
                    "Test Customer",
                    "test@example.com",
                    "9876543210"
                )
            )

            self.customer_id = cursor.lastrowid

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
                    self.customer_id,
                    "123456789012",
                    "SAVINGS",
                    0,
                    "ACTIVE"
                )
            )

            self.account_id = cursor.lastrowid

    def tearDown(self):

        # Restore the original database configuration.

        database.DATABASE_PATH = self.original_database_path
        database.DATABASE_DIR = self.original_database_dir

        self.temp_directory.cleanup()

    # ==========================================
    # HELPER FUNCTIONS
    # ==========================================

    def get_balance(self):

        with database.get_connection() as connection:

            account = connection.execute(
                """
                SELECT balance_paise

                FROM accounts

                WHERE id = ?
                """,
                (self.account_id,)
            ).fetchone()

            return account["balance_paise"]

    def get_inventory_count(self, denomination_paise):

        with database.get_connection() as connection:

            inventory = connection.execute(
                """
                SELECT note_count

                FROM atm_inventory

                WHERE denomination_paise = ?
                """,
                (denomination_paise,)
            ).fetchone()

            if inventory is None:
                return 0

            return inventory["note_count"]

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
    # CASH VALIDATION TESTS
    # ==========================================

    def test_valid_cash_notes(self):

        notes, total = validate_cash_notes({
            100: 1,
            200: 3,
            500: 2
        })

        self.assertEqual(notes[100], 1)
        self.assertEqual(notes[200], 3)
        self.assertEqual(notes[500], 2)

        self.assertEqual(total, 170000)

    def test_reject_invalid_denomination(self):

        with self.assertRaises(ValidationError):

            validate_cash_notes({
                50: 2
            })

    def test_reject_empty_cash_notes(self):

        with self.assertRaises(ValidationError):

            validate_cash_notes({})

    def test_reject_zero_note_deposit(self):

        with self.assertRaises(ValidationError):

            validate_cash_notes({
                100: 0,
                200: 0
            })

    def test_reject_negative_note_count(self):

        with self.assertRaises(ValidationError):

            validate_cash_notes({
                100: -1
            })

    def test_reject_invalid_note_count(self):

        with self.assertRaises(ValidationError):

            validate_cash_notes({
                100: 1.5
            })

    # ==========================================
    # CASH DEPOSIT TESTS
    # ==========================================

    def test_successful_cash_deposit(self):

        result = deposit_cash(
            self.account_id,
            {
                100: 1,
                200: 3,
                500: 2
            }
        )

        self.assertEqual(
            result["amount_paise"],
            170000
        )

        self.assertEqual(
            result["balance_paise"],
            170000
        )

        self.assertEqual(
            result["status"],
            "SUCCESS"
        )

        self.assertEqual(
            self.get_balance(),
            170000
        )

    def test_cash_deposit_updates_inventory(self):

        deposit_cash(
            self.account_id,
            {
                100: 2,
                200: 3,
                500: 1
            }
        )

        self.assertEqual(
            self.get_inventory_count(10000),
            2
        )

        self.assertEqual(
            self.get_inventory_count(20000),
            3
        )

        self.assertEqual(
            self.get_inventory_count(50000),
            1
        )

    def test_cash_deposit_creates_transaction(self):

        result = deposit_cash(
            self.account_id,
            {
                500: 2
            }
        )

        self.assertEqual(
            self.get_transaction_count(),
            1
        )

        self.assertTrue(
            result["reference_number"].startswith("TXN")
        )

    def test_cash_deposit_creates_audit_log(self):

        deposit_cash(
            self.account_id,
            {
                100: 1
            }
        )

        self.assertEqual(
            self.get_audit_count(),
            1
        )

        with database.get_connection() as connection:

            audit = connection.execute(
                """
                SELECT action

                FROM audit_logs

                ORDER BY id DESC

                LIMIT 1
                """
            ).fetchone()

            self.assertEqual(
                audit["action"],
                "ATM_CASH_DEPOSIT"
            )

    def test_cash_deposit_rejects_missing_account(self):

        with self.assertRaises(NotFoundError):

            deposit_cash(
                999999,
                {
                    100: 1
                }
            )

    def test_cash_deposit_rejects_inactive_account(self):

        with database.get_connection() as connection:

            connection.execute(
                """
                UPDATE accounts

                SET status = 'FROZEN'

                WHERE id = ?
                """,
                (self.account_id,)
            )

        with self.assertRaises(AccountError):

            deposit_cash(
                self.account_id,
                {
                    100: 1
                }
            )

        self.assertEqual(self.get_balance(), 0)
        self.assertEqual(self.get_transaction_count(), 0)

    # ==========================================
    # ATOMIC ROLLBACK TEST
    # ==========================================

    def test_cash_deposit_rolls_back_if_audit_fails(self):

        with patch(
            "modules.transactions.record_audit_log",
            side_effect=RuntimeError("Audit failure")
        ):

            with self.assertRaises(RuntimeError):

                deposit_cash(
                    self.account_id,
                    {
                        100: 2,
                        500: 1
                    }
                )

        # Account balance must remain unchanged.

        self.assertEqual(
            self.get_balance(),
            0
        )

        # Inventory must also remain unchanged.

        self.assertEqual(
            self.get_inventory_count(10000),
            0
        )

        self.assertEqual(
            self.get_inventory_count(50000),
            0
        )

        # No transaction should remain.

        self.assertEqual(
            self.get_transaction_count(),
            0
        )

        # No audit record should remain.

        self.assertEqual(
            self.get_audit_count(),
            0
        )

    # ==========================================
    # RECEIPT TEST
    # ==========================================

    def test_generate_deposit_receipt(self):

        result = deposit_cash(
            self.account_id,
            {
                100: 1,
                200: 3,
                500: 2
            }
        )

        receipt = generate_deposit_receipt(result)

        self.assertIn("COREBANK ATM", receipt)
        self.assertIn("CASH DEPOSIT RECEIPT", receipt)
        self.assertIn("Rs. 100 x 1", receipt)
        self.assertIn("Rs. 200 x 3", receipt)
        self.assertIn("Rs. 500 x 2", receipt)
        self.assertIn("Rs. 1700.00", receipt)
        self.assertIn("SUCCESS", receipt)

    def test_receipt_rejects_invalid_data(self):

        with self.assertRaises(ValidationError):

            generate_deposit_receipt("Invalid receipt")


if __name__ == "__main__":

    unittest.main()
