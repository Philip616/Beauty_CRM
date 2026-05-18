import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import gradio as gr
from src.ui.patient_tab import patient_tab_ui, refresh_patient_list
from src.ui.visit_tab import (
    visit_tab_ui,
    refresh_patient_choices as visit_refresh_patient_choices,
)
from src.ui.calendar_tab import (
    calendar_tab_ui,
    refresh_patient_choices as calendar_refresh_patient_choices,
    fetch_daily_appointments,
)
from src.ui.analysis_tab import (
    analysis_tab_ui,
    refresh_patient_choices as analysis_refresh_patient_choices,
)


def create_app():
    with gr.Blocks(title="Beauty Clinic CRM") as demo:
        gr.Markdown("# 🏥 美容診所管理系統")

        with gr.Tabs():
            with gr.TabItem("👥 病患管理") as tab_patient:
                patient_list_df, edit_patient_dropdown = patient_tab_ui()

            with gr.TabItem("📅 預約行事曆") as tab_calendar:
                (
                    patient_dropdown_calendar,
                    calendar_list_df,
                    view_date_input,
                    apt_ids_state,
                    view_patient_dropdown,
                ) = calendar_tab_ui()

            with gr.TabItem("✨ AI 肌膚分析") as tab_analysis:
                patient_dropdown_analysis = analysis_tab_ui()

            with gr.TabItem("📸 訪問與影像紀錄") as tab_visit:
                patient_dropdown_visit, visit_list_df = visit_tab_ui()

        # ── Tab-select refresh handlers ──────────────────────────────
        def refresh_patient_tab():
            from src.ui.patient_tab import refresh_patient_list as _r, get_service
            html = _r()
            service = get_service()
            patients = service.list_patients()
            service.db.close()
            choices = [(f"{p['name']} ({p['phone']})", p["id"]) for p in patients]
            return html, gr.update(choices=choices)

        tab_patient.select(
            fn=refresh_patient_tab,
            outputs=[patient_list_df, edit_patient_dropdown],
        )

        tab_visit.select(
            fn=visit_refresh_patient_choices,
            outputs=patient_dropdown_visit,
        )

        tab_analysis.select(
            fn=analysis_refresh_patient_choices,
            outputs=patient_dropdown_analysis,
        )

        def on_calendar_select():
            import datetime
            today_str = datetime.datetime.now().strftime("%Y-%m-%d")
            dropdown_update = calendar_refresh_patient_choices()
            apts_df, apt_ids = fetch_daily_appointments(today_str)
            return dropdown_update, dropdown_update, apts_df, today_str, apt_ids

        tab_calendar.select(
            fn=on_calendar_select,
            outputs=[
                patient_dropdown_calendar,
                view_patient_dropdown,
                calendar_list_df,
                view_date_input,
                apt_ids_state,
            ],
        )

    return demo


if __name__ == "__main__":
    app = create_app()
    app.launch(server_name="0.0.0.0", server_port=7860)
