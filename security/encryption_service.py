import os
import json
import base64
import hashlib
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from flask import current_app

class EncryptionService:
    """Authenticated field-level encryption using AES-256-GCM.
    
    Provides confidentiality, integrity, and authenticity for sensitive student fields.
    Each encryption operation generates a unique cryptographically random 96-bit (12-byte) nonce.
    """

    def __init__(self, key: bytes = None):
        if key is None:
            raw_key = None
            try:
                raw_key = current_app.config.get("FIELD_ENCRYPTION_KEY")
            except Exception:
                raw_key = os.getenv("FIELD_ENCRYPTION_KEY", "dGhpcy1pcy1hLXNlY3VyZS0zMi1ieXRlLWtleS0xMjM0NTY=")
            
            # Derive deterministic 32-byte key using SHA-256
            self.key = hashlib.sha256(raw_key.encode("utf-8")).digest()
        else:
            self.key = hashlib.sha256(key).digest() if len(key) != 32 else key
            
        self.aesgcm = AESGCM(self.key)

    def encrypt_bytes(self, plaintext: bytes, associated_data: bytes = None) -> str:
        """Encrypts bytes using AES-256-GCM with a unique 12-byte random nonce."""
        if not plaintext:
            return ""
        nonce = os.urandom(12)  # 96-bit IV recommended by NIST for GCM
        ciphertext = self.aesgcm.encrypt(nonce, plaintext, associated_data)
        # Prepend nonce to ciphertext and base64 encode
        combined = nonce + ciphertext
        return base64.urlsafe_b64encode(combined).decode("utf-8")

    def decrypt_bytes(self, encrypted_b64: str, associated_data: bytes = None) -> bytes:
        """Decrypts base64 encoded ciphertext using AES-256-GCM."""
        if not encrypted_b64:
            return b""
        try:
            combined = base64.urlsafe_b64decode(encrypted_b64.encode("utf-8"))
            if len(combined) < 28:  # 12 bytes nonce + 16 bytes auth tag minimum
                raise ValueError("Ciphertext payload too short")
            nonce = combined[:12]
            ciphertext = combined[12:]
            return self.aesgcm.decrypt(nonce, ciphertext, associated_data)
        except Exception as e:
            raise ValueError(f"Decryption failed or payload tampered: {str(e)}")

    def encrypt_text(self, text: str) -> str:
        """Encrypts a plaintext string and returns a URL-safe base64 string."""
        if text is None:
            return None
        return self.encrypt_bytes(text.encode("utf-8"))

    def decrypt_text(self, encrypted_b64: str) -> str:
        """Decrypts a base64 ciphertext and returns the original plaintext string."""
        if encrypted_b64 is None or encrypted_b64 == "":
            return ""
        decrypted_bytes = self.decrypt_bytes(encrypted_b64)
        return decrypted_bytes.decode("utf-8")

    def encrypt_dict(self, data: dict) -> str:
        """Serializes a dictionary to JSON and encrypts it."""
        if data is None:
            return None
        json_str = json.dumps(data)
        return self.encrypt_text(json_str)

    def decrypt_dict(self, encrypted_b64: str) -> dict:
        """Decrypts and deserializes a JSON dictionary."""
        if not encrypted_b64:
            return {}
        text = self.decrypt_text(encrypted_b64)
        return json.loads(text) if text else {}
