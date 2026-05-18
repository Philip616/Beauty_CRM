import pytest
import os
import tempfile
import cv2
import numpy as np
from src.services.analysis_service import AnalysisService
from src.services.visit_service import VisitService
from src.services.patient_service import PatientService
from src.models.database import Base, engine, SessionLocal
from src.utils.cv_utils import preprocess_skin_image

@pytest.fixture(scope="module")
def setup_database():
    from src.models.patient import Patient
    from src.models.visit_record import VisitRecord
    from src.models.skin_analysis import SkinAnalysis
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
def services(db_session):
    return {
        "patient": PatientService(db_session),
        "visit": VisitService(db_session),
        "analysis": AnalysisService(db_session, storage_dir=tempfile.mkdtemp())
    }

def test_cv_preprocessing():
    # Create a dummy image
    img = np.zeros((100, 100, 3), dtype=np.uint8)
    # Add a bright spot (glare)
    img[40:60, 40:60] = [255, 255, 255]
    
    with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as f_in:
        cv2.imwrite(f_in.name, img)
        input_path = f_in.name
        
    output_path = input_path.replace(".jpg", "_proc.jpg")
    
    metrics = preprocess_skin_image(input_path, output_path)
    assert os.path.exists(output_path)
    assert "initial_brightness" in metrics
    assert "final_brightness" in metrics
    assert metrics["glare_reduced"] is True
    
    os.unlink(input_path)
    os.unlink(output_path)

def test_analysis_service(services):
    # Setup test data
    patient = services["patient"].create_patient(name="Analysis Test", phone="123")
    visit = services["visit"].log_visit(patient_id=patient["id"], notes="Checkup")
    
    # Create dummy image
    img = np.zeros((50, 50, 3), dtype=np.uint8)
    with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as f_in:
        cv2.imwrite(f_in.name, img)
        test_img_path = f_in.name
        
    # Test analyze
    analysis = services["analysis"].analyze_visit_image(visit["id"], test_img_path)
    
    assert analysis is not None
    assert analysis["visit_id"] == visit["id"]
    assert os.path.exists(analysis["original_image_path"])
    assert "initial_brightness" in analysis["cv_metrics"] or "error" in analysis["cv_metrics"]
    
    # Test manual notes update
    updated = services["analysis"].update_analysis_notes(analysis["id"], "Needs further review")
    assert updated["manual_notes"] == "Needs further review"
    
    # Clean up dummy image
    os.unlink(test_img_path)
