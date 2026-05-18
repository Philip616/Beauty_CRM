import pytest
from src.services.visit_service import VisitService
from src.services.patient_service import PatientService
from src.models.visit_record import VisitRecord
from src.models.database import Base, engine, SessionLocal
import datetime

@pytest.fixture(scope="module")
def setup_database():
    from src.models.patient import Patient
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)

@pytest.fixture
def db_session(setup_database):
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@pytest.fixture
def patient_service(db_session):
    return PatientService(db_session)

@pytest.fixture
def visit_service(db_session):
    return VisitService(db_session)

def test_log_visit(visit_service, patient_service):
    patient = patient_service.create_patient(name="Visit Test", phone="123")
    visit = visit_service.log_visit(
        patient_id=patient["id"],
        notes="First consultation"
    )
    assert visit is not None
    assert visit["patient_id"] == patient["id"]
    assert visit["notes"] == "First consultation"

def test_get_visits(visit_service, patient_service):
    patient = patient_service.create_patient(name="Visit Test 2", phone="123")
    visit_service.log_visit(patient_id=patient["id"], notes="Visit 1")
    visit_service.log_visit(patient_id=patient["id"], notes="Visit 2")
    
    visits = visit_service.get_visits_for_patient(patient["id"])
    assert len(visits) == 2
