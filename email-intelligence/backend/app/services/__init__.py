"""
Services for AI Email Intelligence System
"""

from .email_service import EmailService
from .ingestion_service import IngestionService
from .processing_service import ProcessingService
from .digest_service import DigestService
from .encryption_service import EncryptionService

__all__ = [
    "EmailService",
    "IngestionService", 
    "ProcessingService",
    "DigestService",
    "EncryptionService"
]