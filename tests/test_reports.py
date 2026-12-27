
import tempfile
import unittest

from pathlib import Path
from unittest.mock import patch

import core.database as database

from core.database import initialize_database
from core.exceptions import ValidationError

from modules.reports import get_admin_activity_report, get_cash_inventory_report, get_audit_log_report, get_transaction_report, get_daily_transaction_summary

class AuditLogReportTests(unittest.TestCase):

    def setUp(self):

        self.temp_directory = tempfile.TemporaryDirectory()

        self.database_path = (
            Path(self.temp_directory.name) / "test_atm.db"
        )

        self.database_dir = Path(self.temp_directory.name)

        self.database_patch = patch.multiple(
            database,
            DATABASE_PATH=self.database_path,
            DATABASE_DIR=self.database_dir
        )

        self.database_patch.start()

        initialize_database()

        self.insert_test_logs()

    def tearDown(self):

        self.database_patch.stop()

        self.temp_directory.cleanup()

    def insert_test_logs(self):

        with database.get_connection() as connection:

            connection.executemany(
                """
                INSERT INTO audit_logs (
                    actor_type,
                    actor_id,
                    action,
                    description,
                    ip_address,
                    created_at
                )
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                [
                    (
                        "ADMIN",
                        1,
                        "CASH_LOAD",
                        "Loaded ATM cash",
                        "127.0.0.1",
                        "2026-12-25 10:00:00"
                    ),
                    (
                        "CUSTOMER",
                        5,
                        "CASH_WITHDRAWAL",
                        "Customer withdrawal",
                        "127.0.0.2",
                        "2026-12-26 11:00:00"
                    ),
                    (
                        "ADMIN",
                        2,
                        "ADMIN_CREATED",
                        "New administrator created",
                        "127.0.0.3",
                        "2026-12-26 12:00:00"
                    ),
                    (
                        "SYSTEM",
                        None,
                        "SYSTEM_CHECK",
                        "System health check",
                        None,
                        "2026-12-27 09:00:00"
                    )
                ]
            )

    def test_get_all_audit_logs(self):

        result = get_audit_log_report()

        self.assertEqual(result["total"], 4)

        self.assertEqual(result["returned"], 4)

        self.assertEqual(
            result["items"][0]["action"],
            "SYSTEM_CHECK"
        )

    def test_filter_by_actor_type(self):

        result = get_audit_log_report(
            actor_type="ADMIN"
        )

        self.assertEqual(result["total"], 2)

        for item in result["items"]:
            self.assertEqual(item["actor_type"], "ADMIN")

    def test_filter_by_actor_id(self):

        result = get_audit_log_report(
            actor_id=1
        )

        self.assertEqual(result["total"], 1)

        self.assertEqual(
            result["items"][0]["actor_id"],
            1
        )

    def test_filter_by_action(self):

        result = get_audit_log_report(
            action="CASH"
        )

        self.assertEqual(result["total"], 2)

    def test_filter_by_date_range(self):

        result = get_audit_log_report(
            start_date="2026-12-26",
            end_date="2026-12-26"
        )

        self.assertEqual(result["total"], 2)

    def test_start_date_filter(self):

        result = get_audit_log_report(
            start_date="2026-12-26"
        )

        self.assertEqual(result["total"], 3)

    def test_end_date_filter(self):

        result = get_audit_log_report(
            end_date="2026-12-25"
        )

        self.assertEqual(result["total"], 1)

    def test_end_date_includes_entire_day(self):

        with database.get_connection() as connection:

            connection.executemany(
                """
                INSERT INTO audit_logs (
                    actor_type,
                    actor_id,
                    action,
                    description,
                    created_at
                )
                VALUES (?, ?, ?, ?, ?)
                """,
                [
                    (
                        "ADMIN",
                        1,
                        "END_OF_DAY",
                        "Last second of selected date",
                        "2026-12-26 23:59:59"
                    ),
                    (
                        "ADMIN",
                        1,
                        "NEXT_DAY",
                        "First second of next date",
                        "2026-12-27 00:00:00"
                    )
                ]
            )

        result = get_audit_log_report(
            end_date="2026-12-26"
        )

        self.assertEqual(result["total"], 4)

        actions = [
            item["action"]
            for item in result["items"]
        ]

        self.assertIn("END_OF_DAY", actions)
        self.assertNotIn("NEXT_DAY", actions)

    def test_date_filter_accepts_surrounding_whitespace(self):

        result = get_audit_log_report(
            start_date=" 2026-12-26 ",
            end_date=" 2026-12-26 "
        )

        self.assertEqual(result["total"], 2)

    def test_pagination(self):

        result = get_audit_log_report(
            limit=2,
            offset=0
        )

        self.assertEqual(result["total"], 4)

        self.assertEqual(result["returned"], 2)

        second_page = get_audit_log_report(
            limit=2,
            offset=2
        )

        self.assertEqual(second_page["returned"], 2)

    def test_invalid_actor_type(self):

        with self.assertRaises(ValidationError):

            get_audit_log_report(
                actor_type="UNKNOWN"
            )

    def test_invalid_actor_id(self):

        with self.assertRaises(ValidationError):

            get_audit_log_report(
                actor_id=-1
            )

    def test_invalid_date(self):

        with self.assertRaises(ValidationError):

            get_audit_log_report(
                start_date="2026-99-99"
            )

    def test_invalid_date_range(self):

        with self.assertRaises(ValidationError):

            get_audit_log_report(
                start_date="2026-12-27",
                end_date="2026-12-25"
            )

    def test_invalid_limit(self):

        with self.assertRaises(ValidationError):

            get_audit_log_report(
                limit=1000
            )

    def test_invalid_offset(self):

        with self.assertRaises(ValidationError):

            get_audit_log_report(
                offset=-1
            )

    def test_empty_action(self):

        with self.assertRaises(ValidationError):

            get_audit_log_report(
                action="   "
            )


class TransactionReportTests(unittest.TestCase):

    def setUp(self):

        self.temp_directory = tempfile.TemporaryDirectory()

        self.database_path = (
            Path(self.temp_directory.name) / "test_atm.db"
        )

        self.database_dir = Path(self.temp_directory.name)

        self.database_patch = patch.multiple(
            database,
            DATABASE_PATH=self.database_path,
            DATABASE_DIR=self.database_dir
        )

        self.database_patch.start()

        initialize_database()

        self.insert_test_transactions()

    def tearDown(self):

        self.database_patch.stop()

        self.temp_directory.cleanup()

    def insert_test_transactions(self):

        with database.get_connection() as connection:

            # Create test customer.

            cursor = connection.execute(
                """
                INSERT INTO customers (
                    customer_number,
                    full_name
                )
                VALUES (?, ?)
                """,
                ("CUST1001", "Test Customer")
            )

            customer_id = cursor.lastrowid

            # Create two test accounts.

            connection.executemany(
                """
                INSERT INTO accounts (
                    customer_id,
                    account_number,
                    balance_paise
                )
                VALUES (?, ?, ?)
                """,
                [
                    (customer_id, "ACC1001", 100000),
                    (customer_id, "ACC1002", 100000)
                ]
            )

            # Insert test transactions.

            connection.executemany(
                """
                INSERT INTO transactions (
                    reference_number,
                    transaction_type,
                    source_account_id,
                    destination_account_id,
                    amount_paise,
                    status,
                    description,
                    created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    (
                        "TXN1001",
                        "DEPOSIT",
                        None,
                        1,
                        50000,
                        "SUCCESS",
                        "Cash deposit",
                        "2026-12-25 10:00:00"
                    ),
                    (
                        "TXN1002",
                        "WITHDRAWAL",
                        1,
                        None,
                        20000,
                        "SUCCESS",
                        "ATM withdrawal",
                        "2026-12-26 11:00:00"
                    ),
                    (
                        "TXN1003",
                        "TRANSFER",
                        1,
                        2,
                        30000,
                        "SUCCESS",
                        "Fund transfer",
                        "2026-12-26 12:00:00"
                    ),
                    (
                        "TXN1004",
                        "DEPOSIT",
                        None,
                        2,
                        10000,
                        "PENDING",
                        "Pending deposit",
                        "2026-12-27 09:00:00"
                    )
                ]
            )

    def test_get_all_transactions(self):

        result = get_transaction_report()

        self.assertEqual(result["total"], 4)

        self.assertEqual(result["returned"], 4)

    def test_filter_by_transaction_type(self):

        result = get_transaction_report(
            transaction_type="DEPOSIT"
        )

        self.assertEqual(result["total"], 2)

        for item in result["items"]:

            self.assertEqual(
                item["transaction_type"],
                "DEPOSIT"
            )

    def test_filter_by_status(self):

        result = get_transaction_report(
            status="SUCCESS"
        )

        self.assertEqual(result["total"], 3)

    def test_filter_by_account_id(self):

        result = get_transaction_report(
            account_id=1
        )

        self.assertEqual(result["total"], 3)

    def test_filter_by_date_range(self):

        result = get_transaction_report(
            start_date="2026-12-26",
            end_date="2026-12-26"
        )

        self.assertEqual(result["total"], 2)

    def test_start_date_filter(self):

        result = get_transaction_report(
            start_date="2026-12-26"
        )

        self.assertEqual(result["total"], 3)

    def test_end_date_filter(self):

        result = get_transaction_report(
            end_date="2026-12-25"
        )

        self.assertEqual(result["total"], 1)

    def test_end_date_includes_entire_day(self):

        with database.get_connection() as connection:

            connection.executemany(
                """
                INSERT INTO transactions (
                    reference_number,
                    transaction_type,
                    source_account_id,
                    destination_account_id,
                    amount_paise,
                    status,
                    description,
                    created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    (
                        "TXN_END_DAY",
                        "DEPOSIT",
                        None,
                        1,
                        10000,
                        "SUCCESS",
                        "End of day transaction",
                        "2026-12-26 23:59:59"
                    ),
                    (
                        "TXN_NEXT_DAY",
                        "DEPOSIT",
                        None,
                        1,
                        10000,
                        "SUCCESS",
                        "Next day transaction",
                        "2026-12-27 00:00:00"
                    )
                ]
            )

        result = get_transaction_report(
            end_date="2026-12-26"
        )

        self.assertEqual(result["total"], 4)

        references = [
            item["reference_number"]
            for item in result["items"]
        ]

        self.assertIn("TXN_END_DAY", references)
        self.assertNotIn("TXN_NEXT_DAY", references)

    def test_same_date_filter_returns_only_selected_day(self):

        result = get_transaction_report(
            start_date="2026-12-26",
            end_date="2026-12-26"
        )

        self.assertEqual(result["total"], 2)

        for item in result["items"]:

            self.assertTrue(
                item["created_at"].startswith("2026-12-26")
            )

    def test_pagination(self):

        result = get_transaction_report(
            limit=2,
            offset=0
        )

        self.assertEqual(result["total"], 4)

        self.assertEqual(result["returned"], 2)

        second_page = get_transaction_report(
            limit=2,
            offset=2
        )

        self.assertEqual(second_page["returned"], 2)

    def test_invalid_transaction_type(self):

        with self.assertRaises(ValidationError):

            get_transaction_report(
                transaction_type="UNKNOWN"
            )

    def test_invalid_status(self):

        with self.assertRaises(ValidationError):

            get_transaction_report(
                status="UNKNOWN"
            )

    def test_invalid_account_id(self):

        with self.assertRaises(ValidationError):

            get_transaction_report(
                account_id=-1
            )

    def test_invalid_date_range(self):

        with self.assertRaises(ValidationError):

            get_transaction_report(
                start_date="2026-12-27",
                end_date="2026-12-25"
            )

    def test_invalid_limit(self):

        with self.assertRaises(ValidationError):

            get_transaction_report(
                limit=1000
            )

    def test_invalid_offset(self):

        with self.assertRaises(ValidationError):

            get_transaction_report(
                offset=-1
            )

    def test_empty_database_report(self):

        with database.get_connection() as connection:

            connection.execute(
                "DELETE FROM transactions"
            )

        result = get_transaction_report()

        self.assertEqual(result["total"], 0)

        self.assertEqual(result["returned"], 0)


class DailyTransactionSummaryTests(unittest.TestCase):

    def setUp(self):

        self.temp_directory = tempfile.TemporaryDirectory()

        self.database_path = (
            Path(self.temp_directory.name) / "test_atm.db"
        )

        self.database_dir = Path(self.temp_directory.name)

        self.database_patch = patch.multiple(
            database,
            DATABASE_PATH=self.database_path,
            DATABASE_DIR=self.database_dir
        )

        self.database_patch.start()

        initialize_database()

        self.insert_test_transactions()

    def tearDown(self):

        self.database_patch.stop()

        self.temp_directory.cleanup()

    def insert_test_transactions(self):

        with database.get_connection() as connection:

            cursor = connection.execute(
                """
                INSERT INTO customers (
                    customer_number,
                    full_name
                )
                VALUES (?, ?)
                """,
                ("CUST2001", "Daily Report Customer")
            )

            customer_id = cursor.lastrowid

            connection.executemany(
                """
                INSERT INTO accounts (
                    customer_id,
                    account_number,
                    balance_paise
                )
                VALUES (?, ?, ?)
                """,
                [
                    (customer_id, "ACC2001", 100000),
                    (customer_id, "ACC2002", 100000)
                ]
            )

            connection.executemany(
                """
                INSERT INTO transactions (
                    reference_number,
                    transaction_type,
                    source_account_id,
                    destination_account_id,
                    amount_paise,
                    status,
                    description,
                    created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    (
                        "TXN2001",
                        "DEPOSIT",
                        None,
                        1,
                        50000,
                        "SUCCESS",
                        "Cash deposit",
                        "2026-12-27 09:00:00"
                    ),
                    (
                        "TXN2002",
                        "WITHDRAWAL",
                        1,
                        None,
                        20000,
                        "SUCCESS",
                        "ATM withdrawal",
                        "2026-12-27 10:00:00"
                    ),
                    (
                        "TXN2003",
                        "TRANSFER",
                        1,
                        2,
                        30000,
                        "SUCCESS",
                        "Fund transfer",
                        "2026-12-27 11:00:00"
                    ),
                    (
                        "TXN2004",
                        "DEPOSIT",
                        None,
                        2,
                        10000,
                        "PENDING",
                        "Pending deposit",
                        "2026-12-27 12:00:00"
                    ),
                    (
                        "TXN2005",
                        "DEPOSIT",
                        None,
                        1,
                        15000,
                        "FAILED",
                        "Failed deposit",
                        "2026-12-26 15:00:00"
                    )
                ]
            )

    def test_daily_summary_totals(self):

        result = get_daily_transaction_summary(
            "2026-12-27"
        )

        self.assertEqual(
            result["total_transactions"],
            4
        )

        self.assertEqual(
            result["total_amount_paise"],
            110000
        )

    def test_successful_transaction_totals(self):

        result = get_daily_transaction_summary(
            "2026-12-27"
        )

        self.assertEqual(
            result["successful_transactions"],
            3
        )

        self.assertEqual(
            result["successful_amount_paise"],
            100000
        )

    def test_daily_summary_breakdown(self):

        result = get_daily_transaction_summary(
            "2026-12-27"
        )

        self.assertEqual(
            len(result["breakdown"]),
            4
        )

    def test_breakdown_contains_transaction_type(self):

        result = get_daily_transaction_summary(
            "2026-12-27"
        )

        transaction_types = [
            item["transaction_type"]
            for item in result["breakdown"]
        ]

        self.assertIn("DEPOSIT", transaction_types)

        self.assertIn("WITHDRAWAL", transaction_types)

        self.assertIn("TRANSFER", transaction_types)

    def test_breakdown_contains_status(self):

        result = get_daily_transaction_summary(
            "2026-12-27"
        )

        statuses = [
            item["status"]
            for item in result["breakdown"]
        ]

        self.assertIn("SUCCESS", statuses)

        self.assertIn("PENDING", statuses)

    def test_summary_excludes_other_dates(self):

        result = get_daily_transaction_summary(
            "2026-12-27"
        )

        self.assertEqual(
            result["total_transactions"],
            4
        )

    def test_empty_daily_summary(self):

        result = get_daily_transaction_summary(
            "2026-12-20"
        )

        self.assertEqual(
            result["total_transactions"],
            0
        )

        self.assertEqual(
            result["total_amount_paise"],
            0
        )

        self.assertEqual(
            result["successful_transactions"],
            0
        )

        self.assertEqual(
            result["successful_amount_paise"],
            0
        )

        self.assertEqual(
            result["breakdown"],
            []
        )

    def test_invalid_report_date(self):

        with self.assertRaises(ValidationError):

            get_daily_transaction_summary(
                "27-12-2026"
            )

    def test_invalid_report_date_type(self):

        with self.assertRaises(ValidationError):

            get_daily_transaction_summary(
                20261227
            )

    def test_report_returns_selected_date(self):

        result = get_daily_transaction_summary(
            "2026-12-27"
        )

        self.assertEqual(
            result["report_date"],
            "2026-12-27"
        )


class CashInventoryReportTests(unittest.TestCase):

    def setUp(self):

        self.temp_directory = tempfile.TemporaryDirectory()

        self.database_path = (
            Path(self.temp_directory.name) / "test_atm.db"
        )

        self.database_dir = Path(self.temp_directory.name)

        self.database_patch = patch.multiple(
            database,
            DATABASE_PATH=self.database_path,
            DATABASE_DIR=self.database_dir
        )

        self.database_patch.start()

        initialize_database()

    def tearDown(self):

        self.database_patch.stop()

        self.temp_directory.cleanup()

    def insert_inventory(self):

        with database.get_connection() as connection:

            connection.executemany(
                """
                INSERT INTO atm_inventory (
                    denomination_paise,
                    note_count
                )
                VALUES (?, ?)
                """,
                [
                    (10000, 10),
                    (20000, 5),
                    (50000, 2)
                ]
            )


    def test_empty_inventory_report(self):

        result = get_cash_inventory_report()

        self.assertEqual(
            result["total_notes"],
            0
        )

        self.assertEqual(
            result["total_cash_paise"],
            0
        )

        # All supported denominations should be visible,
        # even when their current stock is zero.

        self.assertEqual(
            len(result["items"]),
            3
        )

        for item in result["items"]:

            self.assertEqual(
                item["note_count"],
                0
            )

            self.assertEqual(
                item["total_paise"],
                0
            )


    def test_inventory_report_total_notes(self):

        self.insert_inventory()

        result = get_cash_inventory_report()

        self.assertEqual(
            result["total_notes"],
            17
        )

    def test_inventory_report_total_cash(self):

        self.insert_inventory()

        result = get_cash_inventory_report()

        expected_total = (
            (10000 * 10)
            + (20000 * 5)
            + (50000 * 2)
        )

        self.assertEqual(
            result["total_cash_paise"],
            expected_total
        )

    def test_inventory_report_denomination_breakdown(self):

        self.insert_inventory()

        result = get_cash_inventory_report()

        self.assertEqual(
            len(result["items"]),
            3
        )

    def test_inventory_report_note_counts(self):

        self.insert_inventory()

        result = get_cash_inventory_report()

        note_counts = {
            item["denomination"]: item["note_count"]
            for item in result["items"]
        }

        self.assertEqual(
            note_counts[100],
            10
        )

        self.assertEqual(
            note_counts[200],
            5
        )

        self.assertEqual(
            note_counts[500],
            2
        )

    def test_inventory_report_has_required_fields(self):

        self.insert_inventory()

        result = get_cash_inventory_report()

        self.assertIn("items", result)

        self.assertIn("total_notes", result)

        self.assertIn("total_cash_paise", result)

    def test_inventory_report_does_not_modify_inventory(self):

        self.insert_inventory()

        before = get_cash_inventory_report()

        after = get_cash_inventory_report()

        self.assertEqual(
            before,
            after
        )


# ==============================================
# ADMINISTRATOR ACTIVITY REPORT TESTS
# ==============================================

class AdminActivityReportTests(unittest.TestCase):

    def setUp(self):

        self.temp_directory = tempfile.TemporaryDirectory()

        self.database_path = (
            Path(self.temp_directory.name) / "test_atm.db"
        )

        self.database_dir = Path(self.temp_directory.name)

        self.database_patch = patch.multiple(
            database,
            DATABASE_PATH=self.database_path,
            DATABASE_DIR=self.database_dir
        )

        self.database_patch.start()

        initialize_database()

        self.admin_id = self.insert_admin(
            "admin_one",
            "Admin One",
            "ADMIN",
            "ACTIVE"
        )

        self.second_admin_id = self.insert_admin(
            "admin_two",
            "Admin Two",
            "SUPER_ADMIN",
            "ACTIVE"
        )

    def tearDown(self):

        self.database_patch.stop()

        self.temp_directory.cleanup()

    def insert_admin(
        self,
        username,
        full_name,
        role="ADMIN",
        status="ACTIVE"
    ):

        with database.get_connection() as connection:

            cursor = connection.execute(
                """
                INSERT INTO admin_users (
                    username,
                    password_salt,
                    password_hash,
                    full_name,
                    role,
                    status
                )
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    username,
                    "test_salt",
                    "test_hash",
                    full_name,
                    role,
                    status
                )
            )

            return cursor.lastrowid

    def insert_activity(
        self,
        admin_id,
        action,
        created_at="2026-12-27 10:00:00",
        description="Test activity"
    ):

        with database.get_connection() as connection:

            cursor = connection.execute(
                """
                INSERT INTO audit_logs (
                    actor_type,
                    actor_id,
                    action,
                    description,
                    ip_address,
                    created_at
                )
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    "ADMIN",
                    admin_id,
                    action,
                    description,
                    "127.0.0.1",
                    created_at
                )
            )

            return cursor.lastrowid

    def test_empty_admin_activity_report(self):

        result = get_admin_activity_report()

        self.assertEqual(result["items"], [])
        self.assertEqual(result["total"], 0)
        self.assertEqual(result["returned"], 0)

    def test_get_admin_activity_report(self):

        self.insert_activity(
            self.admin_id,
            "ADMIN_LOGIN"
        )

        result = get_admin_activity_report()

        self.assertEqual(result["total"], 1)
        self.assertEqual(result["returned"], 1)

    def test_report_contains_admin_details(self):

        self.insert_activity(
            self.admin_id,
            "ADMIN_LOGIN"
        )

        result = get_admin_activity_report()

        item = result["items"][0]

        self.assertEqual(
            item["username"],
            "admin_one"
        )

        self.assertEqual(
            item["full_name"],
            "Admin One"
        )

        self.assertEqual(
            item["role"],
            "ADMIN"
        )

        self.assertEqual(
            item["admin_status"],
            "ACTIVE"
        )

    def test_filter_by_admin_id(self):

        self.insert_activity(
            self.admin_id,
            "ADMIN_LOGIN"
        )

        self.insert_activity(
            self.second_admin_id,
            "ADMIN_CREATED"
        )

        result = get_admin_activity_report(
            admin_id=self.admin_id
        )

        self.assertEqual(result["total"], 1)

        self.assertEqual(
            result["items"][0]["admin_id"],
            self.admin_id
        )

    def test_filter_by_action(self):

        self.insert_activity(
            self.admin_id,
            "ADMIN_LOGIN"
        )

        self.insert_activity(
            self.admin_id,
            "ADMIN_CREATED"
        )

        result = get_admin_activity_report(
            action="LOGIN"
        )

        self.assertEqual(result["total"], 1)

        self.assertEqual(
            result["items"][0]["action"],
            "ADMIN_LOGIN"
        )

    def test_filter_by_start_date(self):

        self.insert_activity(
            self.admin_id,
            "OLD_ACTIVITY",
            "2026-12-20 10:00:00"
        )

        self.insert_activity(
            self.admin_id,
            "NEW_ACTIVITY",
            "2026-12-27 10:00:00"
        )

        result = get_admin_activity_report(
            start_date="2026-12-25"
        )

        self.assertEqual(result["total"], 1)

        self.assertEqual(
            result["items"][0]["action"],
            "NEW_ACTIVITY"
        )

    def test_filter_by_end_date(self):

        self.insert_activity(
            self.admin_id,
            "OLD_ACTIVITY",
            "2026-12-20 10:00:00"
        )

        self.insert_activity(
            self.admin_id,
            "NEW_ACTIVITY",
            "2026-12-27 23:59:59"
        )

        result = get_admin_activity_report(
            end_date="2026-12-25"
        )

        self.assertEqual(result["total"], 1)

        self.assertEqual(
            result["items"][0]["action"],
            "OLD_ACTIVITY"
        )

    def test_filter_by_date_range(self):

        self.insert_activity(
            self.admin_id,
            "BEFORE_RANGE",
            "2026-12-20 10:00:00"
        )

        self.insert_activity(
            self.admin_id,
            "INSIDE_RANGE",
            "2026-12-25 10:00:00"
        )

        self.insert_activity(
            self.admin_id,
            "AFTER_RANGE",
            "2026-12-27 10:00:00"
        )

        result = get_admin_activity_report(
            start_date="2026-12-24",
            end_date="2026-12-26"
        )

        self.assertEqual(result["total"], 1)

        self.assertEqual(
            result["items"][0]["action"],
            "INSIDE_RANGE"
        )

    def test_customer_activity_is_excluded(self):

        self.insert_activity(
            self.admin_id,
            "ADMIN_LOGIN"
        )

        with database.get_connection() as connection:

            connection.execute(
                """
                INSERT INTO audit_logs (
                    actor_type,
                    actor_id,
                    action,
                    description
                )
                VALUES (?, ?, ?, ?)
                """,
                (
                    "CUSTOMER",
                    1,
                    "CUSTOMER_LOGIN",
                    "Customer login"
                )
            )

        result = get_admin_activity_report()

        self.assertEqual(result["total"], 1)

        self.assertEqual(
            result["items"][0]["action"],
            "ADMIN_LOGIN"
        )

    def test_end_date_includes_entire_day(self):

        self.insert_activity(
            self.admin_id,
            "END_OF_DAY",
            "2026-12-26 23:59:59"
        )

        self.insert_activity(
            self.admin_id,
            "NEXT_DAY",
            "2026-12-27 00:00:00"
        )

        result = get_admin_activity_report(
            end_date="2026-12-26"
        )

        self.assertEqual(result["total"], 1)

        self.assertEqual(
            result["items"][0]["action"],
            "END_OF_DAY"
        )

    def test_same_date_filter_returns_only_selected_day(self):

        self.insert_activity(
            self.admin_id,
            "SELECTED_DAY",
            "2026-12-26 23:59:59"
        )

        self.insert_activity(
            self.admin_id,
            "NEXT_DAY",
            "2026-12-27 00:00:00"
        )

        result = get_admin_activity_report(
            start_date="2026-12-26",
            end_date="2026-12-26"
        )

        self.assertEqual(result["total"], 1)

        self.assertEqual(
            result["items"][0]["action"],
            "SELECTED_DAY"
        )

    def test_admin_activity_pagination(self):

        self.insert_activity(
            self.admin_id,
            "ACTIVITY_ONE",
            "2026-12-27 10:00:00"
        )

        self.insert_activity(
            self.admin_id,
            "ACTIVITY_TWO",
            "2026-12-27 11:00:00"
        )

        self.insert_activity(
            self.admin_id,
            "ACTIVITY_THREE",
            "2026-12-27 12:00:00"
        )

        result = get_admin_activity_report(
            limit=2,
            offset=1
        )

        self.assertEqual(result["total"], 3)
        self.assertEqual(result["returned"], 2)
        self.assertEqual(result["limit"], 2)
        self.assertEqual(result["offset"], 1)

    def test_invalid_admin_id(self):

        with self.assertRaises(ValidationError):

            get_admin_activity_report(
                admin_id=0
            )

    def test_invalid_admin_id_type(self):

        with self.assertRaises(ValidationError):

            get_admin_activity_report(
                admin_id="1"
            )

    def test_invalid_date_range(self):

        with self.assertRaises(ValidationError):

            get_admin_activity_report(
                start_date="2026-12-27",
                end_date="2026-12-20"
            )

    def test_deleted_admin_activity_remains_visible(self):

        # Create activity for an administrator.

        self.insert_activity(
            self.admin_id,
            "ADMIN_LOGIN"
        )

        # Delete the administrator.

        with database.get_connection() as connection:

            connection.execute(
                """
                DELETE FROM admin_users
                WHERE id = ?
                """,
                (self.admin_id,)
            )

        # Generate administrator activity report.

        result = get_admin_activity_report()

        # Audit history must still be available.

        self.assertEqual(result["total"], 1)

        self.assertEqual(result["returned"], 1)

        item = result["items"][0]

        self.assertEqual(
            item["admin_id"],
            self.admin_id
        )

        self.assertEqual(
            item["action"],
            "ADMIN_LOGIN"
        )

        # Deleted administrator details should be None.

        self.assertIsNone(item["username"])

        self.assertIsNone(item["full_name"])

        self.assertIsNone(item["role"])

        self.assertIsNone(item["admin_status"])

    def test_admin_activity_report_does_not_modify_data(self):

        self.insert_activity(
            self.admin_id,
            "ADMIN_LOGIN"
        )

        before = get_admin_activity_report()

        after = get_admin_activity_report()

        self.assertEqual(before, after)

if __name__ == "__main__":
    unittest.main()
