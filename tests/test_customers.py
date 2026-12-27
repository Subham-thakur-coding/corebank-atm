
import tempfile
import unittest

from pathlib import Path

import core.database as database

from modules.customers import (
    register_customer,
    get_customer_by_id,
    get_customer_by_number,
    list_customers,
    search_customers,
    update_customer,
    set_customer_status
)

from core.exceptions import ValidationError


class CustomerManagementTests(unittest.TestCase):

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

    def tearDown(self):

        database.DATABASE_PATH = self.original_database_path

        database.DATABASE_DIR = self.original_database_dir

        self.temp_directory.cleanup()

    # ======================================
    # HELPER
    # ======================================

    def create_customer(self):

        return register_customer(
            full_name="Subham Thakur",
            email="subham@example.com",
            phone="9876543210",
            address="Kolkata, India"
        )

    # ======================================
    # REGISTRATION TESTS
    # ======================================

    def test_customer_registration(self):

        customer = self.create_customer()

        self.assertEqual(
            customer["full_name"],
            "Subham Thakur"
        )

        self.assertTrue(
            customer["customer_number"].startswith("CB")
        )

        self.assertEqual(
            customer["status"],
            "ACTIVE"
        )

    def test_unique_customer_numbers(self):

        first = register_customer("Customer One")

        second = register_customer("Customer Two")

        self.assertNotEqual(
            first["customer_number"],
            second["customer_number"]
        )

    def test_duplicate_email(self):

        self.create_customer()

        with self.assertRaises(ValidationError):

            register_customer(
                "Another Customer",
                email="subham@example.com"
            )

    def test_duplicate_phone(self):

        self.create_customer()

        with self.assertRaises(ValidationError):

            register_customer(
                "Another Customer",
                phone="9876543210"
            )

    def test_invalid_customer_name(self):

        with self.assertRaises(ValidationError):

            register_customer("A")

    # ======================================
    # CUSTOMER RETRIEVAL TESTS
    # ======================================

    def test_get_customer_by_id(self):

        customer = self.create_customer()

        result = get_customer_by_id(
            customer["id"]
        )

        self.assertEqual(
            result["full_name"],
            "Subham Thakur"
        )

    def test_get_customer_by_number(self):

        customer = self.create_customer()

        result = get_customer_by_number(
            customer["customer_number"]
        )

        self.assertEqual(
            result["id"],
            customer["id"]
        )

    def test_customer_not_found(self):

        self.assertIsNone(
            get_customer_by_id(99999)
        )

    # ======================================
    # CUSTOMER LIST TESTS
    # ======================================

    def test_list_customers(self):

        self.create_customer()

        register_customer("Customer Two")

        customers = list_customers()

        self.assertEqual(
            len(customers),
            2
        )

    # ======================================
    # CUSTOMER SEARCH TESTS
    # ======================================

    def test_search_customers(self):

        self.create_customer()

        results = search_customers("Subham")

        self.assertEqual(
            len(results),
            1
        )

        self.assertEqual(
            results[0]["full_name"],
            "Subham Thakur"
        )

    # ======================================
    # CUSTOMER UPDATE TESTS
    # ======================================

    def test_update_customer(self):

        customer = self.create_customer()

        updated = update_customer(
            customer["id"],
            full_name="Subham Kumar"
        )

        self.assertEqual(
            updated["full_name"],
            "Subham Kumar"
        )

    def test_update_invalid_field(self):

        customer = self.create_customer()

        with self.assertRaises(ValidationError):

            update_customer(
                customer["id"],
                customer_number="CB1234567890"
            )

    def test_update_missing_customer(self):

        result = update_customer(
            99999,
            full_name="Test Customer"
        )

        self.assertIsNone(result)

    # ======================================
    # CUSTOMER STATUS TESTS
    # ======================================

    def test_change_customer_status(self):

        customer = self.create_customer()

        updated = set_customer_status(
            customer["id"],
            "BLOCKED"
        )

        self.assertEqual(
            updated["status"],
            "BLOCKED"
        )

    def test_invalid_customer_status(self):

        customer = self.create_customer()

        with self.assertRaises(ValidationError):

            set_customer_status(
                customer["id"],
                "SUSPENDED"
            )


if __name__ == "__main__":

    unittest.main()
