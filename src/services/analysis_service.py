import uuid
import os
from typing import Dict, Optional
from sqlalchemy.orm import Session
from src.models.skin_analysis import SkinAnalysis
from src.models.visit_record import VisitRecord
from src.utils.cv_utils import preprocess_skin_image, compute_chromophore_maps
from src.utils.llm_utils import analyze_skin_with_llm


class AnalysisService:
    def __init__(self, db: Session, storage_dir: str = "data/images"):
        self.db = db
        self.storage_dir = storage_dir
        os.makedirs(self.storage_dir, exist_ok=True)

    def analyze_visit_image(self, visit_id: str, image_path: str) -> Optional[Dict]:
        try:
            v_uid = uuid.UUID(visit_id)
        except ValueError:
            return None

        visit = self.db.query(VisitRecord).filter(VisitRecord.id == v_uid).first()
        if not visit:
            return None

        # Generate a unique path for the processed image
        filename = os.path.basename(image_path)
        if not filename:
            filename = f"image_{uuid.uuid4().hex[:8]}.jpg"

        # Copy original image to storage if it's not already there
        stored_original_path = os.path.join(
            self.storage_dir, f"orig_{uuid.uuid4().hex[:8]}_{filename}"
        )
        import shutil

        shutil.copy2(image_path, stored_original_path)

        processed_image_path = os.path.join(
            self.storage_dir, f"proc_{uuid.uuid4().hex[:8]}_{filename}"
        )

        # 1. OpenCV Preprocessing (CLAHE / glare)
        try:
            cv_metrics = preprocess_skin_image(
                stored_original_path, processed_image_path
            )
        except Exception as e:
            print(f"CV Preprocessing error: {e}")
            cv_metrics = {"error": str(e)}
            processed_image_path = stored_original_path  # Fallback to original

        # 2. Chromophore separation (Melanin / Hemoglobin)
        try:
            chroma = compute_chromophore_maps(
                stored_original_path, self.storage_dir
            )
            cv_metrics.update(chroma)
        except Exception as e:
            print(f"Chromophore separation error: {e}")
            cv_metrics["chromophore_error"] = str(e)

        # 3. LLM Analysis (Use processed image if available; pass cv_metrics for prompt enrichment)
        context = f"病患備註：{visit.notes}" if visit.notes else ""
        llm_result = analyze_skin_with_llm(
            processed_image_path,
            additional_context=context,
            cv_metrics=cv_metrics if cv_metrics and "error" not in cv_metrics else None,
        )

        # 4. Save to DB
        analysis = SkinAnalysis(
            visit_id=v_uid,
            original_image_path=stored_original_path,
            processed_image_path=(
                processed_image_path if os.path.exists(processed_image_path) else None
            ),
            cv_metrics=cv_metrics,
            llm_evaluation=llm_result,
        )
        self.db.add(analysis)
        self.db.commit()
        self.db.refresh(analysis)
        return self._to_dict(analysis)

    def update_analysis_notes(
        self, analysis_id: str, manual_notes: str
    ) -> Optional[Dict]:
        try:
            a_uid = uuid.UUID(analysis_id)
        except ValueError:
            return None

        analysis = self.db.query(SkinAnalysis).filter(SkinAnalysis.id == a_uid).first()
        if not analysis:
            return None

        analysis.manual_notes = manual_notes
        self.db.commit()
        self.db.refresh(analysis)
        return self._to_dict(analysis)

    def get_analysis(self, analysis_id: str) -> Optional[Dict]:
        try:
            a_uid = uuid.UUID(analysis_id)
        except ValueError:
            return None
        analysis = self.db.query(SkinAnalysis).filter(SkinAnalysis.id == a_uid).first()
        return self._to_dict(analysis) if analysis else None

    def get_analyses_for_visit(self, visit_id: str) -> list[Dict]:
        try:
            v_uid = uuid.UUID(visit_id)
        except ValueError:
            return []
        analyses = (
            self.db.query(SkinAnalysis)
            .filter(SkinAnalysis.visit_id == v_uid)
            .order_by(SkinAnalysis.created_at.desc())
            .all()
        )
        return [self._to_dict(a) for a in analyses]

    def get_analyses_for_patient(self, patient_id: str) -> list[Dict]:
        try:
            p_uid = uuid.UUID(patient_id)
        except ValueError:
            return []
        analyses = (
            self.db.query(SkinAnalysis)
            .join(VisitRecord)
            .filter(VisitRecord.patient_id == p_uid)
            .order_by(SkinAnalysis.created_at.desc())
            .all()
        )
        return [self._to_dict(a) for a in analyses]

    def _to_dict(self, analysis: SkinAnalysis) -> Dict:
        return {
            "id": str(analysis.id),
            "visit_id": str(analysis.visit_id),
            "original_image_path": analysis.original_image_path,
            "processed_image_path": analysis.processed_image_path,
            "cv_metrics": analysis.cv_metrics,
            "llm_evaluation": analysis.llm_evaluation,
            "manual_notes": analysis.manual_notes,
            "created_at": (
                analysis.created_at.isoformat() if analysis.created_at else None
            ),
        }
