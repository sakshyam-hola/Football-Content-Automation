"""
FootyFlow AI - Secure Token Vault (Phase 8 – Stage 1)
AES-256-GCM authenticated encryption for OAuth access and refresh tokens.

Security Architecture:
1. Algorithm: AES-256-GCM (Galois/Counter Mode) via cryptography.hazmat.primitives.ciphers.aead.AESGCM.
2. Key size: 256 bits (32 bytes).
3. Nonce: Cryptographically secure random 12-byte (96-bit) nonce per encryption operation.
4. Payload format: "{key_version}:{nonce_hex}:{ciphertext_with_tag_hex}".
5. Authentication Tag: 128-bit integrity tag automatically verified during decryption.
6. Error handling: Explicit typed exceptions for missing key, invalid key, tampering, and decryption failures.
7. Masking: Safe credential masking for logging and dashboard telemetry without exposing plaintext.
"""

import os
import binascii
import base64
from typing import Optional, Union
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.exceptions import InvalidTag


# --------------------------------------------------------------------------
# Exceptions
# --------------------------------------------------------------------------

class TokenVaultError(Exception):
    """Base exception for all token vault operations."""
    pass


class MissingKeyError(TokenVaultError):
    """Raised when an encryption key is required but not configured."""
    pass


class InvalidKeyError(TokenVaultError):
    """Raised when an encryption key format or length is invalid."""
    pass


class DecryptionError(TokenVaultError):
    """Raised when ciphertext cannot be decrypted or parsed."""
    pass


class TamperingError(DecryptionError):
    """Raised when authentication tag verification fails, indicating tampering or data corruption."""
    pass


# --------------------------------------------------------------------------
# Token Vault
# --------------------------------------------------------------------------

class TokenVault:
    """
    AES-256-GCM Token Encryption and Verification Vault.
    Provides authenticated symmetric encryption with key versioning and nonce isolation.
    """

    def __init__(
        self,
        key: Optional[Union[str, bytes]] = None,
        key_version: str = "v1",
    ):
        self.key_version = key_version
        self._key: Optional[bytes] = None

        if key is not None:
            self._key = self._resolve_key(key)

    @staticmethod
    def generate_key() -> str:
        """Generates a secure random 256-bit encryption key formatted as a 64-character hex string."""
        return AESGCM.generate_key(bit_length=256).hex()

    def _resolve_key(self, raw_key: Union[str, bytes]) -> bytes:
        """
        Parses and validates a 256-bit encryption key.
        Accepts:
        - 32 raw bytes
        - 64-character hexadecimal string
        - 44-character standard or URL-safe base64 string
        """
        if not raw_key:
            raise MissingKeyError("Token encryption key cannot be empty.")

        if isinstance(raw_key, bytes):
            key_bytes = raw_key
        elif isinstance(raw_key, str):
            clean_str = raw_key.strip()
            # Try 64-character hex string
            if len(clean_str) == 64:
                try:
                    key_bytes = bytes.fromhex(clean_str)
                except ValueError as err:
                    raise InvalidKeyError(f"Failed to parse hex encryption key: {err}")
            else:
                # Try Base64 decoding
                try:
                    key_bytes = base64.b64decode(clean_str)
                except Exception:
                    # Fallback try urlsafe base64
                    try:
                        key_bytes = base64.urlsafe_b64decode(clean_str)
                    except Exception as err:
                        raise InvalidKeyError(f"Could not parse encryption key format: {err}")
        else:
            raise InvalidKeyError(f"Unsupported key type: {type(raw_key).__name__}")

        if len(key_bytes) != 32:
            raise InvalidKeyError(
                f"Encryption key must be exactly 256 bits (32 bytes). Got {len(key_bytes)} bytes."
            )

        return key_bytes

    def _get_active_key(self) -> bytes:
        """Retrieves active key, attempting lazy load from settings if not explicitly passed."""
        if self._key is not None:
            return self._key

        # Lazy lookup from config
        try:
            from backend.config import settings
            configured_key = getattr(settings, "PUBLISHING_TOKEN_ENCRYPTION_KEY", None)
        except ImportError:
            configured_key = None

        if configured_key:
            self._key = self._resolve_key(configured_key)
            return self._key

        raise MissingKeyError(
            "PUBLISHING_TOKEN_ENCRYPTION_KEY is not configured. "
            "Please configure a 256-bit hex or base64 key in settings or environment."
        )

    def encrypt(
        self,
        plaintext: str,
        associated_data: Optional[bytes] = None,
    ) -> str:
        """
        Encrypts a plaintext token string with AES-256-GCM.
        Generates a unique random 12-byte nonce for each call.
        Returns serialized format: '{version}:{nonce_hex}:{ciphertext_with_tag_hex}'.
        """
        if not isinstance(plaintext, str):
            raise ValueError("Plaintext token must be a string.")

        if not plaintext:
            raise ValueError("Plaintext token cannot be empty.")

        key = self._get_active_key()
        aesgcm = AESGCM(key)

        # 96-bit (12-byte) cryptographically secure random nonce
        nonce = os.urandom(12)
        data = plaintext.encode("utf-8")

        # AESGCM.encrypt appends the 16-byte authentication tag to the ciphertext
        ciphertext_with_tag = aesgcm.encrypt(nonce, data, associated_data)

        nonce_hex = nonce.hex()
        cipher_hex = ciphertext_with_tag.hex()

        return f"{self.key_version}:{nonce_hex}:{cipher_hex}"

    def decrypt(
        self,
        payload: str,
        associated_data: Optional[bytes] = None,
    ) -> str:
        """
        Decrypts and authenticates an AES-256-GCM encrypted payload.
        Verifies the embedded authentication tag.
        Raises TamperingError if authentication fails or ciphertext is modified.
        Raises DecryptionError if format is invalid.
        """
        if not payload or not isinstance(payload, str):
            raise DecryptionError("Ciphertext payload must be a non-empty string.")

        parts = payload.split(":")
        if len(parts) != 3:
            raise DecryptionError(
                f"Invalid encrypted token format. Expected 'version:nonce:ciphertext', got {len(parts)} parts."
            )

        version, nonce_hex, cipher_hex = parts

        try:
            nonce = bytes.fromhex(nonce_hex)
            ciphertext_with_tag = bytes.fromhex(cipher_hex)
        except (ValueError, binascii.Error) as hex_err:
            raise DecryptionError(f"Failed to decode hex payload: {hex_err}")

        if len(nonce) != 12:
            raise DecryptionError(f"Invalid nonce length: expected 12 bytes, got {len(nonce)}.")

        key = self._get_active_key()
        aesgcm = AESGCM(key)

        try:
            plaintext_bytes = aesgcm.decrypt(nonce, ciphertext_with_tag, associated_data)
            return plaintext_bytes.decode("utf-8")
        except InvalidTag:
            raise TamperingError(
                "Decryption failed: authentication tag verification failed. "
                "Ciphertext may have been tampered with, corrupted, or encrypted with a different key."
            )
        except Exception as exc:
            raise DecryptionError(f"Decryption failed: {exc}")

    @staticmethod
    def mask_token(token: Optional[str]) -> str:
        """
        Safely masks a token for safe inclusion in logs, dashboard summaries, and audit records.
        Never returns full credentials.
        """
        if not token:
            return ""

        clean = token.strip()
        if len(clean) <= 8:
            return "****"

        # Show first 4 and last 4 characters
        return f"{clean[:4]}...{clean[-4:]}"


# Default singleton instance
token_vault = TokenVault()
