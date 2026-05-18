import uuid
import datetime
from typing import Dict, List, Optional
from sqlalchemy.orm import Session
from src.models.appointment import Appointment
from src.models.patient import Patient


class AppointmentService:
    def __init__(self, db: Session):
        self.db = db

    def schedule_appointment(
        self,
        patient_id: str,
        appointment_time: datetime.datetime,
        notes: Optional[str] = None,
    ) -> Optional[Dict]:
        try:
            p_uid = uuid.UUID(patient_id)
        except ValueError:
            return None

        appointment = Appointment(
            patient_id=p_uid,
            appointment_time=appointment_time,
            notes=notes,
            status="Scheduled",
        )
        self.db.add(appointment)
        self.db.commit()
        self.db.refresh(appointment)
        return self._to_dict(appointment)

    def get_daily_appointments(self, date_str: str) -> List[Dict]:
        """Get appointments for a specific date (YYYY-MM-DD)"""
        try:
            date_obj = datetime.datetime.strptime(date_str, "%Y-%m-%d").date()
        except ValueError:
            return []

        # Get start and end of the day
        start_of_day = datetime.datetime.combine(date_obj, datetime.time.min)
        end_of_day = datetime.datetime.combine(date_obj, datetime.time.max)

        appointments = (
            self.db.query(Appointment, Patient)
            .join(Patient, Appointment.patient_id == Patient.id)
            .filter(
                Appointment.appointment_time >= start_of_day,
                Appointment.appointment_time <= end_of_day,
            )
            .order_by(Appointment.appointment_time.asc())
            .all()
        )

        result = []
        for apt, pat in appointments:
            apt_dict = self._to_dict(apt)
            apt_dict["patient_name"] = pat.name
            apt_dict["patient_phone"] = pat.phone
            result.append(apt_dict)

        return result

    def get_patient_appointments(
        self, patient_id: str, date_str: Optional[str] = None
    ) -> List[Dict]:
        """Get appointments for a patient, optionally filtered by date (YYYY-MM-DD)"""
        try:
            p_uid = uuid.UUID(patient_id)
        except ValueError:
            return []

        query = (
            self.db.query(Appointment, Patient)
            .join(Patient, Appointment.patient_id == Patient.id)
            .filter(Appointment.patient_id == p_uid)
        )

        if date_str:
            try:
                date_obj = datetime.datetime.strptime(date_str, "%Y-%m-%d").date()
                start_of_day = datetime.datetime.combine(date_obj, datetime.time.min)
                end_of_day = datetime.datetime.combine(date_obj, datetime.time.max)
                query = query.filter(
                    Appointment.appointment_time >= start_of_day,
                    Appointment.appointment_time <= end_of_day,
                )
            except ValueError:
                pass

        appointments = query.order_by(Appointment.appointment_time.desc()).all()
        result = []
        for apt, pat in appointments:
            apt_dict = self._to_dict(apt)
            apt_dict["patient_name"] = pat.name
            apt_dict["patient_phone"] = pat.phone
            result.append(apt_dict)
        return result

    def update_status(self, appointment_id: str, status: str) -> Optional[Dict]:
        try:
            a_uid = uuid.UUID(appointment_id)
        except ValueError:
            return None

        appointment = self.db.query(Appointment).filter(Appointment.id == a_uid).first()
        if not appointment:
            return None

        appointment.status = status
        self.db.commit()
        self.db.refresh(appointment)
        return self._to_dict(appointment)

    def _to_dict(self, appointment: Appointment) -> Dict:
        return {
            "id": str(appointment.id),
            "patient_id": str(appointment.patient_id),
            "appointment_time": (
                appointment.appointment_time.isoformat()
                if appointment.appointment_time
                else None
            ),
            "status": appointment.status,
            "notes": appointment.notes,
            "created_at": (
                appointment.created_at.isoformat() if appointment.created_at else None
            ),
        }
