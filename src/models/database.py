import os
import sys
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

import os
db_path = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', 'beauty_crm.db'))

if "PYTEST_CURRENT_TEST" in os.environ or "pytest" in sys.modules:
    DATABASE_URL = "sqlite:///:memory:"
else:
    DATABASE_URL = os.environ.get("DATABASE_URL", f"sqlite:///{db_path}")

# Ensure parent directory exists (important when DATABASE_URL points to a Docker volume path)
if DATABASE_URL.startswith("sqlite:///"):
    _db_file = DATABASE_URL.replace("sqlite:///", "")
    _db_dir = os.path.dirname(_db_file)
    if _db_dir:
        os.makedirs(_db_dir, exist_ok=True)

# For sqlite, we need connect_args={"check_same_thread": False}
if DATABASE_URL.startswith("sqlite"):
    engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False}, echo=False)
else:
    engine = create_engine(DATABASE_URL, echo=False)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
