from typing import Dict, List, Optional
from sqlalchemy.orm import Session
from src.models.patient import Patient

class PatientService:
    def __init__(self, db: Session):
        self.db = db

    def create_patient(self, name: str, phone: str, gender: Optional[str] = None, age: Optional[int] = None, address: Optional[str] = None) -> Dict:
        patient = Patient(
            name=name,
            phone=phone,
            gender=gender,
            age=age,
            address=address
        )
        self.db.add(patient)
        self.db.commit()
        self.db.refresh(patient)
        return self._to_dict(patient)

    def get_patient(self, patient_id: str) -> Optional[Dict]:
        import uuid
        try:
            uid = uuid.UUID(patient_id)
        except ValueError:
            return None
        patient = self.db.query(Patient).filter(Patient.id == uid).first()
        return self._to_dict(patient) if patient else None

    def list_patients(self, limit: int = 50, offset: int = 0) -> List[Dict]:
        patients = self.db.query(Patient).order_by(Patient.created_at.desc()).offset(offset).limit(limit).all()
        return [self._to_dict(p) for p in patients]

    def update_patient(self, patient_id: str, **kwargs) -> Optional[Dict]:
        import uuid
        try:
            uid = uuid.UUID(patient_id)
        except ValueError:
            return None
        patient = self.db.query(Patient).filter(Patient.id == uid).first()
        if not patient:
            return None
        
        for key, value in kwargs.items():
            if hasattr(patient, key) and value is not None:
                setattr(patient, key, value)
                
        self.db.commit()
        self.db.refresh(patient)
        return self._to_dict(patient)

    def delete_patient(self, patient_id: str) -> bool:
        import uuid
        try:
            uid = uuid.UUID(patient_id)
        except ValueError:
            return False
        patient = self.db.query(Patient).filter(Patient.id == uid).first()
        if patient:
            self.db.delete(patient)
            self.db.commit()
            return True
        return False

    def _to_dict(self, patient: Patient) -> Dict:
        return {
            "id": str(patient.id),
            "name": patient.name,
            "phone": patient.phone,
            "gender": patient.gender,
            "age": patient.age,
            "address": patient.address,
            "created_at": patient.created_at.isoformat() if patient.created_at else None,
            "updated_at": patient.updated_at.isoformat() if patient.updated_at else None
        }
