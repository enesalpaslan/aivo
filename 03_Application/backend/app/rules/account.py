"""Hesap kuralları (saf fonksiyonlar): e-posta biçimi (FR-01a), parola gücü (BR-11)."""

import re

EMAIL_MAX_LENGTH = 254
PASSWORD_MIN_LENGTH = 8
PASSWORD_MAX_LENGTH = 64

# yerel@alan.uzantı — boşluk ve ikinci @ yok; alan en az bir nokta içerir ve
# noktayla başlamaz (SRS FR-01a).
_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s.][^@\s]*\.[^@\s.]+$")


def normalize_email(email: str) -> str:
    """Büyük/küçük harf duyarsız benzersizlik için saklanan biçim (FR-01a)."""
    return email.strip().lower()


def is_valid_email(email: str) -> bool:
    return len(email) <= EMAIL_MAX_LENGTH and _EMAIL_RE.match(email) is not None


def is_valid_password(password: str) -> bool:
    """BR-11: 8–64 karakter; en az bir büyük harf, bir küçük harf ve bir rakam."""
    return (
        PASSWORD_MIN_LENGTH <= len(password) <= PASSWORD_MAX_LENGTH
        and any(c.isupper() for c in password)
        and any(c.islower() for c in password)
        and any(c in "0123456789" for c in password)
    )
