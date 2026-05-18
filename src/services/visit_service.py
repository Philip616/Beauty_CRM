import uuid
import datetime
from typing import Dict, List, Optional
from sqlalchemy.orm import Session
from src.models.visit_record import VisitRecord

class VisitService:
    def __init__(self, db: Session):
        self.db = db

    def log_visit(self, patient_id: str, notes: Optional[str] = None) -> Optional[Dict]:
        try:
            p_uid = uuid.UUID(patient_id)
        except ValueError:
            return None
            
        visit = VisitRecord(
            patient_id=p_uid,
            notes=notes,
            visit_date=datetime.datetime.now(datetime.timezone.utc)
        )
        self.db.add(visit)
        self.db.commit()
        self.db.refresh(visit)
        return self._to_dict(visit)

    def get_visits_for_patient(self, patient_id: str) -> List[Dict]:
        try:
            p_uid = uuid.UUID(patient_id)
        except ValueError:
            return []
            
        visits = self.db.query(VisitRecord).filter(VisitRecord.patient_id == p_uid).order_by(VisitRecord.visit_date.desc()).all()
        return [self._to_dict(v) for v in visits]

    def _to_dict(self, visit: VisitRecord) -> Dict:
        return {
            "id": str(visit.id),
            "patient_id": str(visit.patient_id),
            "visit_date": visit.visit_date.isoformat() if visit.visit_date else None,
            "notes": visit.notes,
            "created_at": visit.created_at.isoformat() if visit.created_at else None
        }
