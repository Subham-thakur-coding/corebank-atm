
import tempfile
import unittest

from pathlib import Path
from unittest.mock import patch

import core.database as database

from core.exceptions import (
    ValidationError,
    AuthenticationError,
    AccountError,
    NotFoundError
)

from modules.admins import (
    bootstrap_super_admin,
    create_admin,
    get_admin_by_id,
    get_admin_by_username,
    authenticate_admin,
    change_admin_password,
    update_admin_status,
    update_admin_role,
    list_admins,
    delete_admin,
    check_admin_permission
)


class AdminManagementTests(unittest.TestCase):

    ADMIN_PASSWORD = "StrongPassword123!"
    NEW_PASSWORD = "NewStrongPassword456!"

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

        # Create the first SUPER_ADMIN

        self.super_admin = bootstrap_super_admin(
            username="superadmin",
            password=self.ADMIN_PASSWORD,
            full_name="Main Administrator"
        )

        self.super_admin_id = self.super_admin["id"]

    def tearDown(self):

        database.DATABASE_PATH = self.original_database_path
        database.DATABASE_DIR = self.original_database_dir

        self.temp_directory.cleanup()

    # ==========================================
    # HELPER METHODS
    # ==========================================

    def create_regular_admin(self, username="testadmin"):

        return create_admin(
            actor_admin_id=self.super_admin_id,
            username=username,
            password=self.ADMIN_PASSWORD,
            full_name="Test Administrator",
            role="ADMIN"
        )

    def get_admin_count(self):

        with database.get_connection() as connection:

            result = connection.execute(
                """
                SELECT COUNT(*) AS total

                FROM admin_users
                """
            ).fetchone()

            return result["total"]

    # ==========================================
    # BOOTSTRAP TESTS
    # ==========================================

    def test_bootstrap_creates_super_admin(self):

        self.assertEqual(
            self.super_admin["username"],
            "superadmin"
        )

        self.assertEqual(
            self.super_admin["role"],
            "SUPER_ADMIN"
        )

        self.assertEqual(
            self.super_admin["status"],
            "ACTIVE"
        )

    def test_bootstrap_creates_audit_log(self):

        with database.get_connection() as connection:

            audit = connection.execute(
                """
                SELECT *

                FROM audit_logs

                WHERE action = 'SUPER_ADMIN_BOOTSTRAPPED'
                """
            ).fetchone()

        self.assertIsNotNone(audit)

        self.assertEqual(
            audit["actor_id"],
            self.super_admin_id
        )

    def test_bootstrap_cannot_run_twice(self):

        with self.assertRaises(AccountError):

            bootstrap_super_admin(
                "anotheradmin",
                self.ADMIN_PASSWORD,
                "Another Administrator"
            )

        self.assertEqual(
            self.get_admin_count(),
            1
        )

    
    def test_bootstrap_rolls_back_if_audit_fails(self):

        # Remove the initial admin so bootstrap can run again.

        with database.get_connection() as connection:

            connection.execute("DELETE FROM audit_logs")
            connection.execute("DELETE FROM admin_users")

        with patch(
            "modules.admins.record_audit_log",
            side_effect=RuntimeError("Audit failure")
        ):

            with self.assertRaises(RuntimeError):

                bootstrap_super_admin(
                    "rollbackadmin",
                    self.ADMIN_PASSWORD,
                    "Rollback Administrator"
                )

        # Admin creation must also be rolled back.

        self.assertEqual(
            self.get_admin_count(),
            0
        )


    # ==========================================
    # VALIDATION TESTS
    # ==========================================

    def test_invalid_username(self):

        with self.assertRaises(ValidationError):

            create_admin(
                self.super_admin_id,
                "ab",
                self.ADMIN_PASSWORD,
                "Test Administrator"
            )

    def test_invalid_password(self):

        with self.assertRaises(ValidationError):

            create_admin(
                self.super_admin_id,
                "testadmin",
                "short",
                "Test Administrator"
            )

    def test_invalid_full_name(self):

        with self.assertRaises(ValidationError):

            create_admin(
                self.super_admin_id,
                "testadmin",
                self.ADMIN_PASSWORD,
                "   "
            )

    def test_invalid_admin_role(self):

        with self.assertRaises(ValidationError):

            create_admin(
                self.super_admin_id,
                "testadmin",
                self.ADMIN_PASSWORD,
                "Test Administrator",
                role="MANAGER"
            )

    # ==========================================
    # ADMIN REGISTRATION TESTS
    # ==========================================

    def test_create_admin(self):

        admin = self.create_regular_admin()

        self.assertEqual(
            admin["username"],
            "testadmin"
        )

        self.assertEqual(
            admin["role"],
            "ADMIN"
        )

        self.assertEqual(
            admin["status"],
            "ACTIVE"
        )

    def test_duplicate_username_rejected(self):

        self.create_regular_admin()

        with self.assertRaises(AccountError):

            self.create_regular_admin()

    def test_non_super_admin_cannot_create_admin(self):

        admin = self.create_regular_admin()

        with self.assertRaises(AuthenticationError):

            create_admin(
                admin["id"],
                "anotheradmin",
                self.ADMIN_PASSWORD,
                "Another Administrator"
            )

    def test_create_admin_creates_audit_log(self):

        self.create_regular_admin()

        with database.get_connection() as connection:

            audit = connection.execute(
                """
                SELECT *

                FROM audit_logs

                WHERE action = 'ADMIN_CREATED'
                """
            ).fetchone()

        self.assertIsNotNone(audit)

        self.assertEqual(
            audit["actor_id"],
            self.super_admin_id
        )

    # ==========================================
    # ADMIN RETRIEVAL TESTS
    # ==========================================

    def test_get_admin_by_id(self):

        admin = get_admin_by_id(
            self.super_admin_id
        )

        self.assertEqual(
            admin["username"],
            "superadmin"
        )

    def test_get_admin_by_username(self):

        admin = get_admin_by_username(
            "SUPERADMIN"
        )

        self.assertEqual(
            admin["id"],
            self.super_admin_id
        )

    def test_get_missing_admin(self):

        with self.assertRaises(NotFoundError):

            get_admin_by_id(9999)

    def test_list_admins(self):

        self.create_regular_admin()

        admins = list_admins()

        self.assertEqual(
            len(admins),
            2
        )

    # ==========================================
    # AUTHENTICATION TESTS
    # ==========================================

    def test_successful_admin_login(self):

        admin = authenticate_admin(
            "superadmin",
            self.ADMIN_PASSWORD
        )

        self.assertEqual(
            admin["id"],
            self.super_admin_id
        )

        self.assertEqual(
            admin["role"],
            "SUPER_ADMIN"
        )

    def test_admin_login_creates_audit_log(self):

        authenticate_admin(
            "superadmin",
            self.ADMIN_PASSWORD
        )

        with database.get_connection() as connection:

            audit = connection.execute(
                """
                SELECT *

                FROM audit_logs

                WHERE action = 'ADMIN_LOGIN'
                """
            ).fetchone()

        self.assertIsNotNone(audit)

    def test_wrong_admin_password(self):

        with self.assertRaises(AuthenticationError):

            authenticate_admin(
                "superadmin",
                "WrongPassword123!"
            )

    def test_missing_admin_login(self):

        with self.assertRaises(AuthenticationError):

            authenticate_admin(
                "unknownadmin",
                self.ADMIN_PASSWORD
            )

    def test_inactive_admin_cannot_login(self):

        admin = self.create_regular_admin()

        update_admin_status(
            self.super_admin_id,
            admin["id"],
            "INACTIVE"
        )

        with self.assertRaises(AuthenticationError):

            authenticate_admin(
                "testadmin",
                self.ADMIN_PASSWORD
            )

    # ==========================================
    # PASSWORD CHANGE TESTS
    # ==========================================

    def test_change_admin_password(self):

        result = change_admin_password(
            self.super_admin_id,
            self.ADMIN_PASSWORD,
            self.NEW_PASSWORD
        )

        self.assertTrue(result)

        admin = authenticate_admin(
            "superadmin",
            self.NEW_PASSWORD
        )

        self.assertEqual(
            admin["id"],
            self.super_admin_id
        )

    def test_wrong_current_password(self):

        with self.assertRaises(AuthenticationError):

            change_admin_password(
                self.super_admin_id,
                "WrongPassword123!",
                self.NEW_PASSWORD
            )

    def test_new_password_must_be_different(self):

        with self.assertRaises(ValidationError):

            change_admin_password(
                self.super_admin_id,
                self.ADMIN_PASSWORD,
                self.ADMIN_PASSWORD
            )

    # ==========================================
    # ROLE MANAGEMENT TESTS
    # ==========================================

    def test_update_admin_role(self):

        admin = self.create_regular_admin()

        updated = update_admin_role(
            self.super_admin_id,
            admin["id"],
            "SUPER_ADMIN"
        )

        self.assertEqual(
            updated["role"],
            "SUPER_ADMIN"
        )

    def test_admin_cannot_change_own_role(self):

        with self.assertRaises(AccountError):

            update_admin_role(
                self.super_admin_id,
                self.super_admin_id,
                "ADMIN"
            )

    def test_non_super_admin_cannot_change_role(self):

        admin = self.create_regular_admin()

        another_admin = create_admin(
            self.super_admin_id,
            "secondadmin",
            self.ADMIN_PASSWORD,
            "Second Administrator"
        )

        with self.assertRaises(AuthenticationError):

            update_admin_role(
                admin["id"],
                another_admin["id"],
                "SUPER_ADMIN"
            )

    # ==========================================
    # STATUS MANAGEMENT TESTS
    # ==========================================

    def test_deactivate_admin(self):

        admin = self.create_regular_admin()

        updated = update_admin_status(
            self.super_admin_id,
            admin["id"],
            "INACTIVE"
        )

        self.assertEqual(
            updated["status"],
            "INACTIVE"
        )

    def test_reactivate_admin(self):

        admin = self.create_regular_admin()

        update_admin_status(
            self.super_admin_id,
            admin["id"],
            "INACTIVE"
        )

        updated = update_admin_status(
            self.super_admin_id,
            admin["id"],
            "ACTIVE"
        )

        self.assertEqual(
            updated["status"],
            "ACTIVE"
        )

    def test_admin_cannot_deactivate_self(self):

        with self.assertRaises(AccountError):

            update_admin_status(
                self.super_admin_id,
                self.super_admin_id,
                "INACTIVE"
            )

    def test_non_super_admin_cannot_update_status(self):

        admin = self.create_regular_admin()

        with self.assertRaises(AuthenticationError):

            update_admin_status(
                admin["id"],
                self.super_admin_id,
                "INACTIVE"
            )

    # ==========================================
    # DELETE ADMIN TESTS
    # ==========================================

    def test_delete_inactive_admin(self):

        admin = self.create_regular_admin()

        update_admin_status(
            self.super_admin_id,
            admin["id"],
            "INACTIVE"
        )

        result = delete_admin(
            self.super_admin_id,
            admin["id"]
        )

        self.assertTrue(result)

        self.assertEqual(
            self.get_admin_count(),
            1
        )

    def test_cannot_delete_active_admin(self):

        admin = self.create_regular_admin()

        with self.assertRaises(AccountError):

            delete_admin(
                self.super_admin_id,
                admin["id"]
            )

    def test_cannot_delete_super_admin(self):

        with self.assertRaises(AccountError):

            delete_admin(
                self.super_admin_id,
                self.super_admin_id
            )

    def test_admin_cannot_delete_self(self):

        admin = self.create_regular_admin()

        with self.assertRaises(AccountError):

            delete_admin(
                self.super_admin_id,
                self.super_admin_id
            )

    # ==========================================
    # PERMISSION TESTS
    # ==========================================

    def test_super_admin_has_super_admin_permission(self):

        result = check_admin_permission(
            self.super_admin_id,
            "SUPER_ADMIN"
        )

        self.assertTrue(result)

    def test_super_admin_has_admin_permission(self):

        result = check_admin_permission(
            self.super_admin_id,
            "ADMIN"
        )

        self.assertTrue(result)

    def test_regular_admin_has_admin_permission(self):

        admin = self.create_regular_admin()

        result = check_admin_permission(
            admin["id"],
            "ADMIN"
        )

        self.assertTrue(result)

    def test_regular_admin_has_no_super_admin_permission(self):

        admin = self.create_regular_admin()

        result = check_admin_permission(
            admin["id"],
            "SUPER_ADMIN"
        )

        self.assertFalse(result)

    def test_inactive_admin_has_no_permission(self):

        admin = self.create_regular_admin()

        update_admin_status(
            self.super_admin_id,
            admin["id"],
            "INACTIVE"
        )

        result = check_admin_permission(
            admin["id"],
            "ADMIN"
        )

        self.assertFalse(result)


if __name__ == "__main__":

    unittest.main()
