"""
Encryption service for securing email content
"""

import base64
import os
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from typing import Union
import logging

logger = logging.getLogger(__name__)


class EncryptionService:
    """Service for encrypting and decrypting sensitive email data"""
    
    def __init__(self, encryption_key: str = None):
        """
        Initialize encryption service
        
        Args:
            encryption_key: Base64 encoded encryption key, or None to generate
        """
        if encryption_key:
            self.key = encryption_key.encode()
        else:
            # Generate a new key if none provided
            self.key = Fernet.generate_key()
        
        self.fernet = Fernet(self.key)
    
    @classmethod
    def generate_key(cls) -> str:
        """Generate a new encryption key"""
        key = Fernet.generate_key()
        return base64.urlsafe_b64encode(key).decode()
    
    @classmethod
    def derive_key_from_password(cls, password: str, salt: bytes = None) -> str:
        """
        Derive encryption key from password using PBKDF2
        
        Args:
            password: Password to derive key from
            salt: Salt bytes, or None to generate new salt
            
        Returns:
            Base64 encoded key
        """
        if salt is None:
            salt = os.urandom(16)
        
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=100000,
        )
        
        key = base64.urlsafe_b64encode(kdf.derive(password.encode()))
        return key.decode()
    
    def encrypt_text(self, plaintext: str) -> str:
        """
        Encrypt text data
        
        Args:
            plaintext: Text to encrypt
            
        Returns:
            Base64 encoded encrypted text
        """
        try:
            if not plaintext:
                return ""
            
            encrypted_data = self.fernet.encrypt(plaintext.encode())
            return base64.urlsafe_b64encode(encrypted_data).decode()
            
        except Exception as e:
            logger.error(f"Encryption error: {str(e)}")
            raise
    
    def decrypt_text(self, encrypted_text: str) -> str:
        """
        Decrypt text data
        
        Args:
            encrypted_text: Base64 encoded encrypted text
            
        Returns:
            Decrypted plaintext
        """
        try:
            if not encrypted_text:
                return ""
            
            encrypted_data = base64.urlsafe_b64decode(encrypted_text.encode())
            decrypted_data = self.fernet.decrypt(encrypted_data)
            return decrypted_data.decode()
            
        except Exception as e:
            logger.error(f"Decryption error: {str(e)}")
            raise
    
    def encrypt_email_body(self, body: str) -> str:
        """
        Encrypt email body content
        
        Args:
            body: Email body text
            
        Returns:
            Encrypted body text
        """
        return self.encrypt_text(body)
    
    def decrypt_email_body(self, encrypted_body: str) -> str:
        """
        Decrypt email body content
        
        Args:
            encrypted_body: Encrypted email body
            
        Returns:
            Decrypted body text
        """
        return self.decrypt_text(encrypted_body)
    
    def encrypt_sensitive_data(self, data: dict) -> dict:
        """
        Encrypt sensitive fields in a data dictionary
        
        Args:
            data: Dictionary containing sensitive data
            
        Returns:
            Dictionary with encrypted sensitive fields
        """
        sensitive_fields = ['body', 'content', 'message', 'reply_suggestion']
        encrypted_data = data.copy()
        
        for field in sensitive_fields:
            if field in encrypted_data and encrypted_data[field]:
                encrypted_data[field] = self.encrypt_text(str(encrypted_data[field]))
        
        return encrypted_data
    
    def decrypt_sensitive_data(self, encrypted_data: dict) -> dict:
        """
        Decrypt sensitive fields in a data dictionary
        
        Args:
            encrypted_data: Dictionary with encrypted sensitive fields
            
        Returns:
            Dictionary with decrypted sensitive fields
        """
        sensitive_fields = ['body', 'content', 'message', 'reply_suggestion']
        decrypted_data = encrypted_data.copy()
        
        for field in sensitive_fields:
            if field in decrypted_data and decrypted_data[field]:
                try:
                    decrypted_data[field] = self.decrypt_text(str(decrypted_data[field]))
                except Exception as e:
                    logger.warning(f"Failed to decrypt field {field}: {str(e)}")
                    # Keep original value if decryption fails (might not be encrypted)
                    pass
        
        return decrypted_data