
import unittest
import tempfile
import shutil
from pathlib import Path
from unittest.mock import patch

from core import database
from core.database import get_connection
from core.exceptions import ATMError, ValidationError, AccountError

from modules.customers import register_customer
from modules.accounts import create_account

from modules.transactions import (
    deposit,
    withdraw,
    get_transaction_by_reference,
    get_account_transactions,
    get_daily_withdrawal_usage,
)


class TransactionManagementTests(unittest.TestCase):

    def setUp(self):
        # Create a temporary database for every test.
        self.temp_dir = tempfile.mkdtemp()

        self.old_database_path = database.DATABASE_PATH
        self.old_database_dir = database.DATABASE_DIR

        database.DATABASE_DIR = Path(self.temp_dir)
        database.DATABASE_PATH = Path(self.temp_dir) / "test_atm.db"

        database.initialize_database()

        # Create a test customer.
        self.customer = register_customer(
            full_name="Test Customer",
            email="test@example.com",
            phone="9876543210",
            address="Kolkata, India",
        )

        self.customer_id = self.customer["id"]

        # Create a savings account.
        self.account = create_account(
            self.customer_id,
            "SAVINGS",
        )

        self.account_id = self.account["id"]

    def tearDown(self):
        # Restore the original database configuration.
        database.DATABASE_PATH = self.old_database_path
        database.DATABASE_DIR = self.old_database_dir

        shutil.rmtree(self.temp_dir, ignore_errors=True)

    # --------------------------------------------------
    # TEST HELPER METHODS
    # --------------------------------------------------

    def seed_atm_cash(self, notes=None):
        """
        Add physical cash to the temporary ATM database.

        This is test setup only. It does not use the
        administrator cash-loading functionality.
        """

        if notes is None:
            notes = {
                500: 100,
                200: 100,
                100: 100,
            }

        with get_connection() as connection:

            for denomination, note_count in notes.items():

                connection.execute(
                    """
                    INSERT OR IGNORE INTO atm_inventory (
                        denomination_paise,
                        note_count
                    )
                    VALUES (?, 0)
                    """,
                    (denomination * 100,),
                )

                connection.execute(
                    """
                    UPDATE atm_inventory

                    SET note_count = note_count + ?,
                        updated_at = CURRENT_TIMESTAMP

                    WHERE denomination_paise = ?
                    """,
                    (
                        note_count,
                        denomination * 100,
                    ),
                )

    def get_inventory_count(self, denomination):
        with get_connection() as connection:

            result = connection.execute(
                """
                SELECT note_count

                FROM atm_inventory

                WHERE denomination_paise = ?
                """,
                (denomination * 100,),
            ).fetchone()

        return result["note_count"] if result else 0

    def get_total_inventory_cash(self):
        with get_connection() as connection:

            result = connection.execute(
                """
                SELECT COALESCE(
                    SUM(denomination_paise * note_count),
                    0
                ) AS total

                FROM atm_inventory
                """
            ).fetchone()

        return result["total"]

    def get_balance(self):
        with get_connection() as connection:

            account = connection.execute(
                """
                SELECT balance_paise

                FROM accounts

                WHERE id = ?
                """,
                (self.account_id,),
            ).fetchone()

        return account["balance_paise"]

    def get_transaction_count(self):
        with get_connection() as connection:

            result = connection.execute(
                """
                SELECT COUNT(*) AS total

                FROM transactions

                WHERE source_account_id = ?
                   OR destination_account_id = ?
                """,
                (self.account_id, self.account_id),
            ).fetchone()

        return result["total"]

    def get_audit_count(self):
        with get_connection() as connection:

            result = connection.execute(
                """
                SELECT COUNT(*) AS total

                FROM audit_logs

                WHERE actor_id = ?
                """,
                (self.customer_id,),
            ).fetchone()

        return result["total"]

    def get_daily_limit_record(self):
        with get_connection() as connection:

            result = connection.execute(
                """
                SELECT withdrawn_paise, withdrawal_limit_paise

                FROM daily_limits

                WHERE account_id = ?
                """,
                (self.account_id,),
            ).fetchone()

        return result

    # --------------------------------------------------
    # DEPOSIT TESTS
    # --------------------------------------------------

    def test_successful_deposit(self):
        deposit(self.account_id, 500000)

        self.assertEqual(self.get_balance(), 500000)

    def test_deposit_creates_transaction(self):
        deposit(self.account_id, 500000)

        self.assertEqual(self.get_transaction_count(), 1)

    def test_deposit_creates_audit_log(self):
        deposit(self.account_id, 500000)

        self.assertGreaterEqual(self.get_audit_count(), 1)

    def test_deposit_rejects_amount_below_minimum(self):
        with self.assertRaises(ValidationError):
            deposit(self.account_id, 99)

        self.assertEqual(self.get_balance(), 0)

    # --------------------------------------------------
    # WITHDRAWAL TESTS
    # --------------------------------------------------

    def test_successful_withdrawal(self):
        self.seed_atm_cash()

        deposit(self.account_id, 1000000)

        withdraw(self.account_id, 300000)

        self.assertEqual(self.get_balance(), 700000)

    def test_withdrawal_reduces_balance(self):
        self.seed_atm_cash()

        deposit(self.account_id, 500000)

        withdraw(self.account_id, 100000)

        self.assertEqual(self.get_balance(), 400000)

    def test_withdrawal_creates_transaction(self):
        self.seed_atm_cash()

        deposit(self.account_id, 500000)

        withdraw(self.account_id, 100000)

        self.assertEqual(self.get_transaction_count(), 2)

    def test_withdrawal_rejects_amount_above_limit(self):
        with self.assertRaises(AccountError):
            withdraw(self.account_id, 1000001)

        self.assertEqual(self.get_balance(), 0)

    def test_withdrawal_rejects_insufficient_balance(self):
        self.seed_atm_cash()

        with self.assertRaises(ATMError):
            withdraw(self.account_id, 100000)

        self.assertEqual(self.get_balance(), 0)

    def test_withdrawal_reduces_physical_cash_inventory(self):
        self.seed_atm_cash({
            500: 10,
            200: 10,
            100: 10,
        })

        deposit(self.account_id, 500000)

        initial_cash = self.get_total_inventory_cash()

        result = withdraw(self.account_id, 100000)

        updated_cash = self.get_total_inventory_cash()

        self.assertEqual(
            initial_cash - updated_cash,
            100000,
        )

        self.assertEqual(
            sum(
                denomination * count
                for denomination, count
                in result["dispensed_notes"].items()
            ),
            1000,
        )

    def test_withdrawal_returns_dispensed_notes(self):
        self.seed_atm_cash({
            500: 10,
            200: 10,
            100: 10,
        })

        deposit(self.account_id, 500000)

        result = withdraw(self.account_id, 100000)

        self.assertIn("dispensed_notes", result)

        self.assertEqual(
            result["dispensed_notes"],
            {
                500: 2,
                200: 0,
                100: 0,
            },
        )

    def test_withdrawal_rejects_insufficient_atm_cash(self):
        # Only ₹500 is available.
        self.seed_atm_cash({
            500: 1,
            200: 0,
            100: 0,
        })

        deposit(self.account_id, 500000)

        initial_balance = self.get_balance()
        initial_inventory = self.get_total_inventory_cash()

        with self.assertRaises(AccountError):
            withdraw(self.account_id, 100000)

        self.assertEqual(
            self.get_balance(),
            initial_balance,
        )

        self.assertEqual(
            self.get_total_inventory_cash(),
            initial_inventory,
        )

        self.assertEqual(self.get_transaction_count(), 1)

    def test_withdrawal_rejects_amount_not_supported_by_atm(self):
        self.seed_atm_cash()

        deposit(self.account_id, 500000)

        with self.assertRaises(AccountError):
            withdraw(self.account_id, 10500)

        self.assertEqual(self.get_balance(), 500000)

    # --------------------------------------------------
    # DAILY WITHDRAWAL LIMIT TESTS
    # --------------------------------------------------

    def test_daily_withdrawal_limit(self):
        self.seed_atm_cash({
            500: 100,
            200: 100,
            100: 100,
        })

        # Deposit ₹30,000.
        deposit(self.account_id, 3000000)

        # Withdraw ₹10,000.
        withdraw(self.account_id, 1000000)

        # Withdraw another ₹10,000.
        withdraw(self.account_id, 1000000)

        # Withdraw the remaining ₹5,000 daily allowance.
        withdraw(self.account_id, 500000)

        # Another ₹1 withdrawal should fail.
        with self.assertRaises(ATMError):
            withdraw(self.account_id, 100)

        # Daily limit must not be exceeded.
        result = self.get_daily_limit_record()

        self.assertEqual(result["withdrawn_paise"], 2500000)

        self.assertEqual(
            result["withdrawal_limit_paise"],
            2500000,
        )

    def test_daily_withdrawal_usage(self):
        self.seed_atm_cash()

        deposit(self.account_id, 500000)

        withdraw(self.account_id, 100000)

        usage = get_daily_withdrawal_usage(self.account_id)

        self.assertIsNotNone(usage)

        result = self.get_daily_limit_record()

        self.assertEqual(
            result["withdrawn_paise"],
            100000,
        )

    # --------------------------------------------------
    # TRANSACTION HISTORY TESTS
    # --------------------------------------------------

    def test_get_account_transactions(self):
        deposit(self.account_id, 500000)

        transactions = get_account_transactions(self.account_id)

        self.assertEqual(len(transactions), 1)

    def test_get_transaction_by_reference(self):
        deposit(self.account_id, 500000)

        transactions = get_account_transactions(self.account_id)

        reference = transactions[0]["reference_number"]

        transaction = get_transaction_by_reference(reference)

        self.assertIsNotNone(transaction)

        self.assertEqual(
            transaction["reference_number"],
            reference,
        )

    # --------------------------------------------------
    # DATABASE ROLLBACK TESTS
    # --------------------------------------------------

    def test_deposit_rolls_back_if_audit_fails(self):
        # Force the audit function to fail.
        with patch(
            "modules.transactions.record_audit_log",
            side_effect=RuntimeError("Simulated audit failure"),
        ):
            with self.assertRaises(RuntimeError):
                deposit(self.account_id, 500000)

        # Balance must remain unchanged.
        self.assertEqual(self.get_balance(), 0)

        # No transaction should be saved.
        self.assertEqual(self.get_transaction_count(), 0)

    def test_withdrawal_rolls_back_if_audit_fails(self):
        self.seed_atm_cash()

        deposit(self.account_id, 500000)

        initial_balance = self.get_balance()
        initial_inventory = self.get_total_inventory_cash()
        initial_transaction_count = self.get_transaction_count()
        initial_audit_count = self.get_audit_count()

        with patch(
            "modules.transactions.record_audit_log",
            side_effect=RuntimeError("Simulated audit failure"),
        ):
            with self.assertRaises(RuntimeError):
                withdraw(self.account_id, 100000)

        # Account balance must be restored.
        self.assertEqual(
            self.get_balance(),
            initial_balance,
        )

        # Physical ATM cash must be restored.
        self.assertEqual(
            self.get_total_inventory_cash(),
            initial_inventory,
        )

        # No withdrawal transaction should be saved.
        self.assertEqual(
            self.get_transaction_count(),
            initial_transaction_count,
        )

        # No withdrawal audit record should be saved.
        self.assertEqual(
            self.get_audit_count(),
            initial_audit_count,
        )

        # Daily withdrawal usage must also roll back.
        daily_limit = self.get_daily_limit_record()

        self.assertIsNone(daily_limit)


if __name__ == "__main__":
    unittest.main()
