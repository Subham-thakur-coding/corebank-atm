
import sqlite3

from contextlib import contextmanager

from config.settings import DATABASE_PATH, DATABASE_DIR


# ==============================================
# DATABASE SCHEMA
# ==============================================

DATABASE_SCHEMA = """

-- ==========================================
-- CUSTOMERS TABLE
-- ==========================================

CREATE TABLE IF NOT EXISTS customers (

    id INTEGER PRIMARY KEY AUTOINCREMENT,

    customer_number TEXT NOT NULL UNIQUE,

    full_name TEXT NOT NULL,

    email TEXT UNIQUE,

    phone TEXT UNIQUE,

    address TEXT,

    status TEXT NOT NULL DEFAULT 'ACTIVE'
        CHECK (status IN ('ACTIVE', 'INACTIVE', 'BLOCKED')),

    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP

);


-- ==========================================
-- BANK ACCOUNTS TABLE
-- ==========================================

CREATE TABLE IF NOT EXISTS accounts (

    id INTEGER PRIMARY KEY AUTOINCREMENT,

    customer_id INTEGER NOT NULL,

    account_number TEXT NOT NULL UNIQUE,

    account_type TEXT NOT NULL DEFAULT 'SAVINGS'
        CHECK (account_type IN ('SAVINGS', 'CURRENT')),

    balance_paise INTEGER NOT NULL DEFAULT 0
        CHECK (balance_paise >= 0),

    status TEXT NOT NULL DEFAULT 'ACTIVE'
        CHECK (status IN ('ACTIVE', 'FROZEN', 'CLOSED')),

    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (customer_id)
        REFERENCES customers(id)
        ON DELETE RESTRICT

);


-- ==========================================
-- ATM CARDS TABLE
-- ==========================================

CREATE TABLE IF NOT EXISTS atm_cards (

    id INTEGER PRIMARY KEY AUTOINCREMENT,

    account_id INTEGER NOT NULL,

    card_number TEXT NOT NULL UNIQUE,

    pin_salt TEXT NOT NULL,

    pin_hash TEXT NOT NULL,

    failed_attempts INTEGER NOT NULL DEFAULT 0
        CHECK (failed_attempts >= 0),

    blocked_until TEXT,

    status TEXT NOT NULL DEFAULT 'ACTIVE'
        CHECK (status IN ('ACTIVE', 'BLOCKED', 'EXPIRED')),

    expiry_date TEXT NOT NULL,

    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (account_id)
        REFERENCES accounts(id)
        ON DELETE RESTRICT

);


-- ==========================================
-- TRANSACTIONS TABLE
-- ==========================================

CREATE TABLE IF NOT EXISTS transactions (

    id INTEGER PRIMARY KEY AUTOINCREMENT,

    reference_number TEXT NOT NULL UNIQUE,

    transaction_type TEXT NOT NULL
        CHECK (
            transaction_type IN (
                'DEPOSIT',
                'WITHDRAWAL',
                'TRANSFER',
                'ADJUSTMENT'
            )
        ),

    source_account_id INTEGER,

    destination_account_id INTEGER,

    amount_paise INTEGER NOT NULL
        CHECK (amount_paise > 0),

    status TEXT NOT NULL DEFAULT 'PENDING'
        CHECK (
            status IN (
                'PENDING',
                'SUCCESS',
                'FAILED',
                'REVERSED'
            )
        ),

    description TEXT,

    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (source_account_id)
        REFERENCES accounts(id)
        ON DELETE RESTRICT,

    FOREIGN KEY (destination_account_id)
        REFERENCES accounts(id)
        ON DELETE RESTRICT,

    CHECK (
        source_account_id IS NOT NULL
        OR destination_account_id IS NOT NULL
    )

);


-- ==========================================
-- ATM CASH INVENTORY
-- ==========================================

CREATE TABLE IF NOT EXISTS atm_inventory (

    id INTEGER PRIMARY KEY AUTOINCREMENT,

    denomination_paise INTEGER NOT NULL UNIQUE
        CHECK (denomination_paise > 0),

    note_count INTEGER NOT NULL DEFAULT 0
        CHECK (note_count >= 0),

    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP

);


-- ==========================================
-- BENEFICIARIES TABLE
-- ==========================================

CREATE TABLE IF NOT EXISTS beneficiaries (

    id INTEGER PRIMARY KEY AUTOINCREMENT,

    customer_id INTEGER NOT NULL,

    beneficiary_name TEXT NOT NULL,

    account_number TEXT NOT NULL,

    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (customer_id)
        REFERENCES customers(id)
        ON DELETE RESTRICT,

    UNIQUE (customer_id, account_number)

);


-- ==========================================
-- LOGIN ATTEMPTS TABLE
-- ==========================================

CREATE TABLE IF NOT EXISTS login_attempts (

    id INTEGER PRIMARY KEY AUTOINCREMENT,

    card_number TEXT NOT NULL,

    success INTEGER NOT NULL
        CHECK (success IN (0, 1)),

    attempted_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

    description TEXT

);


-- ==========================================
-- DAILY WITHDRAWAL LIMITS
-- ==========================================

CREATE TABLE IF NOT EXISTS daily_limits (

    id INTEGER PRIMARY KEY AUTOINCREMENT,

    account_id INTEGER NOT NULL,

    limit_date TEXT NOT NULL,

    withdrawal_limit_paise INTEGER NOT NULL
        CHECK (withdrawal_limit_paise >= 0),

    withdrawn_paise INTEGER NOT NULL DEFAULT 0
        CHECK (withdrawn_paise >= 0),

    FOREIGN KEY (account_id)
        REFERENCES accounts(id)
        ON DELETE RESTRICT,

    UNIQUE (account_id, limit_date),

    CHECK (withdrawn_paise <= withdrawal_limit_paise)

);


-- ==========================================
-- ADMIN USERS TABLE
-- ==========================================

CREATE TABLE IF NOT EXISTS admin_users (

    id INTEGER PRIMARY KEY AUTOINCREMENT,

    username TEXT NOT NULL UNIQUE,

    password_salt TEXT NOT NULL,

    password_hash TEXT NOT NULL,

    full_name TEXT NOT NULL,

    role TEXT NOT NULL DEFAULT 'ADMIN'
        CHECK (role IN ('ADMIN', 'SUPER_ADMIN')),

    status TEXT NOT NULL DEFAULT 'ACTIVE'
        CHECK (status IN ('ACTIVE', 'INACTIVE')),

    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP

);


-- ==========================================
-- AUDIT LOGS TABLE
-- ==========================================

CREATE TABLE IF NOT EXISTS audit_logs (

    id INTEGER PRIMARY KEY AUTOINCREMENT,

    actor_type TEXT NOT NULL
        CHECK (actor_type IN ('CUSTOMER', 'ADMIN', 'SYSTEM')),

    actor_id INTEGER,

    action TEXT NOT NULL,

    description TEXT,

    ip_address TEXT,

    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP

);

-- ==========================================
-- ATM SESSIONS TABLE
-- ==========================================

CREATE TABLE IF NOT EXISTS atm_sessions (

    id INTEGER PRIMARY KEY AUTOINCREMENT,

    session_token_hash TEXT NOT NULL UNIQUE,

    customer_id INTEGER NOT NULL,

    account_id INTEGER NOT NULL,

    card_id INTEGER NOT NULL,

    created_at TEXT NOT NULL,

    last_activity_at TEXT NOT NULL,

    expires_at TEXT NOT NULL,

    ended_at TEXT,

    status TEXT NOT NULL DEFAULT 'ACTIVE'
        CHECK (
            status IN (
                'ACTIVE',
                'EXPIRED',
                'LOGGED_OUT'
            )
        ),

    FOREIGN KEY (customer_id)
        REFERENCES customers(id)
        ON DELETE RESTRICT,

    FOREIGN KEY (account_id)
        REFERENCES accounts(id)
        ON DELETE RESTRICT,

    FOREIGN KEY (card_id)
        REFERENCES atm_cards(id)
        ON DELETE RESTRICT

);


CREATE INDEX IF NOT EXISTS idx_sessions_customer
ON atm_sessions(customer_id, status);


CREATE INDEX IF NOT EXISTS idx_sessions_expiry
ON atm_sessions(status, expires_at);

-- ==========================================
-- DATABASE INDEXES
-- ==========================================

CREATE INDEX IF NOT EXISTS idx_accounts_customer
ON accounts(customer_id);


CREATE INDEX IF NOT EXISTS idx_cards_account
ON atm_cards(account_id);


CREATE INDEX IF NOT EXISTS idx_transactions_source
ON transactions(source_account_id);


CREATE INDEX IF NOT EXISTS idx_transactions_destination
ON transactions(destination_account_id);


CREATE INDEX IF NOT EXISTS idx_transactions_date
ON transactions(created_at);


CREATE INDEX IF NOT EXISTS idx_login_card
ON login_attempts(card_number);


CREATE INDEX IF NOT EXISTS idx_audit_actor
ON audit_logs(actor_type, actor_id);


"""


# ==============================================
# DATABASE CONNECTION MANAGER
# ==============================================

@contextmanager
def get_connection():

    connection = None

    try:

        connection = sqlite3.connect(
            DATABASE_PATH,
            timeout=10
        )

        # Return rows as dictionary-like objects

        connection.row_factory = sqlite3.Row

        # Enable foreign key validation

        connection.execute(
            "PRAGMA foreign_keys = ON"
        )

        # Configure busy timeout

        connection.execute(
            "PRAGMA busy_timeout = 10000"
        )

        yield connection

        # Commit successful operations

        connection.commit()

    except Exception:

        # Roll back unsuccessful operations

        if connection is not None:
            connection.rollback()

        raise

    finally:

        # Always close the connection

        if connection is not None:
            connection.close()


# ==============================================
# DATABASE INITIALIZATION
# ==============================================

def initialize_database():

    # Ensure database directory exists

    DATABASE_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    with get_connection() as connection:

        # Enable WAL journal mode

        connection.execute(
            "PRAGMA journal_mode = WAL"
        )

        # Create all tables and indexes atomically

        connection.executescript(
            "BEGIN IMMEDIATE;\n"
            + DATABASE_SCHEMA
            + "\nCOMMIT;"
        )

    print("Database initialized successfully.")


# ==============================================
# DATABASE TABLE INSPECTION
# ==============================================

def get_database_tables():

    query = """

        SELECT name

        FROM sqlite_master

        WHERE type = 'table'

        AND name NOT LIKE 'sqlite_%'

        ORDER BY name

    """

    with get_connection() as connection:

        cursor = connection.execute(query)

        return [
            row["name"]
            for row in cursor.fetchall()
        ]


# ==============================================
# DATABASE CONNECTION TEST
# ==============================================

def test_database_connection():

    with get_connection() as connection:

        result = connection.execute(
            "SELECT sqlite_version() AS version"
        ).fetchone()

        return result["version"]
