import os
import sys

# Add project root to Python path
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
        gr.Markdown("# 🏥 Beauty Clinic CRM")

        with gr.Tabs():
            with gr.TabItem("👥 Patient Management") as tab_patient:
                patient_list_df = patient_tab_ui()

            with gr.TabItem("📅 Daily Calendar") as tab_calendar:
                patient_dropdown_calendar, calendar_list_df, view_date_input = (
                    calendar_tab_ui()
                )

            with gr.TabItem("📸 Visit & Image Records") as tab_visit:
                patient_dropdown_visit, visit_list_df = visit_tab_ui()

            with gr.TabItem("✨ AI Skin Analysis") as tab_analysis:
                patient_dropdown_analysis = analysis_tab_ui()

        # Refresh on tab select
        tab_patient.select(fn=refresh_patient_list, outputs=patient_list_df)
        tab_visit.select(
            fn=visit_refresh_patient_choices, outputs=patient_dropdown_visit
        )

        def on_calendar_select():
            import datetime

            today_str = datetime.datetime.now().strftime("%Y-%m-%d")
            # Return fresh patients dropdown, fresh appointments, and current date
            dropdown_update = calendar_refresh_patient_choices()
            apts = fetch_daily_appointments(today_str)
            return dropdown_update, apts, today_str

        tab_calendar.select(
            fn=on_calendar_select,
            outputs=[patient_dropdown_calendar, calendar_list_df, view_date_input],
        )
        tab_analysis.select(
            fn=analysis_refresh_patient_choices, outputs=patient_dropdown_analysis
        )

    return demo


if __name__ == "__main__":
    app = create_app()
    app.launch(server_name="0.0.0.0", server_port=7860, theme=gr.themes.Soft())
