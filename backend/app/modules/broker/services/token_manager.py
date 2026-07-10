"""TokenManager service for securing authentication tokens."""

import base64
import hashlib
from cryptography.fernet import Fernet
from backend.app.core.config.settings import Settings


class TokenManager:
    """Manages encryption and decryption of access and refresh tokens."""

    def __init__(self, settings: Settings) -> None:
        key = settings.encryption_key
        if not key:
            # Fallback key derivation from client secret to prevent developer bootstrap failures
            secret = settings.upstox_client_secret or "smartbuy_fallback_developer_encryption_secret"
            derived = hashlib.sha256(secret.encode("utf-8")).digest()
            key = base64.urlsafe_b64encode(derived).decode("utf-8")
        
        # Fernet requires a base64-encoded 32-byte key
        try:
            self._fernet = Fernet(key.encode("utf-8"))
        except Exception:
            # If the user passed an invalid key, derive a valid key from it
            derived = hashlib.sha256(key.encode("utf-8")).digest()
            valid_key = base64.urlsafe_b64encode(derived).decode("utf-8")
            self._fernet = Fernet(valid_key.encode("utf-8"))

    def encrypt(self, plain_text: str) -> str:
        """Encrypt plain text token values."""
        if not plain_text:
            return ""
        return self._fernet.encrypt(plain_text.encode("utf-8")).decode("utf-8")

    def decrypt(self, cipher_text: str) -> str:
        """Decrypt ciphertext token values."""
        if not cipher_text:
            return ""
        return self._fernet.decrypt(cipher_text.encode("utf-8")).decode("utf-8")
