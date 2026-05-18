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

    def find_or_create_visit_for_date(self, patient_id: str, date_str: str) -> Optional[Dict]:
        """Find an existing VisitRecord for the patient on a given date, or create one."""
        try:
            p_uid = uuid.UUID(patient_id)
        except ValueError:
            return None
        date_obj = datetime.datetime.strptime(date_str, "%Y-%m-%d").date()
        start = datetime.datetime.combine(date_obj, datetime.time.min)
        end = datetime.datetime.combine(date_obj, datetime.time.max)
        existing = self.db.query(VisitRecord).filter(
            VisitRecord.patient_id == p_uid,
            VisitRecord.visit_date >= start,
            VisitRecord.visit_date <= end,
        ).first()
        if existing:
            return self._to_dict(existing)
        # Create new
        visit = VisitRecord(
            patient_id=p_uid,
            visit_date=datetime.datetime.now(datetime.timezone.utc),
        )
        self.db.add(visit)
        self.db.commit()
        self.db.refresh(visit)
        return self._to_dict(visit)

    def update_notes(self, visit_id: str, notes: str) -> Optional[Dict]:
        try:
            v_uid = uuid.UUID(visit_id)
        except ValueError:
            return None
        visit = self.db.query(VisitRecord).filter(VisitRecord.id == v_uid).first()
        if not visit:
            return None
        visit.notes = notes
        self.db.commit()
        self.db.refresh(visit)
        return self._to_dict(visit)

    def _to_dict(self, visit: VisitRecord) -> Dict:
        return {
            "id": str(visit.id),
            "patient_id": str(visit.patient_id),
            "visit_date": visit.visit_date.isoformat() if visit.visit_date else None,
            "notes": visit.notes,
            "created_at": visit.created_at.isoformat() if visit.created_at else None
        }
