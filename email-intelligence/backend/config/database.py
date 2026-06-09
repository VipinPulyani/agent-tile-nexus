"""
Database configuration and connection setup
"""

import os
from sqlalchemy import create_engine, MetaData
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
import asyncpg
from databases import Database
from typing import AsyncGenerator

# Database URL from environment variable
DATABASE_URL = os.getenv(
    "DATABASE_URL", 
    "postgresql://postgres:password@localhost:5432/email_intelligence"
)

# For SQLite fallback (local development)
SQLITE_URL = "sqlite:///./email_intelligence.db"

# Use PostgreSQL by default, fallback to SQLite for local development
if DATABASE_URL.startswith("postgresql://"):
    engine = create_engine(DATABASE_URL)
    database = Database(DATABASE_URL)
else:
    # SQLite configuration for local development
    engine = create_engine(
        SQLITE_URL,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    database = Database(SQLITE_URL)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

metadata = MetaData()


async def get_database() -> Database:
    """Get database connection"""
    return database


async def get_db_session():
    """Get database session for dependency injection"""
    async with database.transaction():
        yield database


def create_tables():
    """Create all database tables"""
    Base.metadata.create_all(bind=engine)


async def connect_db():
    """Connect to database"""
    await database.connect()


async def disconnect_db():
    """Disconnect from database"""
    await database.disconnect()