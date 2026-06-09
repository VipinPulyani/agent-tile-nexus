"""
Application settings and configuration
"""

import os
from typing import List
from pydantic import BaseSettings, EmailStr


class Settings(BaseSettings):
    # App settings
    app_name: str = "AI Email Intelligence System"
    version: str = "1.0.0"
    debug: bool = False
    
    # Security
    secret_key: str = os.getenv("SECRET_KEY", "your-super-secret-key-change-this")
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    
    # Database
    database_url: str = os.getenv(
        "DATABASE_URL", 
        "postgresql://postgres:password@localhost:5432/email_intelligence"
    )
    
    # Email settings
    imap_server: str = os.getenv("IMAP_SERVER", "imap.gmail.com")
    imap_port: int = int(os.getenv("IMAP_PORT", "993"))
    smtp_server: str = os.getenv("SMTP_SERVER", "smtp.gmail.com")
    smtp_port: int = int(os.getenv("SMTP_PORT", "587"))
    
    # AI/LLM settings
    ollama_base_url: str = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
    llm_model: str = os.getenv("LLM_MODEL", "mistral:instruct")
    max_tokens: int = int(os.getenv("MAX_TOKENS", "1000"))
    temperature: float = float(os.getenv("TEMPERATURE", "0.1"))
    
    # Encryption
    encryption_key: str = os.getenv("ENCRYPTION_KEY", "")  # Should be 32 bytes base64 encoded
    
    # CORS
    allowed_origins: List[str] = [
        "http://localhost:3000",
        "http://localhost:5173",
        "http://localhost:8080"
    ]
    
    # Scheduler settings
    digest_generation_time: str = "08:00"  # Daily digest generation time
    email_fetch_interval: int = 300  # Fetch emails every 5 minutes
    
    # Processing limits
    max_emails_per_batch: int = 50
    max_summary_length: int = 200
    max_reply_length: int = 500
    
    class Config:
        env_file = ".env"


settings = Settings()