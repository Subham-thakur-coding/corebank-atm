
class ATMError(Exception):
    """Base exception for CoreBank ATM."""


class ValidationError(ATMError):
    """Raised when input validation fails."""


class AuthenticationError(ATMError):
    """Raised when authentication fails."""


class CardBlockedError(AuthenticationError):
    """Raised when an ATM card is blocked."""


class AccountError(ATMError):
    """Raised when an account operation is invalid."""


class NotFoundError(ATMError):
    """Raised when a requested record does not exist."""


class DatabaseError(ATMError):
    """Raised when a database operation fails."""
