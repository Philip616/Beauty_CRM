import pytest
from src.services.patient_service import PatientService
from src.models.patient import Patient
from src.models.database import Base, engine, SessionLocal

@pytest.fixture(scope="module")
def setup_database():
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

def test_create_patient(patient_service):
    patient = patient_service.create_patient(
        name="John Doe",
        phone="1234567890",
        gender="Male",
        age=30,
        address="123 Main St"
    )
    assert patient["name"] == "John Doe"
    assert patient["phone"] == "1234567890"
    assert "id" in patient

def test_get_patient(patient_service):
    created = patient_service.create_patient(name="Jane Doe", phone="0987654321")
    fetched = patient_service.get_patient(created["id"])
    assert fetched is not None
    assert fetched["name"] == "Jane Doe"

def test_update_patient(patient_service):
    created = patient_service.create_patient(name="Alice", phone="111")
    updated = patient_service.update_patient(created["id"], age=25)
    assert updated["age"] == 25
    assert updated["name"] == "Alice"

def test_delete_patient(patient_service):
    created = patient_service.create_patient(name="Bob", phone="222")
    assert patient_service.delete_patient(created["id"]) is True
    assert patient_service.get_patient(created["id"]) is None
