
import unittest

from core.security import (
    validate_pin,
    validate_password,
    hash_pin,
    verify_pin,
    hash_password,
    verify_password
)


class SecurityTests(unittest.TestCase):

    # ======================================
    # PIN VALIDATION
    # ======================================

    def test_valid_pin(self):

        self.assertTrue(
            validate_pin("1234")
        )

    def test_invalid_pin(self):

        self.assertFalse(
            validate_pin("123")
        )

        self.assertFalse(
            validate_pin("12345")
        )

        self.assertFalse(
            validate_pin("12AB")
        )

    # ======================================
    # PIN HASHING
    # ======================================

    def test_pin_hashing(self):

        credentials = hash_pin("1234")

        self.assertTrue(
            verify_pin(
                "1234",
                credentials["salt"],
                credentials["hash"]
            )
        )

    def test_wrong_pin(self):

        credentials = hash_pin("1234")

        self.assertFalse(
            verify_pin(
                "5678",
                credentials["salt"],
                credentials["hash"]
            )
        )

    def test_random_salts(self):

        first = hash_pin("1234")

        second = hash_pin("1234")

        self.assertNotEqual(
            first["salt"],
            second["salt"]
        )

        self.assertNotEqual(
            first["hash"],
            second["hash"]
        )

    # ======================================
    # PASSWORD VALIDATION
    # ======================================

    def test_valid_password(self):

        self.assertTrue(
            validate_password("CoreBank@2026!")
        )

    def test_invalid_password(self):

        self.assertFalse(
            validate_password("12345")
        )

    # ======================================
    # PASSWORD HASHING
    # ======================================

    def test_password_hashing(self):

        credentials = hash_password(
            "CoreBank@2026!"
        )

        self.assertTrue(
            verify_password(
                "CoreBank@2026!",
                credentials["salt"],
                credentials["hash"]
            )
        )

    def test_wrong_password(self):

        credentials = hash_password(
            "CoreBank@2026!"
        )

        self.assertFalse(
            verify_password(
                "WrongPassword@123",
                credentials["salt"],
                credentials["hash"]
            )
        )


if __name__ == "__main__":

    unittest.main()
