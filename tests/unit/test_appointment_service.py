import pytest
import datetime
from src.services.appointment_service import AppointmentService
from src.services.patient_service import PatientService
from src.models.database import Base, engine, SessionLocal

@pytest.fixture(scope="module")
def setup_database():
    from src.models.patient import Patient
    from src.models.appointment import Appointment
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
def appointment_service(db_session):
    return AppointmentService(db_session)

def test_schedule_and_get_daily_appointments(appointment_service, patient_service):
    # 1. Create a patient
    patient = patient_service.create_patient(name="Calendar Test", phone="123")
    
    # 2. Schedule two appointments on the same day, one on another day
    today = datetime.datetime.now().replace(microsecond=0)
    tomorrow = today + datetime.timedelta(days=1)
    
    apt1 = appointment_service.schedule_appointment(
        patient_id=patient["id"],
        appointment_time=today,
        notes="First apt"
    )
    
    apt2 = appointment_service.schedule_appointment(
        patient_id=patient["id"],
        appointment_time=today + datetime.timedelta(hours=1),
        notes="Second apt"
    )
    
    apt3 = appointment_service.schedule_appointment(
        patient_id=patient["id"],
        appointment_time=tomorrow,
        notes="Tomorrow apt"
    )
    
    assert apt1 is not None
    assert apt2 is not None
    assert apt3 is not None
    
    # 3. Get daily appointments for today
    today_str = today.strftime("%Y-%m-%d")
    daily_apts = appointment_service.get_daily_appointments(today_str)
    
    assert len(daily_apts) == 2
    assert daily_apts[0]["id"] == apt1["id"]
    assert daily_apts[0]["patient_name"] == "Calendar Test"
    
    # 4. Update status
    updated = appointment_service.update_status(apt1["id"], "Completed")
    assert updated["status"] == "Completed"
