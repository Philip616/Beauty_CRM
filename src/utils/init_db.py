import os
import sys

# Add src to Python path if executed directly
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))

from src.models.database import engine, Base
# Import all models here so metadata is registered before create_all
from src.models.patient import Patient
from src.models.visit_record import VisitRecord
from src.models.appointment import Appointment
from src.models.skin_analysis import SkinAnalysis

def init_db():
    print("Creating database tables...")
    Base.metadata.create_all(bind=engine)
    print("Database tables created successfully.")

if __name__ == "__main__":
    init_db()
