
import tempfile
import unittest

from pathlib import Path

import core.database as database

from modules.customers import register_customer

from modules.accounts import (
    create_account,
    get_account_by_id,
    get_account_by_number,
    get_customer_accounts,
    list_accounts,
    get_account_balance,
    set_account_status
)

from core.exceptions import ValidationError


class AccountManagementTests(unittest.TestCase):

    def setUp(self):

        self.temp_directory = tempfile.TemporaryDirectory()

        self.original_database_path = database.DATABASE_PATH

        self.original_database_dir = database.DATABASE_DIR

        database.DATABASE_DIR = Path(
            self.temp_directory.name
        )

        database.DATABASE_PATH = (
            database.DATABASE_DIR / "test_atm.db"
        )

        database.initialize_database()

        # Create a test customer.

        customer = register_customer(
            full_name="Test Customer",
            email="test@example.com",
            phone="9876543210"
        )

        self.customer_id = customer["id"]

    def tearDown(self):

        database.DATABASE_PATH = self.original_database_path

        database.DATABASE_DIR = self.original_database_dir

        self.temp_directory.cleanup()

    # ======================================
    # HELPER
    # ======================================

    def create_test_account(self):

        return create_account(
            self.customer_id,
            "SAVINGS"
        )

    # ======================================
    # ACCOUNT CREATION
    # ======================================

    def test_create_savings_account(self):

        account = self.create_test_account()

        self.assertEqual(
            account["account_type"],
            "SAVINGS"
        )

        self.assertEqual(
            account["status"],
            "ACTIVE"
        )

        self.assertEqual(
            account["balance_paise"],
            0
        )

    def test_create_current_account(self):

        account = create_account(
            self.customer_id,
            "CURRENT"
        )

        self.assertEqual(
            account["account_type"],
            "CURRENT"
        )

    def test_unique_account_numbers(self):

        first = self.create_test_account()

        second = self.create_test_account()

        self.assertNotEqual(
            first["account_number"],
            second["account_number"]
        )

    def test_invalid_account_type(self):

        with self.assertRaises(ValidationError):

            create_account(
                self.customer_id,
                "FIXED"
            )

    def test_customer_not_found(self):

        with self.assertRaises(ValidationError):

            create_account(99999)

    def test_inactive_customer_cannot_open_account(self):

        from modules.customers import set_customer_status

        set_customer_status(
            self.customer_id,
            "INACTIVE"
        )

        with self.assertRaises(ValidationError):

            create_account(self.customer_id)

    # ======================================
    # ACCOUNT RETRIEVAL
    # ======================================

    def test_get_account_by_id(self):

        account = self.create_test_account()

        result = get_account_by_id(
            account["id"]
        )

        self.assertEqual(
            result["account_number"],
            account["account_number"]
        )

        self.assertEqual(
            result["full_name"],
            "Test Customer"
        )

    def test_get_account_by_number(self):

        account = self.create_test_account()

        result = get_account_by_number(
            account["account_number"]
        )

        self.assertEqual(
            result["id"],
            account["id"]
        )

    def test_invalid_account_number(self):

        with self.assertRaises(ValidationError):

            get_account_by_number("12345")

    def test_account_not_found(self):

        self.assertIsNone(
            get_account_by_id(99999)
        )

    # ======================================
    # CUSTOMER ACCOUNTS
    # ======================================

    def test_get_customer_accounts(self):

        self.create_test_account()

        create_account(
            self.customer_id,
            "CURRENT"
        )

        accounts = get_customer_accounts(
            self.customer_id
        )

        self.assertEqual(
            len(accounts),
            2
        )

    def test_customer_not_found_in_account_list(self):

        with self.assertRaises(ValidationError):

            get_customer_accounts(99999)

    # ======================================
    # ACCOUNT LIST
    # ======================================

    def test_list_accounts(self):

        self.create_test_account()

        create_account(
            self.customer_id,
            "CURRENT"
        )

        accounts = list_accounts()

        self.assertEqual(
            len(accounts),
            2
        )

    # ======================================
    # BALANCE ENQUIRY
    # ======================================

    def test_account_balance(self):

        account = self.create_test_account()

        balance = get_account_balance(
            account["account_number"]
        )

        self.assertEqual(
            balance,
            0
        )

    def test_balance_account_not_found(self):

        balance = get_account_balance(
            "123456789012"
        )

        self.assertIsNone(balance)

    # ======================================
    # ACCOUNT STATUS
    # ======================================

    def test_freeze_account(self):

        account = self.create_test_account()

        updated = set_account_status(
            account["id"],
            "FROZEN"
        )

        self.assertEqual(
            updated["status"],
            "FROZEN"
        )

    def test_activate_account(self):

        account = self.create_test_account()

        set_account_status(
            account["id"],
            "FROZEN"
        )

        updated = set_account_status(
            account["id"],
            "ACTIVE"
        )

        self.assertEqual(
            updated["status"],
            "ACTIVE"
        )

    def test_close_account(self):

        account = self.create_test_account()

        updated = set_account_status(
            account["id"],
            "CLOSED"
        )

        self.assertEqual(
            updated["status"],
            "CLOSED"
        )

    def test_closed_account_cannot_reopen(self):

        account = self.create_test_account()

        set_account_status(
            account["id"],
            "CLOSED"
        )

        with self.assertRaises(ValidationError):

            set_account_status(
                account["id"],
                "ACTIVE"
            )

    def test_invalid_account_status(self):

        account = self.create_test_account()

        with self.assertRaises(ValidationError):

            set_account_status(
                account["id"],
                "BLOCKED"
            )


if __name__ == "__main__":

    unittest.main()
