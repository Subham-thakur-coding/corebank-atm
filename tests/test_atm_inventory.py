
import unittest
import tempfile
import shutil
from pathlib import Path

from core import database
from core.database import get_connection
from core.exceptions import (
    ValidationError,
    AuthenticationError,
    AccountError,
    NotFoundError,
)

from modules.admins import bootstrap_super_admin, create_admin

from modules.atm_inventory import (
    load_cash,
    remove_cash,
    get_inventory,
    calculate_dispense_notes,
    dispense_cash,
)


class ATMInventoryTests(unittest.TestCase):

    def setUp(self):

        # Create a temporary database for every test.
        self.temp_dir = tempfile.mkdtemp()

        self.old_database_path = database.DATABASE_PATH
        self.old_database_dir = database.DATABASE_DIR

        database.DATABASE_DIR = Path(self.temp_dir)
        database.DATABASE_PATH = Path(self.temp_dir) / "test_atm.db"

        database.initialize_database()

        # Create the initial SUPER_ADMIN.
        bootstrap_super_admin(
            username="superadmin",
            password="SuperSecurePassword123!",
            full_name="Super Administrator",
        )

        with get_connection() as connection:

            admin = connection.execute(
                """
                SELECT id

                FROM admin_users

                WHERE username = ?
                """,
                ("superadmin",),
            ).fetchone()

        self.super_admin_id = admin["id"]

    def tearDown(self):

        database.DATABASE_PATH = self.old_database_path
        database.DATABASE_DIR = self.old_database_dir

        shutil.rmtree(self.temp_dir, ignore_errors=True)

    # --------------------------------------------------
    # HELPER METHODS
    # --------------------------------------------------

    def get_note_count(self, denomination):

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

    def get_audit_count(self, action=None):

        with get_connection() as connection:

            if action:

                result = connection.execute(
                    """
                    SELECT COUNT(*) AS total

                    FROM audit_logs

                    WHERE actor_id = ?
                    AND action = ?
                    """,
                    (self.super_admin_id, action),
                ).fetchone()

            else:

                result = connection.execute(
                    """
                    SELECT COUNT(*) AS total

                    FROM audit_logs

                    WHERE actor_id = ?
                    """,
                    (self.super_admin_id,),
                ).fetchone()

        return result["total"]

    def get_total_cash(self):

        inventory = get_inventory()

        return inventory["total_cash_paise"]

    def create_regular_admin(self):

        create_admin(
            actor_admin_id=self.super_admin_id,
            username="regularadmin",
            password="RegularAdminPassword123!",
            full_name="Regular Administrator",
            role="ADMIN",
        )

        with get_connection() as connection:

            admin = connection.execute(
                """
                SELECT id

                FROM admin_users

                WHERE username = ?
                """,
                ("regularadmin",),
            ).fetchone()

        return admin["id"]

    # --------------------------------------------------
    # CASH LOADING TESTS
    # --------------------------------------------------

    def test_successful_cash_loading(self):

        result = load_cash(
            self.super_admin_id,
            {
                500: 10,
                200: 5,
                100: 10,
            },
        )

        self.assertEqual(result["status"], "SUCCESS")

        self.assertEqual(
            result["amount_paise"],
            700000,
        )

        self.assertEqual(self.get_note_count(500), 10)
        self.assertEqual(self.get_note_count(200), 5)
        self.assertEqual(self.get_note_count(100), 10)

    def test_cash_loading_creates_audit_log(self):

        load_cash(
            self.super_admin_id,
            {500: 10},
        )

        self.assertEqual(
            self.get_audit_count("ATM_CASH_LOADED"),
            1,
        )

    def test_cash_loading_accepts_regular_admin(self):

        admin_id = self.create_regular_admin()

        result = load_cash(
            admin_id,
            {500: 5},
        )

        self.assertEqual(result["status"], "SUCCESS")
        self.assertEqual(self.get_note_count(500), 5)

    def test_cash_loading_rejects_invalid_admin_id(self):

        with self.assertRaises(ValidationError):

            load_cash(
                0,
                {500: 5},
            )

        with self.assertRaises(ValidationError):

            load_cash(
                True,
                {500: 5},
            )

    def test_cash_loading_rejects_missing_admin(self):

        with self.assertRaises(NotFoundError):

            load_cash(
                999999,
                {500: 5},
            )

    def test_cash_loading_rejects_inactive_admin(self):

        with get_connection() as connection:

            connection.execute(
                """
                UPDATE admin_users

                SET status = 'INACTIVE'

                WHERE id = ?
                """,
                (self.super_admin_id,),
            )

        with self.assertRaises(AuthenticationError):

            load_cash(
                self.super_admin_id,
                {500: 5},
            )

    def test_cash_loading_rejects_invalid_notes(self):

        invalid_notes = [
            None,
            [],
            {},
            {50: 5},
            {100: 0},
            {200: -1},
            {500: True},
        ]

        for notes in invalid_notes:

            with self.subTest(notes=notes):

                with self.assertRaises(ValidationError):

                    load_cash(
                        self.super_admin_id,
                        notes,
                    )

        self.assertEqual(self.get_total_cash(), 0)

    def test_cash_loading_rolls_back_if_audit_fails(self):

        from unittest.mock import patch

        with patch(
            "modules.atm_inventory.record_audit_log",
            side_effect=RuntimeError("Simulated audit failure"),
        ):

            with self.assertRaises(RuntimeError):

                load_cash(
                    self.super_admin_id,
                    {500: 10},
                )

        self.assertEqual(self.get_total_cash(), 0)

        self.assertEqual(self.get_note_count(500), 0)

    # --------------------------------------------------
    # CASH REMOVAL TESTS
    # --------------------------------------------------

    def test_successful_cash_removal(self):

        load_cash(
            self.super_admin_id,
            {
                500: 10,
                200: 10,
                100: 10,
            },
        )

        result = remove_cash(
            self.super_admin_id,
            {
                500: 2,
                200: 3,
            },
        )

        self.assertEqual(result["status"], "SUCCESS")

        self.assertEqual(
            result["amount_paise"],
            160000,
        )

        self.assertEqual(self.get_note_count(500), 8)
        self.assertEqual(self.get_note_count(200), 7)
        self.assertEqual(self.get_note_count(100), 10)

    def test_cash_removal_creates_audit_log(self):

        load_cash(
            self.super_admin_id,
            {500: 10},
        )

        remove_cash(
            self.super_admin_id,
            {500: 2},
        )

        self.assertEqual(
            self.get_audit_count("ATM_CASH_REMOVED"),
            1,
        )

    def test_cash_removal_rejects_insufficient_notes(self):

        load_cash(
            self.super_admin_id,
            {
                500: 2,
                200: 1,
            },
        )

        initial_cash = self.get_total_cash()

        # ₹500 stock is sufficient, but ₹200 stock is not.
        # Neither denomination should be changed.

        with self.assertRaises(AccountError):

            remove_cash(
                self.super_admin_id,
                {
                    500: 1,
                    200: 2,
                },
            )

        self.assertEqual(self.get_note_count(500), 2)
        self.assertEqual(self.get_note_count(200), 1)

        self.assertEqual(
            self.get_total_cash(),
            initial_cash,
        )

    def test_cash_removal_rolls_back_if_audit_fails(self):

        from unittest.mock import patch

        load_cash(
            self.super_admin_id,
            {500: 10},
        )

        initial_cash = self.get_total_cash()

        with patch(
            "modules.atm_inventory.record_audit_log",
            side_effect=RuntimeError("Simulated audit failure"),
        ):

            with self.assertRaises(RuntimeError):

                remove_cash(
                    self.super_admin_id,
                    {500: 5},
                )

        self.assertEqual(
            self.get_total_cash(),
            initial_cash,
        )

        self.assertEqual(self.get_note_count(500), 10)

    # --------------------------------------------------
    # INVENTORY REPORT TESTS
    # --------------------------------------------------

    def test_empty_inventory_report(self):

        inventory = get_inventory()

        self.assertEqual(inventory["total_notes"], 0)
        self.assertEqual(inventory["total_cash_paise"], 0)

        self.assertEqual(
            len(inventory["items"]),
            3,
        )

    def test_inventory_report_calculates_correct_totals(self):

        load_cash(
            self.super_admin_id,
            {
                500: 2,
                200: 3,
                100: 4,
            },
        )

        inventory = get_inventory()

        self.assertEqual(inventory["total_notes"], 9)

        # ₹1,000 + ₹600 + ₹400 = ₹2,000.
        self.assertEqual(
            inventory["total_cash_paise"],
            200000,
        )

        self.assertEqual(
            [item["denomination"] for item in inventory["items"]],
            [500, 200, 100],
        )

    # --------------------------------------------------
    # CASH DISPENSING COMBINATION TESTS
    # --------------------------------------------------

    def test_dispense_notes_normal_combination(self):

        result = calculate_dispense_notes(
            100000,
            {
                500: 10,
                200: 10,
                100: 10,
            },
        )

        self.assertEqual(
            result,
            {
                500: 2,
                200: 0,
                100: 0,
            },
        )

    def test_dispense_notes_handles_greedy_failure(self):

        # ₹600 requested.
        #
        # Available:
        # ₹500 = 1 note
        # ₹200 = 3 notes
        # ₹100 = 0 notes
        #
        # Greedy selection of ₹500 would fail.
        # The correct solution is 3 x ₹200.

        result = calculate_dispense_notes(
            60000,
            {
                500: 1,
                200: 3,
                100: 0,
            },
        )

        self.assertEqual(
            result,
            {
                500: 0,
                200: 3,
                100: 0,
            },
        )

    def test_dispense_notes_rejects_insufficient_inventory(self):

        with self.assertRaises(AccountError):

            calculate_dispense_notes(
                100000,
                {
                    500: 1,
                    200: 0,
                    100: 0,
                },
            )

    def test_dispense_notes_rejects_unsupported_amount(self):

        with self.assertRaises(AccountError):

            calculate_dispense_notes(
                10500,
                {
                    500: 10,
                    200: 10,
                    100: 10,
                },
            )

    # --------------------------------------------------
    # PHYSICAL CASH DISPENSING TESTS
    # --------------------------------------------------

    def test_dispense_cash_reduces_inventory(self):

        load_cash(
            self.super_admin_id,
            {
                500: 2,
                200: 3,
                100: 4,
            },
        )

        initial_cash = self.get_total_cash()

        with get_connection() as connection:

            connection.execute("BEGIN IMMEDIATE")

            result = dispense_cash(
                connection,
                80000,
            )

        self.assertEqual(
            sum(
                denomination * count
                for denomination, count in result.items()
            ),
            800,
        )

        self.assertEqual(
            initial_cash - self.get_total_cash(),
            80000,
        )

    def test_dispense_cash_rolls_back_with_parent_transaction(self):

        load_cash(
            self.super_admin_id,
            {
                500: 2,
                200: 3,
                100: 4,
            },
        )

        initial_cash = self.get_total_cash()

        with self.assertRaises(RuntimeError):

            with get_connection() as connection:

                connection.execute("BEGIN IMMEDIATE")

                dispense_cash(
                    connection,
                    80000,
                )

                # Simulate a failure in the parent operation.
                raise RuntimeError(
                    "Simulated withdrawal failure"
                )

        # Inventory must return to its original state.
        self.assertEqual(
            self.get_total_cash(),
            initial_cash,
        )


if __name__ == "__main__":
    unittest.main()
