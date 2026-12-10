"""Kriptografi yardımcıları (NFR-03, ARCHITECTURE §7).

- Parola: bcrypt, maliyet 12. bcrypt yalnızca ilk 72 baytı kullandığından 72 bayttan
  uzun parolalar (ör. 64 karakterlik Türkçe parola, BR-11) önce SHA-256 + base64 ile
  44 bayta indirilir; böylece parolanın tamamı karşılaştırılır (DECISIONS K-14).
- Belirteç şifreleme: AES-256-GCM, her şifrelemede rastgele 12 baytlık nonce.
  Çıktı biçimi `v1:<base64url(nonce + şifreli metin + etiket)>`; sürüm öneki ileride
  anahtar döndürmeye izin verir.
- Oturum belirteci: rastgele 32 bayt; istemciye düz verilir, DB'de SHA-256 özeti saklanır.
"""

import base64
import binascii
import hashlib
import os
import secrets
from typing import TYPE_CHECKING

import bcrypt
from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

if TYPE_CHECKING:
    from app.config import Settings

BCRYPT_COST = 12
BCRYPT_MAX_BYTES = 72
NONCE_BYTES = 12
KEY_BYTES = 32
_CIPHER_VERSION = "v1"


# --- Parola ---------------------------------------------------------------


def _password_bytes(password: str) -> bytes:
    raw = password.encode("utf-8")
    if len(raw) <= BCRYPT_MAX_BYTES:
        return raw
    return base64.b64encode(hashlib.sha256(raw).digest())


def hash_password(password: str, rounds: int = BCRYPT_COST) -> str:
    return bcrypt.hashpw(_password_bytes(password), bcrypt.gensalt(rounds)).decode("ascii")


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(_password_bytes(password), password_hash.encode("ascii"))
    except ValueError:
        return False


# --- Belirteç şifreleme ---------------------------------------------------


class DecryptionError(Exception):
    """Şifreli metin çözülemedi (yanlış anahtar, bozulmuş veya geçersiz veri)."""


class TokenCipher:
    def __init__(self, key: bytes) -> None:
        if len(key) != KEY_BYTES:
            raise ValueError(f"Şifreleme anahtarı tam {KEY_BYTES} bayt olmalı (AES-256).")
        self._aead = AESGCM(key)

    @classmethod
    def from_settings(cls, settings: "Settings") -> "TokenCipher":
        return cls(settings.encryption_key_bytes)

    def encrypt(self, plaintext: str) -> str:
        nonce = os.urandom(NONCE_BYTES)
        sealed = self._aead.encrypt(nonce, plaintext.encode("utf-8"), None)
        body = base64.urlsafe_b64encode(nonce + sealed).decode("ascii")
        return f"{_CIPHER_VERSION}:{body}"

    def decrypt(self, token: str) -> str:
        version, _, body = token.partition(":")
        if version != _CIPHER_VERSION or not body:
            raise DecryptionError("Desteklenmeyen şifreli metin biçimi.")
        try:
            raw = base64.urlsafe_b64decode(body.encode("ascii"))
        except (binascii.Error, ValueError):
            raise DecryptionError("Şifreli metin çözülemedi.") from None
        if len(raw) <= NONCE_BYTES:
            raise DecryptionError("Şifreli metin çok kısa.")
        try:
            plain = self._aead.decrypt(raw[:NONCE_BYTES], raw[NONCE_BYTES:], None)
        except InvalidTag:
            raise DecryptionError("Şifreli metin doğrulanamadı.") from None
        return plain.decode("utf-8")


# --- Oturum belirteci -----------------------------------------------------


def new_session_token() -> str:
    return secrets.token_urlsafe(32)


def hash_session_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()
