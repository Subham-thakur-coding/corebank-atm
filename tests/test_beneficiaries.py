
import unittest
import tempfile
import shutil
from pathlib import Path
from unittest.mock import patch

from core import database
from core.database import get_connection
from core.exceptions import ValidationError, NotFoundError

from modules.customers import register_customer
from modules.accounts import create_account

from modules.beneficiaries import (
    add_beneficiary,
    get_beneficiary_by_id,
    get_customer_beneficiaries,
    search_beneficiaries,
    delete_beneficiary,
)


class BeneficiaryManagementTests(unittest.TestCase):

    def setUp(self):

        self.temp_dir = tempfile.mkdtemp()

        self.old_database_path = database.DATABASE_PATH
        self.old_database_dir = database.DATABASE_DIR

        database.DATABASE_DIR = Path(self.temp_dir)
        database.DATABASE_PATH = Path(self.temp_dir) / "test_atm.db"

        database.initialize_database()

        # Register first customer.
        self.customer = register_customer(
            full_name="Test Customer",
            email="test@example.com",
            phone="9876543210",
            address="Kolkata, India",
        )

        self.customer_id = self.customer["id"]

        # Register second customer.
        self.second_customer = register_customer(
            full_name="Beneficiary Customer",
            email="beneficiary@example.com",
            phone="9876543211",
            address="Kolkata, India",
        )

        self.second_customer_id = self.second_customer["id"]

        # Create account for first customer.
        self.account = create_account(
            self.customer_id,
            "SAVINGS",
        )

        self.account_id = self.account["id"]

        # Create account for second customer.
        self.second_account = create_account(
            self.second_customer_id,
            "SAVINGS",
        )

        self.second_account_id = self.second_account["id"]

        self.second_account_number = self.second_account[
            "account_number"
        ]

    def tearDown(self):

        database.DATABASE_PATH = self.old_database_path
        database.DATABASE_DIR = self.old_database_dir

        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def get_audit_count(self):

        with get_connection() as connection:

            result = connection.execute(
                """
                SELECT COUNT(*) AS total
                FROM audit_logs
                WHERE actor_id = ?
                AND actor_type = 'CUSTOMER'
                """,
                (self.customer_id,),
            ).fetchone()

        return result["total"]

    # ==========================================
    # ADD BENEFICIARY TESTS
    # ==========================================

    def test_add_beneficiary(self):

        beneficiary = add_beneficiary(
            self.customer_id,
            "My Friend",
            self.second_account_number,
        )

        self.assertIsNotNone(beneficiary["id"])
        self.assertEqual(
            beneficiary["beneficiary_name"],
            "My Friend",
        )

        self.assertEqual(
            beneficiary["account_number"],
            self.second_account_number,
        )

    def test_add_beneficiary_creates_audit_log(self):

        add_beneficiary(
            self.customer_id,
            "My Friend",
            self.second_account_number,
        )

        self.assertEqual(self.get_audit_count(), 1)

    def test_duplicate_beneficiary(self):

        add_beneficiary(
            self.customer_id,
            "My Friend",
            self.second_account_number,
        )

        with self.assertRaises(ValidationError):

            add_beneficiary(
                self.customer_id,
                "My Friend",
                self.second_account_number,
            )

    def test_invalid_account_number(self):

        with self.assertRaises(ValidationError):

            add_beneficiary(
                self.customer_id,
                "My Friend",
                "12345",
            )

    def test_beneficiary_account_not_found(self):

        with self.assertRaises(NotFoundError):

            add_beneficiary(
                self.customer_id,
                "Unknown Account",
                "999999999999",
            )

    def test_customer_cannot_add_own_account(self):

        with self.assertRaises(ValidationError):

            add_beneficiary(
                self.customer_id,
                "My Own Account",
                self.account["account_number"],
            )

    def test_invalid_beneficiary_name(self):

        with self.assertRaises(ValidationError):

            add_beneficiary(
                self.customer_id,
                "",
                self.second_account_number,
            )

    def test_customer_not_found(self):

        with self.assertRaises(NotFoundError):

            add_beneficiary(
                999999,
                "My Friend",
                self.second_account_number,
            )

    # ==========================================
    # GET BENEFICIARY TESTS
    # ==========================================

    def test_get_beneficiary_by_id(self):

        beneficiary = add_beneficiary(
            self.customer_id,
            "My Friend",
            self.second_account_number,
        )

        result = get_beneficiary_by_id(
            self.customer_id,
            beneficiary["id"],
        )

        self.assertEqual(
            result["beneficiary_name"],
            "My Friend",
        )

    def test_customer_cannot_view_another_customer_beneficiary(self):

        beneficiary = add_beneficiary(
            self.customer_id,
            "My Friend",
            self.second_account_number,
        )

        with self.assertRaises(NotFoundError):

            get_beneficiary_by_id(
                self.second_customer_id,
                beneficiary["id"],
            )

    def test_get_customer_beneficiaries(self):

        add_beneficiary(
            self.customer_id,
            "My Friend",
            self.second_account_number,
        )

        beneficiaries = get_customer_beneficiaries(
            self.customer_id
        )

        self.assertEqual(len(beneficiaries), 1)

    # ==========================================
    # SEARCH BENEFICIARY TESTS
    # ==========================================

    def test_search_beneficiary_by_name(self):

        add_beneficiary(
            self.customer_id,
            "My Friend",
            self.second_account_number,
        )

        results = search_beneficiaries(
            self.customer_id,
            "Friend",
        )

        self.assertEqual(len(results), 1)

    def test_search_beneficiary_by_account_number(self):

        add_beneficiary(
            self.customer_id,
            "My Friend",
            self.second_account_number,
        )

        results = search_beneficiaries(
            self.customer_id,
            self.second_account_number[-4:],
        )

        self.assertEqual(len(results), 1)

    # ==========================================
    # DELETE BENEFICIARY TESTS
    # ==========================================

    def test_delete_beneficiary(self):

        beneficiary = add_beneficiary(
            self.customer_id,
            "My Friend",
            self.second_account_number,
        )

        result = delete_beneficiary(
            self.customer_id,
            beneficiary["id"],
        )

        self.assertTrue(result)

        beneficiaries = get_customer_beneficiaries(
            self.customer_id
        )

        self.assertEqual(len(beneficiaries), 0)

    def test_delete_beneficiary_creates_audit_log(self):

        beneficiary = add_beneficiary(
            self.customer_id,
            "My Friend",
            self.second_account_number,
        )

        delete_beneficiary(
            self.customer_id,
            beneficiary["id"],
        )

        self.assertEqual(self.get_audit_count(), 2)

    def test_delete_missing_beneficiary(self):

        with self.assertRaises(NotFoundError):

            delete_beneficiary(
                self.customer_id,
                999999,
            )

    # ==========================================
    # ROLLBACK TEST
    # ==========================================

    def test_add_beneficiary_rolls_back_if_audit_fails(self):

        with patch(
            "modules.beneficiaries.record_audit_log",
            side_effect=RuntimeError("Simulated audit failure"),
        ):

            with self.assertRaises(RuntimeError):

                add_beneficiary(
                    self.customer_id,
                    "My Friend",
                    self.second_account_number,
                )

        beneficiaries = get_customer_beneficiaries(
            self.customer_id
        )

        self.assertEqual(len(beneficiaries), 0)


if __name__ == "__main__":
    unittest.main()
