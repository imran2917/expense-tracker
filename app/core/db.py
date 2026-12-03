import os
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

# Load environment variables from .env
load_dotenv()

# Get PostgreSQL connection URL
DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    raise ValueError("DATABASE_URL is not configured")

# Create database engine
engine = create_engine(DATABASE_URL)

# Create database sessions
LocalSession = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)

def get_db():
    db = LocalSession()
    try:
        yield db
    finally:
        db.close()

# Base class for SQLAlchemy models
BASE = declarative_base()