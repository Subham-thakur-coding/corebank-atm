
import tempfile
import unittest

from pathlib import Path

import core.database as database

from modules.customers import register_customer

from modules.accounts import create_account

from modules.cards import (
    issue_card,
    get_card_by_id,
    get_card_by_number,
    get_account_cards,
    verify_card_pin,
    change_card_pin,
    set_card_status
)

from core.exceptions import ValidationError


class CardManagementTests(unittest.TestCase):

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

        customer = register_customer(
            full_name="Test Customer",
            email="test@example.com",
            phone="9876543210"
        )

        account = create_account(
            customer["id"],
            "SAVINGS"
        )

        self.account_id = account["id"]

    def tearDown(self):

        database.DATABASE_PATH = self.original_database_path

        database.DATABASE_DIR = self.original_database_dir

        self.temp_directory.cleanup()

    # ======================================
    # HELPER
    # ======================================

    def create_test_card(self):

        return issue_card(self.account_id)

    # ======================================
    # CARD ISSUANCE
    # ======================================

    def test_issue_card(self):

        card = self.create_test_card()

        self.assertEqual(
            len(card["card_number"]),
            16
        )

        self.assertTrue(
            card["card_number"].isdigit()
        )

        self.assertEqual(
            len(card["initial_pin"]),
            4
        )

        self.assertEqual(
            card["status"],
            "ACTIVE"
        )

    def test_unique_card_numbers(self):

        first = self.create_test_card()

        # Block first card to allow another issuance.

        set_card_status(
            first["card_id"],
            "BLOCKED"
        )

        second = self.create_test_card()

        self.assertNotEqual(
            first["card_number"],
            second["card_number"]
        )

    def test_card_not_issued_for_missing_account(self):

        with self.assertRaises(ValidationError):

            issue_card(99999)

    def test_card_not_issued_for_frozen_account(self):

        from modules.accounts import set_account_status

        set_account_status(
            self.account_id,
            "FROZEN"
        )

        with self.assertRaises(ValidationError):

            issue_card(self.account_id)

    def test_duplicate_active_card(self):

        self.create_test_card()

        with self.assertRaises(ValidationError):

            issue_card(self.account_id)

    # ======================================
    # CARD RETRIEVAL
    # ======================================

    def test_get_card_by_id(self):

        card = self.create_test_card()

        result = get_card_by_id(
            card["card_id"]
        )

        self.assertEqual(
            result["card_number"],
            card["card_number"]
        )

    def test_get_card_by_number(self):

        card = self.create_test_card()

        result = get_card_by_number(
            card["card_number"]
        )

        self.assertEqual(
            result["card_id"],
            card["card_id"]
        )

    def test_invalid_card_number(self):

        with self.assertRaises(ValidationError):

            get_card_by_number("12345")

    def test_get_account_cards(self):

        self.create_test_card()

        cards = get_account_cards(
            self.account_id
        )

        self.assertEqual(
            len(cards),
            1
        )

    # ======================================
    # PIN VERIFICATION
    # ======================================

    def test_valid_pin(self):

        card = self.create_test_card()

        self.assertTrue(
            verify_card_pin(
                card["card_number"],
                card["initial_pin"]
            )
        )

    def test_invalid_pin(self):

        card = self.create_test_card()

        self.assertFalse(
            verify_card_pin(
                card["card_number"],
                "9999"
            )
        )

    # ======================================
    # PIN CHANGE
    # ======================================

    def test_change_pin(self):

        card = self.create_test_card()

        result = change_card_pin(
            card["card_number"],
            card["initial_pin"],
            "5678"
        )

        self.assertTrue(result)

        self.assertTrue(
            verify_card_pin(
                card["card_number"],
                "5678"
            )
        )

        self.assertFalse(
            verify_card_pin(
                card["card_number"],
                card["initial_pin"]
            )
        )

    def test_wrong_old_pin(self):

        card = self.create_test_card()

        with self.assertRaises(ValidationError):

            change_card_pin(
                card["card_number"],
                "9999",
                "5678"
            )

    def test_same_new_pin(self):

        card = self.create_test_card()

        with self.assertRaises(ValidationError):

            change_card_pin(
                card["card_number"],
                card["initial_pin"],
                card["initial_pin"]
            )

    # ======================================
    # CARD STATUS
    # ======================================

    def test_block_card(self):

        card = self.create_test_card()

        updated = set_card_status(
            card["card_id"],
            "BLOCKED"
        )

        self.assertEqual(
            updated["status"],
            "BLOCKED"
        )

    def test_blocked_card_cannot_verify_pin(self):

        card = self.create_test_card()

        set_card_status(
            card["card_id"],
            "BLOCKED"
        )

        self.assertFalse(
            verify_card_pin(
                card["card_number"],
                card["initial_pin"]
            )
        )

    def test_reactivate_blocked_card(self):

        card = self.create_test_card()

        set_card_status(
            card["card_id"],
            "BLOCKED"
        )

        updated = set_card_status(
            card["card_id"],
            "ACTIVE"
        )

        self.assertEqual(
            updated["status"],
            "ACTIVE"
        )

    def test_invalid_card_status(self):

        card = self.create_test_card()

        with self.assertRaises(ValidationError):

            set_card_status(
                card["card_id"],
                "SUSPENDED"
            )


if __name__ == "__main__":

    unittest.main()
