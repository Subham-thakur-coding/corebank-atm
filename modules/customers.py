
import re
import secrets

from core.database import get_connection

from core.exceptions import ValidationError


# ==============================================
# CUSTOMER CONFIGURATION
# ==============================================

CUSTOMER_NUMBER_PREFIX = "CB"

VALID_CUSTOMER_STATUSES = (
    "ACTIVE",
    "INACTIVE",
    "BLOCKED"
)


# ==============================================
# CUSTOMER NUMBER GENERATOR
# ==============================================

def generate_customer_number():

    random_number = secrets.randbelow(10**10)

    return f"{CUSTOMER_NUMBER_PREFIX}{random_number:010d}"


# ==============================================
# CUSTOMER VALIDATION
# ==============================================

def validate_customer_name(name):

    if not isinstance(name, str):
        raise ValidationError("Customer name must be text.")

    name = name.strip()

    if len(name) < 2 or len(name) > 100:
        raise ValidationError(
            "Customer name must contain 2 to 100 characters."
        )

    if not any(character.isalpha() for character in name):
        raise ValidationError("Enter a valid customer name.")

    return name


def validate_email(email):

    if email is None:
        return None

    if not isinstance(email, str):
        raise ValidationError("Invalid email address.")

    email = email.strip().lower()

    if not email:
        return None

    if len(email) > 254:
        raise ValidationError("Email address is too long.")

    email_pattern = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"

    if not re.fullmatch(email_pattern, email):
        raise ValidationError("Enter a valid email address.")

    return email


def validate_phone(phone):

    if phone is None:
        return None

    if not isinstance(phone, str):
        raise ValidationError("Invalid phone number.")

    phone = phone.strip()

    if not phone:
        return None

    if not re.fullmatch(r"\+?[0-9]{10,15}", phone):
        raise ValidationError(
            "Phone number must contain 10 to 15 digits."
        )

    return phone


def validate_address(address):

    if address is None:
        return None

    if not isinstance(address, str):
        raise ValidationError("Invalid address.")

    address = address.strip()

    if len(address) > 500:
        raise ValidationError("Address is too long.")

    return address or None


# ==============================================
# CUSTOMER REGISTRATION
# ==============================================

def register_customer(
    full_name,
    email=None,
    phone=None,
    address=None
):

    full_name = validate_customer_name(full_name)

    email = validate_email(email)

    phone = validate_phone(phone)

    address = validate_address(address)

    with get_connection() as connection:

        # Check duplicate email

        if email:

            existing_email = connection.execute(
                """
                SELECT id

                FROM customers

                WHERE email = ?
                """,
                (email,)
            ).fetchone()

            if existing_email:
                raise ValidationError(
                    "This email address is already registered."
                )

        # Check duplicate phone

        if phone:

            existing_phone = connection.execute(
                """
                SELECT id

                FROM customers

                WHERE phone = ?
                """,
                (phone,)
            ).fetchone()

            if existing_phone:
                raise ValidationError(
                    "This phone number is already registered."
                )

        # Generate unique customer number

        for attempt in range(5):

            customer_number = generate_customer_number()

            existing_customer = connection.execute(
                """
                SELECT id

                FROM customers

                WHERE customer_number = ?
                """,
                (customer_number,)
            ).fetchone()

            if existing_customer is None:
                break

        else:

            raise RuntimeError(
                "Unable to generate a unique customer number."
            )

        # Insert customer

        cursor = connection.execute(
            """
            INSERT INTO customers (

                customer_number,
                full_name,
                email,
                phone,
                address

            )

            VALUES (?, ?, ?, ?, ?)
            """,
            (
                customer_number,
                full_name,
                email,
                phone,
                address
            )
        )

        customer_id = cursor.lastrowid

        # Return newly registered customer

        customer = connection.execute(
            """
            SELECT *

            FROM customers

            WHERE id = ?
            """,
            (customer_id,)
        ).fetchone()

        return dict(customer)


# ==============================================
# GET CUSTOMER BY ID
# ==============================================

def get_customer_by_id(customer_id):

    with get_connection() as connection:

        customer = connection.execute(
            """
            SELECT *

            FROM customers

            WHERE id = ?
            """,
            (customer_id,)
        ).fetchone()

        if customer is None:
            return None

        return dict(customer)


# ==============================================
# GET CUSTOMER BY CUSTOMER NUMBER
# ==============================================

def get_customer_by_number(customer_number):

    if not isinstance(customer_number, str):
        raise ValidationError("Invalid customer number.")

    customer_number = customer_number.strip().upper()

    with get_connection() as connection:

        customer = connection.execute(
            """
            SELECT *

            FROM customers

            WHERE customer_number = ?
            """,
            (customer_number,)
        ).fetchone()

        if customer is None:
            return None

        return dict(customer)


# ==============================================
# LIST ALL CUSTOMERS
# ==============================================

def list_customers(limit=100):

    if (
        isinstance(limit, bool)
        or not isinstance(limit, int)
        or not 1 <= limit <= 1000
    ):
        raise ValidationError(
            "Customer limit must be between 1 and 1000."
        )

    with get_connection() as connection:

        customers = connection.execute(
            """
            SELECT *

            FROM customers

            ORDER BY id DESC

            LIMIT ?
            """,
            (limit,)
        ).fetchall()

        return [
            dict(customer)
            for customer in customers
        ]


# ==============================================
# SEARCH CUSTOMERS
# ==============================================

def search_customers(search_text, limit=50):

    if not isinstance(search_text, str):
        raise ValidationError("Invalid search input.")

    search_text = search_text.strip()

    if not search_text:
        return []

    if (
        isinstance(limit, bool)
        or not isinstance(limit, int)
        or not 1 <= limit <= 1000
    ):
        raise ValidationError(
            "Search limit must be between 1 and 1000."
        )

    search_pattern = f"%{search_text}%"

    with get_connection() as connection:

        customers = connection.execute(
            """
            SELECT *

            FROM customers

            WHERE customer_number LIKE ?
               OR full_name LIKE ?
               OR email LIKE ?
               OR phone LIKE ?

            ORDER BY id DESC

            LIMIT ?
            """,
            (
                search_pattern,
                search_pattern,
                search_pattern,
                search_pattern,
                limit
            )
        ).fetchall()

        return [
            dict(customer)
            for customer in customers
        ]


# ==============================================
# UPDATE CUSTOMER INFORMATION
# ==============================================

def update_customer(customer_id, **updates):

    allowed_fields = {
        "full_name",
        "email",
        "phone",
        "address"
    }

    if not updates:
        raise ValidationError(
            "Provide at least one field to update."
        )

    invalid_fields = set(updates) - allowed_fields

    if invalid_fields:
        raise ValidationError(
            "Invalid customer update fields."
        )

    if "full_name" in updates:

        updates["full_name"] = validate_customer_name(
            updates["full_name"]
        )

    if "email" in updates:

        updates["email"] = validate_email(
            updates["email"]
        )

    if "phone" in updates:

        updates["phone"] = validate_phone(
            updates["phone"]
        )

    if "address" in updates:

        updates["address"] = validate_address(
            updates["address"]
        )

    with get_connection() as connection:

        customer = connection.execute(
            """
            SELECT id

            FROM customers

            WHERE id = ?
            """,
            (customer_id,)
        ).fetchone()

        if customer is None:
            return None

        # Check duplicate email

        if updates.get("email"):

            existing = connection.execute(
                """
                SELECT id

                FROM customers

                WHERE email = ?
                AND id != ?
                """,
                (
                    updates["email"],
                    customer_id
                )
            ).fetchone()

            if existing:
                raise ValidationError(
                    "This email address is already registered."
                )

        # Check duplicate phone

        if updates.get("phone"):

            existing = connection.execute(
                """
                SELECT id

                FROM customers

                WHERE phone = ?
                AND id != ?
                """,
                (
                    updates["phone"],
                    customer_id
                )
            ).fetchone()

            if existing:
                raise ValidationError(
                    "This phone number is already registered."
                )

        # Build safe dynamic update query.
        # Field names come only from our allowlist.

        set_clause = ", ".join(
            f"{field} = ?" for field in updates
        )

        values = list(updates.values())

        values.append(customer_id)

        connection.execute(
            f"""
            UPDATE customers

            SET {set_clause},
                updated_at = CURRENT_TIMESTAMP

            WHERE id = ?
            """,
            values
        )

        updated_customer = connection.execute(
            """
            SELECT *

            FROM customers

            WHERE id = ?
            """,
            (customer_id,)
        ).fetchone()

        return dict(updated_customer)


# ==============================================
# CHANGE CUSTOMER STATUS
# ==============================================

def set_customer_status(customer_id, status):

    if not isinstance(status, str):
        raise ValidationError("Invalid customer status.")

    status = status.strip().upper()

    if status not in VALID_CUSTOMER_STATUSES:
        raise ValidationError(
            "Status must be ACTIVE, INACTIVE or BLOCKED."
        )

    with get_connection() as connection:

        cursor = connection.execute(
            """
            UPDATE customers

            SET status = ?,
                updated_at = CURRENT_TIMESTAMP

            WHERE id = ?
            """,
            (
                status,
                customer_id
            )
        )

        if cursor.rowcount == 0:
            return None

        customer = connection.execute(
            """
            SELECT *

            FROM customers

            WHERE id = ?
            """,
            (customer_id,)
        ).fetchone()

        return dict(customer)
