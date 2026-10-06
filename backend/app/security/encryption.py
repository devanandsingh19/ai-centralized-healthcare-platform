"""
Field-Level Data Encryption & Privacy Protection Subsystem (HIPAA / HITECH Compliance).

Provides:
- AES-128-CBC + HMAC-SHA256 Authenticated Encryption via Fernet
- Blind indexing (HMAC-SHA256) for searching encrypted PHI/PII fields
- PII/PHI masking utilities for privacy-safe display (SSN, National ID, Phone, Email)
- SQLAlchemy TypeDecorator `EncryptedString` for transparent database column encryption
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import logging
import re
from functools import lru_cache
from typing import Any, Optional

from cryptography.fernet import Fernet, InvalidToken
from sqlalchemy.types import String, Text, TypeDecorator

from app.config import get_settings

logger = logging.getLogger("app.security.encryption")

ENCRYPTION_PREFIX = "enc:"


class DataEncryptionService:
    """
    Cryptographic service for encrypting and decrypting sensitive healthcare data (PHI/PII).

    Implements HIPAA-compliant AES authenticated encryption with tamper detection.
    """

    def __init__(self, key: Optional[str] = None):
        self._fernet_key = self._derive_fernet_key(key)
        self._fernet = Fernet(self._fernet_key)

    @staticmethod
    def _derive_fernet_key(key: Optional[str] = None) -> bytes:
        """
        Derive a valid 32-byte URL-safe base64-encoded Fernet key.

        Uses explicit key if valid base64 Fernet key, otherwise hashes via SHA-256.
        """
        raw_key = key
        if not raw_key:
            settings = get_settings()
            raw_key = settings.data_encryption_key or settings.jwt_secret_key

        try:
            # If already a valid 32-byte urlsafe base64 key
            decoded = base64.urlsafe_b64decode(raw_key.encode("utf-8"))
            if len(decoded) == 32:
                return raw_key.encode("utf-8")
        except Exception:
            pass

        # Derive 32-byte key via SHA-256 digest
        digest = hashlib.sha256(raw_key.encode("utf-8")).digest()
        return base64.urlsafe_b64encode(digest)

    def encrypt(self, plaintext: Optional[str]) -> Optional[str]:
        """
        Encrypt plaintext string to authenticated ciphertext.

        Returns ciphertext prefixed with `enc:`. Returns None if plaintext is None.
        """
        if plaintext is None:
            return None
        if not plaintext:
            return ""

        # Avoid double encryption
        if plaintext.startswith(ENCRYPTION_PREFIX):
            return plaintext

        encrypted_bytes = self._fernet.encrypt(plaintext.encode("utf-8"))
        return f"{ENCRYPTION_PREFIX}{encrypted_bytes.decode('utf-8')}"

    def decrypt(self, ciphertext: Optional[str]) -> Optional[str]:
        """
        Decrypt ciphertext string back to plaintext.

        Gracefully handles unencrypted legacy values by returning original text.
        """
        if ciphertext is None:
            return None
        if not ciphertext:
            return ""

        if not ciphertext.startswith(ENCRYPTION_PREFIX):
            return ciphertext

        token = ciphertext[len(ENCRYPTION_PREFIX):]
        try:
            decrypted_bytes = self._fernet.decrypt(token.encode("utf-8"))
            return decrypted_bytes.decode("utf-8")
        except (InvalidToken, Exception) as exc:
            logger.warning("Decryption failed for ciphertext token: %s", exc)
            return ciphertext

    def generate_blind_index(self, value: Optional[str]) -> Optional[str]:
        """
        Generate a deterministic HMAC-SHA256 blind index for searching encrypted fields.

        Enables exact lookup in database without revealing plaintext in database indexes.
        """
        if not value:
            return None
        normalized = value.strip().upper()
        return hmac.new(self._fernet_key, normalized.encode("utf-8"), hashlib.sha256).hexdigest()

    @staticmethod
    def mask_sensitive(
        value: Optional[str],
        visible_suffix_chars: int = 4,
        mask_char: str = "*",
    ) -> Optional[str]:
        """
        Mask sensitive data for display (HIPAA Minimum Necessary standard).

        Example:
            "123-45-6789" -> "***-**-6789"
            "US987654321" -> "******4321"
        """
        if not value:
            return value

        cleaned = value.strip()
        length = len(cleaned)

        if length <= visible_suffix_chars:
            return mask_char * length

        # If it looks like SSN format (XXX-XX-XXXX)
        if len(cleaned) == 11 and cleaned[3] == "-" and cleaned[6] == "-":
            return f"***-**-{cleaned[7:]}"

        masked_part = mask_char * (length - visible_suffix_chars)
        visible_part = cleaned[-visible_suffix_chars:]
        return f"{masked_part}{visible_part}"

    @staticmethod
    def mask_email(email: Optional[str]) -> Optional[str]:
        """
        Mask email address for privacy-compliant display (HIPAA Minimum Necessary standard).

        Example:
            "john.doe@hospital.org" -> "j***e@hospital.org"
            "a@b.com" -> "*@b.com"
        """
        if not email or "@" not in email:
            return email
        name, domain = email.split("@", 1)
        if len(name) <= 2:
            masked_name = f"{name[0]}*" if name else "*"
        else:
            masked_name = f"{name[0]}{'*' * (len(name) - 2)}{name[-1]}"
        return f"{masked_name}@{domain}"

    @staticmethod
    def mask_phone(phone: Optional[str]) -> Optional[str]:
        """
        Mask phone number for privacy-compliant display (HIPAA Minimum Necessary standard).

        Example:
            "+1-555-123-4567" -> "******4567"
        """
        if not phone:
            return phone
        digits = re.sub(r"\D", "", phone)
        if len(digits) <= 4:
            return "*" * len(digits)
        return f"{'*' * (len(digits) - 4)}{digits[-4:]}"


@lru_cache
def get_encryption_service() -> DataEncryptionService:
    """Return singleton DataEncryptionService instance."""
    return DataEncryptionService()


class EncryptedString(TypeDecorator):
    """
    SQLAlchemy column type for transparent field-level encryption at rest.

    Encrypts value when saving to database (process_bind_param) and
    decrypts value when reading from database (process_result_value).
    """

    impl = Text
    cache_ok = True

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__()

    def process_bind_param(self, value: Optional[str], dialect: Any) -> Optional[str]:
        if value is None:
            return None
        service = get_encryption_service()
        return service.encrypt(value)

    def process_result_value(self, value: Optional[str], dialect: Any) -> Optional[str]:
        if value is None:
            return None
        service = get_encryption_service()
        return service.decrypt(value)
