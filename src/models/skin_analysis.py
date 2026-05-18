import uuid
import datetime
from sqlalchemy import Column, String, Text, DateTime, ForeignKey, JSON
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from src.models.database import Base

class SkinAnalysis(Base):
    __tablename__ = "skin_analyses"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    visit_id = Column(UUID(as_uuid=True), ForeignKey("visit_records.id"), nullable=False)
    original_image_path = Column(String, nullable=False)
    processed_image_path = Column(String, nullable=True)
    cv_metrics = Column(JSON, nullable=True)
    llm_evaluation = Column(Text, nullable=True)
    manual_notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.datetime.now(datetime.timezone.utc))

    visit = relationship("VisitRecord", backref="analyses")
