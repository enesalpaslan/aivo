"""T1.6 — Kriptografi yardımcıları (NFR-03a, NFR-03b)."""

import base64
import os

import pytest

from app.security import (
    BCRYPT_COST,
    DecryptionError,
    TokenCipher,
    hash_password,
    hash_session_token,
    new_session_token,
    verify_password,
)

KEY = bytes(range(32))
OTHER_KEY = bytes(range(1, 33))

# Hızlı testler için düşük maliyet; maliyet 12'nin kullanıldığı ayrıca doğrulanır.
FAST = 4


# --- Parola (NFR-03a) ----------------------------------------------------


@pytest.mark.req("NFR-03")
def test_default_cost_is_12() -> None:
    assert BCRYPT_COST == 12
    assert hash_password("Parola123").startswith("$2b$12$")


@pytest.mark.req("NFR-03")
def test_password_round_trip() -> None:
    h = hash_password("Parola123", rounds=FAST)
    assert verify_password("Parola123", h)
    assert not verify_password("parola123", h)
    assert not verify_password("Parola1234", h)
    assert "Parola123" not in h


@pytest.mark.req("NFR-03")
def test_same_password_gets_different_salt() -> None:
    assert hash_password("Parola123", rounds=FAST) != hash_password("Parola123", rounds=FAST)


@pytest.mark.req("NFR-03", "BR-11")
def test_turkish_password_over_72_bytes_is_fully_compared() -> None:
    long_pw = "Ğ1a" + "ş" * 61  # 64 karakter, 72 bayttan uzun (BR-11 üst sınırı)
    assert len(long_pw) == 64
    assert len(long_pw.encode()) > 72
    h = hash_password(long_pw, rounds=FAST)
    assert verify_password(long_pw, h)
    # 72. bayttan sonra farklılaşan parola kabul edilmemeli (bcrypt kesmesi yok)
    assert not verify_password(long_pw[:-1] + "ç", h)


@pytest.mark.req("NFR-03")
def test_password_at_exactly_72_bytes() -> None:
    pw = "A1" + "a" * 70
    assert len(pw.encode()) == 72
    assert verify_password(pw, hash_password(pw, rounds=FAST))


@pytest.mark.req("NFR-03")
@pytest.mark.parametrize("bad_hash", ["", "duz-metin", "$2b$12$kisa"])
def test_verify_with_malformed_hash_is_false(bad_hash: str) -> None:
    assert verify_password("Parola123", bad_hash) is False


# --- Belirteç şifreleme (NFR-03b) ----------------------------------------


@pytest.mark.req("NFR-03")
def test_token_round_trip() -> None:
    cipher = TokenCipher(KEY)
    secret = "ya29.platform-erisim-belirteci-ğüşiöç"
    encrypted = cipher.encrypt(secret)
    assert secret not in encrypted
    assert encrypted.startswith("v1:")
    assert cipher.decrypt(encrypted) == secret


@pytest.mark.req("NFR-03")
def test_same_plaintext_gives_different_ciphertext() -> None:
    cipher = TokenCipher(KEY)
    assert cipher.encrypt("ayni-belirtec") != cipher.encrypt("ayni-belirtec")


@pytest.mark.req("NFR-03")
def test_wrong_key_cannot_decrypt() -> None:
    encrypted = TokenCipher(KEY).encrypt("gizli")
    with pytest.raises(DecryptionError):
        TokenCipher(OTHER_KEY).decrypt(encrypted)


@pytest.mark.req("NFR-03")
def test_tampered_ciphertext_is_rejected() -> None:
    cipher = TokenCipher(KEY)
    prefix, body = cipher.encrypt("gizli").split(":", 1)
    raw = bytearray(base64.urlsafe_b64decode(body))
    raw[-1] ^= 0x01
    with pytest.raises(DecryptionError):
        cipher.decrypt(f"{prefix}:{base64.urlsafe_b64encode(bytes(raw)).decode()}")


@pytest.mark.req("NFR-03")
@pytest.mark.parametrize(
    "bad", ["", "v1:", "v2:AAAA", "v1:@@@", "v1:AAAAA", "v1:" + "A" * 8, "duz-metin"]
)
def test_malformed_ciphertext_is_rejected(bad: str) -> None:
    with pytest.raises(DecryptionError):
        TokenCipher(KEY).decrypt(bad)


@pytest.mark.req("NFR-03")
@pytest.mark.parametrize("size", [0, 16, 31, 33, 64])
def test_cipher_requires_256_bit_key(size: int) -> None:
    with pytest.raises(ValueError, match="32 bayt"):
        TokenCipher(os.urandom(size))


@pytest.mark.req("NFR-03")
def test_cipher_from_settings_key(settings: object) -> None:
    cipher = TokenCipher.from_settings(settings)  # type: ignore[arg-type]
    assert cipher.decrypt(cipher.encrypt("x")) == "x"


@pytest.mark.req("NFR-03")
def test_empty_string_round_trip() -> None:
    cipher = TokenCipher(KEY)
    assert cipher.decrypt(cipher.encrypt("")) == ""


# --- Oturum belirteci (ARCHITECTURE §7) ----------------------------------


@pytest.mark.req("NFR-03")
def test_session_tokens_are_random_and_long() -> None:
    tokens = {new_session_token() for _ in range(50)}
    assert len(tokens) == 50
    assert all(len(base64.urlsafe_b64decode(t + "==")) >= 32 for t in tokens)


@pytest.mark.req("NFR-03")
def test_session_token_hash_is_stable_sha256_hex() -> None:
    t = new_session_token()
    h = hash_session_token(t)
    assert h == hash_session_token(t)
    assert len(h) == 64
    assert t not in h
    assert hash_session_token(new_session_token()) != h
