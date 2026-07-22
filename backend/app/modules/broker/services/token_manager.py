"""TokenManager service for securing authentication tokens."""

from __future__ import annotations

import base64
import hashlib
import re

from cryptography.fernet import Fernet, InvalidToken

from backend.app.core.config.environment import Environment
from backend.app.core.config.settings import Settings


def _normalize_fernet_key(raw: str) -> bytes:
    """Return a Fernet-compatible key from a raw secret.

    Accepts:
    - Valid Fernet keys (url-safe base64, 32 bytes)
    - Near-valid keys missing ``=`` padding
    - Arbitrary passphrases (SHA-256 → url-safe base64)
    """
    key = raw.strip().strip('"').strip("'")
    if not key:
        raise ValueError("encryption key is empty")

    # Try direct Fernet key (with optional padding fix for 43-char secrets)
    candidates: list[str] = [key]
    if re.fullmatch(r"[A-Za-z0-9_-]+", key) and len(key) % 4:
        candidates.append(key + ("=" * ((4 - len(key) % 4) % 4)))

    for candidate in candidates:
        try:
            Fernet(candidate.encode("utf-8"))
            return candidate.encode("utf-8")
        except Exception:
            continue

    # Passphrase / hex / any other secret material → deterministic Fernet key
    derived = hashlib.sha256(key.encode("utf-8")).digest()
    return base64.urlsafe_b64encode(derived)


class TokenManager:
    """Manages encryption and decryption of access and refresh tokens."""

    def __init__(self, settings: Settings) -> None:
        key = (settings.encryption_key or "").strip()
        if not key:
            if settings.environment in {Environment.LOCAL, Environment.TEST}:
                key = "smartbuy-local-dev-only-not-for-production"
            else:
                raise ValueError(
                    "SMARTBUY_ENCRYPTION_KEY is required outside local/test environments. "
                    'Generate one with: python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"'
                )

        try:
            fernet_key = _normalize_fernet_key(key)
            self._fernet = Fernet(fernet_key)
        except Exception as exc:
            raise ValueError(
                "SMARTBUY_ENCRYPTION_KEY is invalid. "
                'Generate one with: python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"'
            ) from exc

    def encrypt(self, plain_text: str) -> str:
        """Encrypt plain text token values."""
        if not plain_text:
            return ""
        return self._fernet.encrypt(plain_text.encode("utf-8")).decode("utf-8")

    def decrypt(self, cipher_text: str) -> str:
        """Decrypt ciphertext token values."""
        if not cipher_text:
            return ""
        try:
            return self._fernet.decrypt(cipher_text.encode("utf-8")).decode("utf-8")
        except InvalidToken as exc:
            raise ValueError("Failed to decrypt token — encryption key mismatch") from exc
