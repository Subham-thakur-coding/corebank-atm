
import re
import sqlite3

from core.database import get_connection
from core.security import hash_password, verify_password, validate_password
from core.audit import record_audit_log

from core.exceptions import (
    ValidationError,
    AuthenticationError,
    AccountError,
    NotFoundError
)


# ==========================================
# ADMIN CONFIGURATION
# ==========================================

ADMIN_ROLES = ("ADMIN", "SUPER_ADMIN")

ADMIN_STATUSES = ("ACTIVE", "INACTIVE")

MIN_USERNAME_LENGTH = 3
MAX_USERNAME_LENGTH = 30

MAX_FULL_NAME_LENGTH = 100


# ==========================================
# VALIDATION FUNCTIONS
# ==========================================

def validate_username(username):

    if not isinstance(username, str):
        raise ValidationError("Username must be text.")

    username = username.strip().lower()

    if not MIN_USERNAME_LENGTH <= len(username) <= MAX_USERNAME_LENGTH:
        raise ValidationError(
            "Username must contain 3 to 30 characters."
        )

    if not re.fullmatch(r"[a-z0-9_]+", username):
        raise ValidationError(
            "Username can contain only lowercase letters, numbers and underscores."
        )

    return username


def validate_full_name(full_name):

    if not isinstance(full_name, str):
        raise ValidationError("Full name must be text.")

    full_name = full_name.strip()

    if not full_name:
        raise ValidationError("Full name cannot be empty.")

    if len(full_name) > MAX_FULL_NAME_LENGTH:
        raise ValidationError(
            "Full name cannot exceed 100 characters."
        )

    return full_name


def validate_admin_role(role):

    if not isinstance(role, str):
        raise ValidationError("Invalid administrator role.")

    role = role.strip().upper()

    if role not in ADMIN_ROLES:
        raise ValidationError("Invalid administrator role.")

    return role


def validate_admin_status(status):

    if not isinstance(status, str):
        raise ValidationError("Invalid administrator status.")

    status = status.strip().upper()

    if status not in ADMIN_STATUSES:
        raise ValidationError("Invalid administrator status.")

    return status


def validate_admin_id(admin_id):

    if (
        isinstance(admin_id, bool)
        or not isinstance(admin_id, int)
        or admin_id <= 0
    ):
        raise ValidationError("Invalid administrator ID.")

    return admin_id


# ==========================================
# DATABASE HELPER FUNCTIONS
# ==========================================

def get_admin_record(connection, admin_id):

    admin = connection.execute(
        """
        SELECT *

        FROM admin_users

        WHERE id = ?
        """,
        (admin_id,)
    ).fetchone()

    if admin is None:
        raise NotFoundError("Administrator not found.")

    return admin


def get_active_super_admin(connection, admin_id):

    admin = get_admin_record(
        connection,
        admin_id
    )

    if admin["status"] != "ACTIVE":
        raise AuthenticationError(
            "Administrator account is inactive."
        )

    if admin["role"] != "SUPER_ADMIN":
        raise AuthenticationError(
            "Super administrator permission required."
        )

    return admin


def get_active_super_admin_count(connection):

    result = connection.execute(
        """
        SELECT COUNT(*) AS total

        FROM admin_users

        WHERE role = 'SUPER_ADMIN'

        AND status = 'ACTIVE'
        """
    ).fetchone()

    return result["total"]


def get_admin_public_data(admin):

    return {
        "id": admin["id"],
        "username": admin["username"],
        "full_name": admin["full_name"],
        "role": admin["role"],
        "status": admin["status"],
        "created_at": admin["created_at"]
    }


# ==========================================
# FIRST SUPER ADMIN BOOTSTRAP
# ==========================================

def bootstrap_super_admin(username, password, full_name):

    username = validate_username(username)

    full_name = validate_full_name(full_name)

    if not validate_password(password):
        raise ValidationError(
            "Password must contain 12 to 128 characters."
        )

    password_data = hash_password(password)

    with get_connection() as connection:

        connection.execute("BEGIN IMMEDIATE")

        existing_admin = connection.execute(
            """
            SELECT id

            FROM admin_users

            LIMIT 1
            """
        ).fetchone()

        if existing_admin is not None:
            raise AccountError(
                "Administrator bootstrap has already been completed."
            )

        try:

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

                VALUES (?, ?, ?, ?, 'SUPER_ADMIN', 'ACTIVE')
                """,
                (
                    username,
                    password_data["salt"],
                    password_data["hash"],
                    full_name
                )
            )

        except sqlite3.IntegrityError as error:

            raise AccountError(
                "Unable to create the first administrator."
            ) from error

        admin_id = cursor.lastrowid

        record_audit_log(
            connection,
            actor_type="ADMIN",
            actor_id=admin_id,
            action="SUPER_ADMIN_BOOTSTRAPPED",
            description="Initial super administrator created."
        )

        return get_admin_public_data(
            get_admin_record(connection, admin_id)
        )


# ==========================================
# CREATE ADDITIONAL ADMINISTRATOR
# ==========================================

def create_admin(
    actor_admin_id,
    username,
    password,
    full_name,
    role="ADMIN"
):

    actor_admin_id = validate_admin_id(actor_admin_id)

    username = validate_username(username)

    full_name = validate_full_name(full_name)

    role = validate_admin_role(role)

    if not validate_password(password):
        raise ValidationError(
            "Password must contain 12 to 128 characters."
        )

    password_data = hash_password(password)

    with get_connection() as connection:

        connection.execute("BEGIN IMMEDIATE")

        get_active_super_admin(
            connection,
            actor_admin_id
        )

        try:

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

                VALUES (?, ?, ?, ?, ?, 'ACTIVE')
                """,
                (
                    username,
                    password_data["salt"],
                    password_data["hash"],
                    full_name,
                    role
                )
            )

        except sqlite3.IntegrityError as error:

            raise AccountError(
                "Username already exists or administrator could not be created."
            ) from error

        admin_id = cursor.lastrowid

        record_audit_log(
            connection,
            actor_type="ADMIN",
            actor_id=actor_admin_id,
            action="ADMIN_CREATED",
            description=(
                f"Administrator ID {admin_id} created with role {role}."
            )
        )

        return get_admin_public_data(
            get_admin_record(connection, admin_id)
        )


# ==========================================
# GET ADMINISTRATOR BY ID
# ==========================================

def get_admin_by_id(admin_id):

    admin_id = validate_admin_id(admin_id)

    with get_connection() as connection:

        admin = get_admin_record(
            connection,
            admin_id
        )

        return get_admin_public_data(admin)


# ==========================================
# GET ADMINISTRATOR BY USERNAME
# ==========================================

def get_admin_by_username(username):

    username = validate_username(username)

    with get_connection() as connection:

        admin = connection.execute(
            """
            SELECT *

            FROM admin_users

            WHERE username = ?
            """,
            (username,)
        ).fetchone()

        if admin is None:
            raise NotFoundError("Administrator not found.")

        return get_admin_public_data(admin)


# ==========================================
# ADMIN AUTHENTICATION
# ==========================================

def authenticate_admin(username, password):

    if not isinstance(username, str):
        raise AuthenticationError(
            "Invalid administrator credentials."
        )

    username = username.strip().lower()

    if not isinstance(password, str):
        raise AuthenticationError(
            "Invalid administrator credentials."
        )

    with get_connection() as connection:

        admin = connection.execute(
            """
            SELECT *

            FROM admin_users

            WHERE username = ?
            """,
            (username,)
        ).fetchone()

        if admin is None:
            raise AuthenticationError(
                "Invalid administrator credentials."
            )

        if admin["status"] != "ACTIVE":
            raise AuthenticationError(
                "Administrator account is inactive."
            )

        password_valid = verify_password(
            password,
            admin["password_salt"],
            admin["password_hash"]
        )

        if not password_valid:
            raise AuthenticationError(
                "Invalid administrator credentials."
            )

        record_audit_log(
            connection,
            actor_type="ADMIN",
            actor_id=admin["id"],
            action="ADMIN_LOGIN",
            description="Administrator login successful."
        )

        return get_admin_public_data(admin)


# ==========================================
# CHANGE OWN ADMIN PASSWORD
# ==========================================

def change_admin_password(
    admin_id,
    current_password,
    new_password
):

    admin_id = validate_admin_id(admin_id)

    if not isinstance(current_password, str):
        raise ValidationError("Invalid current password.")

    if not validate_password(new_password):
        raise ValidationError(
            "New password must contain 12 to 128 characters."
        )

    with get_connection() as connection:

        connection.execute("BEGIN IMMEDIATE")

        admin = get_admin_record(
            connection,
            admin_id
        )

        if admin["status"] != "ACTIVE":
            raise AuthenticationError(
                "Administrator account is inactive."
            )

        if not verify_password(
            current_password,
            admin["password_salt"],
            admin["password_hash"]
        ):
            raise AuthenticationError(
                "Current password is incorrect."
            )

        if current_password == new_password:
            raise ValidationError(
                "New password must be different from the current password."
            )

        password_data = hash_password(new_password)

        connection.execute(
            """
            UPDATE admin_users

            SET password_salt = ?,
                password_hash = ?

            WHERE id = ?
            """,
            (
                password_data["salt"],
                password_data["hash"],
                admin_id
            )
        )

        record_audit_log(
            connection,
            actor_type="ADMIN",
            actor_id=admin_id,
            action="ADMIN_PASSWORD_CHANGED",
            description="Administrator changed their password."
        )

        return True


# ==========================================
# UPDATE ADMINISTRATOR STATUS
# ==========================================

def update_admin_status(
    actor_admin_id,
    target_admin_id,
    new_status
):

    actor_admin_id = validate_admin_id(actor_admin_id)

    target_admin_id = validate_admin_id(target_admin_id)

    new_status = validate_admin_status(new_status)

    with get_connection() as connection:

        connection.execute("BEGIN IMMEDIATE")

        get_active_super_admin(
            connection,
            actor_admin_id
        )

        target = get_admin_record(
            connection,
            target_admin_id
        )

        if actor_admin_id == target_admin_id:
            raise AccountError(
                "You cannot change your own administrator status."
            )

        if target["status"] == new_status:
            raise AccountError(
                "Administrator already has this status."
            )

        if (
            target["role"] == "SUPER_ADMIN"
            and new_status == "INACTIVE"
            and get_active_super_admin_count(connection) <= 1
        ):
            raise AccountError(
                "The last active SUPER_ADMIN cannot be deactivated."
            )

        connection.execute(
            """
            UPDATE admin_users

            SET status = ?

            WHERE id = ?
            """,
            (
                new_status,
                target_admin_id
            )
        )

        record_audit_log(
            connection,
            actor_type="ADMIN",
            actor_id=actor_admin_id,
            action="ADMIN_STATUS_UPDATED",
            description=(
                f"Administrator ID {target_admin_id} "
                f"status changed to {new_status}."
            )
        )

        return get_admin_public_data(
            get_admin_record(connection, target_admin_id)
        )


# ==========================================
# UPDATE ADMINISTRATOR ROLE
# ==========================================

def update_admin_role(
    actor_admin_id,
    target_admin_id,
    new_role
):

    actor_admin_id = validate_admin_id(actor_admin_id)

    target_admin_id = validate_admin_id(target_admin_id)

    new_role = validate_admin_role(new_role)

    with get_connection() as connection:

        connection.execute("BEGIN IMMEDIATE")

        get_active_super_admin(
            connection,
            actor_admin_id
        )

        target = get_admin_record(
            connection,
            target_admin_id
        )

        if actor_admin_id == target_admin_id:
            raise AccountError(
                "You cannot change your own administrator role."
            )

        if target["role"] == new_role:
            raise AccountError(
                "Administrator already has this role."
            )

        if (
            target["role"] == "SUPER_ADMIN"
            and new_role == "ADMIN"
            and target["status"] == "ACTIVE"
            and get_active_super_admin_count(connection) <= 1
        ):
            raise AccountError(
                "The last active SUPER_ADMIN cannot be demoted."
            )

        connection.execute(
            """
            UPDATE admin_users

            SET role = ?

            WHERE id = ?
            """,
            (
                new_role,
                target_admin_id
            )
        )

        record_audit_log(
            connection,
            actor_type="ADMIN",
            actor_id=actor_admin_id,
            action="ADMIN_ROLE_UPDATED",
            description=(
                f"Administrator ID {target_admin_id} "
                f"role changed to {new_role}."
            )
        )

        return get_admin_public_data(
            get_admin_record(connection, target_admin_id)
        )


# ==========================================
# LIST ADMINISTRATORS
# ==========================================

def list_admins():

    with get_connection() as connection:

        admins = connection.execute(
            """
            SELECT *

            FROM admin_users

            ORDER BY id DESC
            """
        ).fetchall()

        return [
            get_admin_public_data(admin)
            for admin in admins
        ]


# ==========================================
# DELETE INACTIVE ADMINISTRATOR
# ==========================================

def delete_admin(actor_admin_id, target_admin_id):

    actor_admin_id = validate_admin_id(actor_admin_id)

    target_admin_id = validate_admin_id(target_admin_id)

    with get_connection() as connection:

        connection.execute("BEGIN IMMEDIATE")

        get_active_super_admin(
            connection,
            actor_admin_id
        )

        target = get_admin_record(
            connection,
            target_admin_id
        )

        if actor_admin_id == target_admin_id:
            raise AccountError(
                "You cannot delete your own administrator account."
            )

        if target["role"] == "SUPER_ADMIN":
            raise AccountError(
                "SUPER_ADMIN accounts cannot be deleted."
            )

        if target["status"] != "INACTIVE":
            raise AccountError(
                "Only inactive administrators can be deleted."
            )

        connection.execute(
            """
            DELETE FROM admin_users

            WHERE id = ?
            """,
            (target_admin_id,)
        )

        record_audit_log(
            connection,
            actor_type="ADMIN",
            actor_id=actor_admin_id,
            action="ADMIN_DELETED",
            description=(
                f"Inactive administrator ID {target_admin_id} deleted."
            )
        )

        return True


# ==========================================
# ADMIN PERMISSION CHECK
# ==========================================

def check_admin_permission(admin_id, required_role="ADMIN"):

    admin_id = validate_admin_id(admin_id)

    required_role = validate_admin_role(required_role)

    with get_connection() as connection:

        admin = get_admin_record(
            connection,
            admin_id
        )

        if admin["status"] != "ACTIVE":
            return False

        if required_role == "ADMIN":
            return admin["role"] in ADMIN_ROLES

        if required_role == "SUPER_ADMIN":
            return admin["role"] == "SUPER_ADMIN"

        return False
