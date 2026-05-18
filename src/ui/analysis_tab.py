import gradio as gr
import datetime
from src.services.analysis_service import AnalysisService
from src.services.visit_service import VisitService
from src.services.patient_service import PatientService
from src.services.appointment_service import AppointmentService
from src.models.database import SessionLocal
from src.utils.cv_utils import format_cv_metrics_for_display


def _get_db():
    db = SessionLocal()
    return (
        PatientService(db),
        VisitService(db),
        AnalysisService(db),
        AppointmentService(db),
        db,
    )


def refresh_patient_choices():
    db = SessionLocal()
    ps = PatientService(db)
    patients = ps.list_patients()
    db.close()
    choices = [(f"{p['name']} ({p['phone']})", p["id"]) for p in patients]
    return gr.update(choices=choices)


def get_appointments_for_dropdown(patient_id):
    """Load all appointments for a patient to pick the visit date for analysis."""
    if not patient_id:
        return gr.update(choices=[])
    db = SessionLocal()
    apts = AppointmentService(db).get_patient_appointments(patient_id)
    db.close()
    choices = []
    for apt in apts:
        try:
            dt = datetime.datetime.fromisoformat(apt["appointment_time"])
            date_str = dt.strftime("%Y-%m-%d")
            time_str = dt.strftime("%H:%M")
        except Exception:
            date_str = str(apt["appointment_time"])[:10]
            time_str = ""
        label = f"{date_str} {time_str}　({apt['status']})"
        choices.append((label, apt["id"]))  # value = appointment_id
    return gr.update(choices=choices)


def analyze_image(patient_id, appointment_id, image_path):
    """
    1. Look up the appointment to get the date.
    2. Find or create a VisitRecord for that patient on that date.
    3. Run AI analysis and link it to the VisitRecord.
    """
    if not patient_id or not appointment_id or not image_path:
        return "❌ 錯誤：請選擇病患、預約日期並提供照片。", None, None, None, ""

    ps, vs, analysis_service, apt_service, db = _get_db()

    try:
        # Step 1: Get appointment date
        from src.models.appointment import Appointment
        import uuid
        apt = db.query(Appointment).filter(Appointment.id == uuid.UUID(appointment_id)).first()
        if not apt:
            return "❌ 錯誤：找不到該預約紀錄。", None, None, None, ""

        apt_date = apt.appointment_time.strftime("%Y-%m-%d")

        # Step 2: Find or create VisitRecord for that date
        visit = vs.find_or_create_visit_for_date(patient_id, apt_date)
        if not visit:
            return "❌ 錯誤：無法建立訪問紀錄。", None, None, None, ""

        # Step 3: Run analysis linked to that VisitRecord
        result = analysis_service.analyze_visit_image(visit["id"], image_path)
    finally:
        db.close()

    if not result:
        return "❌ 分析失敗，請稍後再試。", None, None, None, ""

    metrics_str = format_cv_metrics_for_display(result.get("cv_metrics"))

    return (
        f"✅ 分析完成！分析結果已自動記錄至 {apt_date} 的訪問紀錄。",
        result["original_image_path"],
        result["processed_image_path"],
        metrics_str,
        result["llm_evaluation"],
    )


def refresh_analysis_tab(selected_patient_id):
    """當選取『AI 肌膚分析』分頁時，同時重新整理病患列表與該病患最新的預約日期，解決無須重新整理網頁的問題"""
    patient_choices = refresh_patient_choices()
    apt_choices = get_appointments_for_dropdown(selected_patient_id)
    return patient_choices, apt_choices


def analysis_tab_ui():
    with gr.Row():
        with gr.Column(scale=1):
            gr.Markdown("### 肌膚 AI 分析")
            gr.Markdown("*選取病患與對應預約日期，上傳照片後分析結果將自動記錄至該日訪問紀錄*")

            patient_dropdown = gr.Dropdown(label="1. 選擇病患", choices=[], allow_custom_value=True)
            refresh_btn = gr.Button("↻ 重新整理", size="sm")

            apt_dropdown = gr.Dropdown(label="2. 選擇預約日期", choices=[], allow_custom_value=True)

            image_input = gr.Image(
                label="3. 上傳或拍攝照片",
                sources=["upload", "clipboard", "webcam"],
                type="filepath",
            )

            analyze_btn = gr.Button("開始分析", variant="primary")
            status_output = gr.Markdown("")

        with gr.Column(scale=2):
            gr.Markdown("### 分析結果")
            with gr.Row():
                orig_img = gr.Image(label="原始照片", interactive=False)
                proc_img = gr.Image(label="處理後照片（降光暈 / 增強）", interactive=False)

            metrics_output = gr.Textbox(label="電腦視覺指標", lines=3, interactive=False)
            llm_output = gr.Textbox(label="AI 評估與建議", lines=8, interactive=False)

    refresh_btn.click(refresh_patient_choices, inputs=[], outputs=[patient_dropdown])

    patient_dropdown.change(
        get_appointments_for_dropdown,
        inputs=[patient_dropdown],
        outputs=[apt_dropdown],
    )

    analyze_btn.click(
        analyze_image,
        inputs=[patient_dropdown, apt_dropdown, image_input],
        outputs=[status_output, orig_img, proc_img, metrics_output, llm_output],
    )

    return patient_dropdown, apt_dropdown
