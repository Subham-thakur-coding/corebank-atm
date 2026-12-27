
import hashlib
import hmac
import secrets


# ==========================================
# SECURITY CONFIGURATION
# ==========================================

HASH_ALGORITHM = "sha256"

PBKDF2_ITERATIONS = 600_000

SALT_LENGTH = 16


# ==========================================
# PIN VALIDATION
# ==========================================

def validate_pin(pin):

    if not isinstance(pin, str):
        return False

    if len(pin) != 4:
        return False

    if not pin.isdigit():
        return False

    return True


# ==========================================
# PASSWORD VALIDATION
# ==========================================

def validate_password(password):

    if not isinstance(password, str):
        return False

    if len(password) < 12:
        return False

    if len(password) > 128:
        return False

    return True


# ==========================================
# SECRET HASHING
# ==========================================

def hash_secret(secret):

    salt = secrets.token_bytes(SALT_LENGTH)

    hashed_secret = hashlib.pbkdf2_hmac(
        HASH_ALGORITHM,
        secret.encode("utf-8"),
        salt,
        PBKDF2_ITERATIONS
    )

    return {
        "salt": salt.hex(),
        "hash": hashed_secret.hex()
    }


# ==========================================
# SECRET VERIFICATION
# ==========================================

def verify_secret(secret, salt, stored_hash):

    try:

        salt_bytes = bytes.fromhex(salt)

        stored_hash_bytes = bytes.fromhex(stored_hash)

        if len(salt_bytes) != SALT_LENGTH:
            return False

        if len(stored_hash_bytes) != hashlib.sha256().digest_size:
            return False

        calculated_hash = hashlib.pbkdf2_hmac(
            HASH_ALGORITHM,
            secret.encode("utf-8"),
            salt_bytes,
            PBKDF2_ITERATIONS
        )

        return hmac.compare_digest(
            calculated_hash,
            stored_hash_bytes
        )

    except (TypeError, ValueError, UnicodeError):

        return False


# ==========================================
# ATM PIN HASHING
# ==========================================

def hash_pin(pin):

    if not validate_pin(pin):
        raise ValueError(
            "ATM PIN must contain exactly 4 digits."
        )

    return hash_secret(pin)


# ==========================================
# ATM PIN VERIFICATION
# ==========================================

def verify_pin(pin, salt, stored_hash):

    if not validate_pin(pin):
        return False

    return verify_secret(
        pin,
        salt,
        stored_hash
    )


# ==========================================
# ADMIN PASSWORD HASHING
# ==========================================

def hash_password(password):

    if not validate_password(password):
        raise ValueError(
            "Password must contain 12 to 128 characters."
        )

    return hash_secret(password)


# ==========================================
# ADMIN PASSWORD VERIFICATION
# ==========================================

def verify_password(password, salt, stored_hash):

    if not validate_password(password):
        return False

    return verify_secret(
        password,
        salt,
        stored_hash
    )
