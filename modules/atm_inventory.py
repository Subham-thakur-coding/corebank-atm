
from core.database import get_connection
from core.audit import record_audit_log
from core.exceptions import (
    ValidationError,
    AuthenticationError,
    AccountError,
    NotFoundError
)


# ==============================================
# ATM INVENTORY CONFIGURATION
# ==============================================

CASH_DENOMINATIONS_PAISE = {
    100: 10000,
    200: 20000,
    500: 50000,
}

DENOMINATIONS_DESCENDING = (500, 200, 100)


# ==============================================
# VALIDATE ADMIN ID
# ==============================================

def validate_admin_id(admin_id):

    if (
        isinstance(admin_id, bool)
        or not isinstance(admin_id, int)
        or admin_id <= 0
    ):
        raise ValidationError("Invalid administrator ID.")

    return admin_id


# ==============================================
# VERIFY ADMIN PERMISSION
# ==============================================

def get_authorized_admin(connection, admin_id):

    admin_id = validate_admin_id(admin_id)

    admin = connection.execute(
        """
        SELECT id, username, role, status

        FROM admin_users

        WHERE id = ?
        """,
        (admin_id,)
    ).fetchone()

    if admin is None:
        raise NotFoundError("Administrator does not exist.")

    if admin["status"] != "ACTIVE":
        raise AuthenticationError(
            "Inactive administrators cannot manage ATM cash."
        )

    if admin["role"] not in ("ADMIN", "SUPER_ADMIN"):
        raise AuthenticationError(
            "You do not have permission to manage ATM cash."
        )

    return admin


# ==============================================
# VALIDATE INVENTORY NOTES
# ==============================================

def validate_inventory_notes(notes):

    if not isinstance(notes, dict):
        raise ValidationError(
            "Cash notes must be provided as a dictionary."
        )

    if not notes:
        raise ValidationError(
            "Please provide at least one cash denomination."
        )

    validated_notes = {}

    for denomination, note_count in notes.items():

        if (
            isinstance(denomination, bool)
            or not isinstance(denomination, int)
            or denomination not in CASH_DENOMINATIONS_PAISE
        ):
            raise ValidationError(
                "Accepted denominations are ₹100, ₹200 and ₹500."
            )

        if (
            isinstance(note_count, bool)
            or not isinstance(note_count, int)
            or note_count <= 0
        ):
            raise ValidationError(
                "Note count must be a positive integer."
            )

        validated_notes[denomination] = note_count

    return validated_notes


# ==============================================
# CALCULATE CASH AMOUNT
# ==============================================

def calculate_cash_amount(notes):

    total_amount_paise = 0

    for denomination, note_count in notes.items():

        total_amount_paise += (
            CASH_DENOMINATIONS_PAISE[denomination]
            * note_count
        )

    return total_amount_paise


# ==============================================
# ENSURE INVENTORY DENOMINATIONS EXIST
# ==============================================

def ensure_inventory_rows(connection):

    for denomination_paise in CASH_DENOMINATIONS_PAISE.values():

        connection.execute(
            """
            INSERT OR IGNORE INTO atm_inventory (
                denomination_paise,
                note_count
            )

            VALUES (?, 0)
            """,
            (denomination_paise,)
        )


# ==============================================
# LOAD CASH INTO ATM
# ==============================================

def load_cash(admin_id, notes):

    admin_id = validate_admin_id(admin_id)

    validated_notes = validate_inventory_notes(notes)

    amount_paise = calculate_cash_amount(validated_notes)

    with get_connection() as connection:

        connection.execute("BEGIN IMMEDIATE")

        admin = get_authorized_admin(
            connection,
            admin_id
        )

        ensure_inventory_rows(connection)

        for denomination, note_count in validated_notes.items():

            denomination_paise = (
                CASH_DENOMINATIONS_PAISE[denomination]
            )

            cursor = connection.execute(
                """
                UPDATE atm_inventory

                SET note_count = note_count + ?,
                    updated_at = CURRENT_TIMESTAMP

                WHERE denomination_paise = ?
                """,
                (
                    note_count,
                    denomination_paise
                )
            )

            if cursor.rowcount != 1:
                raise AccountError(
                    "Unable to load cash into ATM inventory."
                )

        record_audit_log(
            connection=connection,
            actor_type="ADMIN",
            actor_id=admin["id"],
            action="ATM_CASH_LOADED",
            description=(
                f"Administrator {admin['username']} loaded "
                f"{validated_notes} into ATM inventory. "
                f"Total: {amount_paise} paise."
            )
        )

        return {
            "admin_id": admin["id"],
            "notes": validated_notes,
            "amount_paise": amount_paise,
            "status": "SUCCESS"
        }


# ==============================================
# REMOVE CASH FROM ATM
# ==============================================

def remove_cash(admin_id, notes):

    admin_id = validate_admin_id(admin_id)

    validated_notes = validate_inventory_notes(notes)

    amount_paise = calculate_cash_amount(validated_notes)

    with get_connection() as connection:

        connection.execute("BEGIN IMMEDIATE")

        admin = get_authorized_admin(
            connection,
            admin_id
        )

        ensure_inventory_rows(connection)

        # Check all requested denominations first.

        for denomination, note_count in validated_notes.items():

            denomination_paise = (
                CASH_DENOMINATIONS_PAISE[denomination]
            )

            inventory = connection.execute(
                """
                SELECT note_count

                FROM atm_inventory

                WHERE denomination_paise = ?
                """,
                (denomination_paise,)
            ).fetchone()

            if (
                inventory is None
                or inventory["note_count"] < note_count
            ):
                raise AccountError(
                    f"Insufficient ₹{denomination} notes "
                    f"in ATM inventory."
                )

        # Remove notes only after all checks pass.

        for denomination, note_count in validated_notes.items():

            denomination_paise = (
                CASH_DENOMINATIONS_PAISE[denomination]
            )

            cursor = connection.execute(
                """
                UPDATE atm_inventory

                SET note_count = note_count - ?,
                    updated_at = CURRENT_TIMESTAMP

                WHERE denomination_paise = ?
                AND note_count >= ?
                """,
                (
                    note_count,
                    denomination_paise,
                    note_count
                )
            )

            if cursor.rowcount != 1:
                raise AccountError(
                    "Unable to remove cash from ATM inventory."
                )

        record_audit_log(
            connection=connection,
            actor_type="ADMIN",
            actor_id=admin["id"],
            action="ATM_CASH_REMOVED",
            description=(
                f"Administrator {admin['username']} removed "
                f"{validated_notes} from ATM inventory. "
                f"Total: {amount_paise} paise."
            )
        )

        return {
            "admin_id": admin["id"],
            "notes": validated_notes,
            "amount_paise": amount_paise,
            "status": "SUCCESS"
        }


# ==============================================
# GET ATM CASH INVENTORY
# ==============================================

def get_inventory():

    with get_connection() as connection:

        inventory_rows = connection.execute(
            """
            SELECT denomination_paise, note_count, updated_at

            FROM atm_inventory

            ORDER BY denomination_paise DESC
            """
        ).fetchall()

        inventory_map = {
            row["denomination_paise"]: row
            for row in inventory_rows
        }

        items = []

        total_notes = 0
        total_cash_paise = 0

        for denomination in DENOMINATIONS_DESCENDING:

            denomination_paise = (
                CASH_DENOMINATIONS_PAISE[denomination]
            )

            row = inventory_map.get(denomination_paise)

            note_count = (
                row["note_count"] if row is not None else 0
            )

            updated_at = (
                row["updated_at"] if row is not None else None
            )

            denomination_total = (
                denomination_paise * note_count
            )

            items.append({
                "denomination": denomination,
                "denomination_paise": denomination_paise,
                "note_count": note_count,
                "total_paise": denomination_total,
                "updated_at": updated_at
            })

            total_notes += note_count
            total_cash_paise += denomination_total

        return {
            "items": items,
            "total_notes": total_notes,
            "total_cash_paise": total_cash_paise
        }


# ==============================================
# CALCULATE EXACT CASH DISPENSING COMBINATION
# ==============================================

def calculate_dispense_notes(amount_paise, available_notes):

    if (
        isinstance(amount_paise, bool)
        or not isinstance(amount_paise, int)
        or amount_paise <= 0
    ):
        raise ValidationError(
            "Withdrawal amount must be a positive integer in paise."
        )

    if amount_paise % 10000 != 0:
        raise AccountError(
            "ATM can dispense amounts in multiples of ₹100."
        )

    # Work in units of ₹100.

    target = amount_paise // 10000

    # Each tuple stores:
    # (₹500 notes, ₹200 notes, ₹100 notes)

    dp = [None] * (target + 1)

    dp[0] = (0, 0, 0)

    denomination_units = (
        (500, 5),
        (200, 2),
        (100, 1)
    )

    for index, (denomination, unit_value) in enumerate(
        denomination_units
    ):

        available_count = available_notes.get(
            denomination,
            0
        )

        updated_dp = dp.copy()

        for current_amount in range(target + 1):

            current_combination = dp[current_amount]

            if current_combination is None:
                continue

            maximum_count = min(
                available_count,
                (target - current_amount) // unit_value
            )

            for count in range(1, maximum_count + 1):

                new_amount = (
                    current_amount + count * unit_value
                )

                combination = list(current_combination)

                combination[index] += count

                combination = tuple(combination)

                existing = updated_dp[new_amount]

                if (
                    existing is None
                    or sum(combination) < sum(existing)
                ):
                    updated_dp[new_amount] = combination

        dp = updated_dp

    result = dp[target]

    if result is None:
        raise AccountError(
            "ATM does not have the required cash combination."
        )

    return {
        500: result[0],
        200: result[1],
        100: result[2]
    }


# ==============================================
# DISPENSE CASH INSIDE AN EXISTING TRANSACTION
# ==============================================

def dispense_cash(connection, amount_paise):

    ensure_inventory_rows(connection)

    inventory_rows = connection.execute(
        """
        SELECT denomination_paise, note_count

        FROM atm_inventory
        """
    ).fetchall()

    available_notes = {}

    for row in inventory_rows:

        denomination = row["denomination_paise"] // 100

        if denomination in CASH_DENOMINATIONS_PAISE:

            available_notes[denomination] = row["note_count"]

    notes_to_dispense = calculate_dispense_notes(
        amount_paise,
        available_notes
    )

    # Deduct the selected notes from physical inventory.

    for denomination, note_count in notes_to_dispense.items():

        if note_count == 0:
            continue

        denomination_paise = (
            CASH_DENOMINATIONS_PAISE[denomination]
        )

        cursor = connection.execute(
            """
            UPDATE atm_inventory

            SET note_count = note_count - ?,
                updated_at = CURRENT_TIMESTAMP

            WHERE denomination_paise = ?
            AND note_count >= ?
            """,
            (
                note_count,
                denomination_paise,
                note_count
            )
        )

        if cursor.rowcount != 1:

            raise AccountError(
                "Unable to dispense ATM cash."
            )

    return notes_to_dispense
