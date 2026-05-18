import gradio as gr
import datetime
import pandas as pd
from src.services.appointment_service import AppointmentService
from src.services.patient_service import PatientService
from src.models.database import SessionLocal


def get_appointment_service():
    return AppointmentService(SessionLocal())


def get_patient_service():
    return PatientService(SessionLocal())


def refresh_patient_choices():
    service = get_patient_service()
    patients = service.list_patients()
    service.db.close()

    choices = [(f"{p['name']} ({p['phone']})", p["id"]) for p in patients]
    return gr.update(choices=choices)


def schedule_new_appointment(patient_id, apt_date, apt_time, notes):
    if not patient_id:
        return "Error: Please select a patient.", fetch_daily_appointments(apt_date)
    if not apt_date or not apt_time:
        return "Error: Please provide both date and time.", fetch_daily_appointments(
            apt_date
        )

    try:
        # Parse date and time strings and combine them
        dt_str = f"{apt_date} {apt_time}"
        apt_datetime = datetime.datetime.strptime(dt_str, "%Y-%m-%d %H:%M")
    except ValueError:
        return (
            "Error: Invalid date/time format. Use YYYY-MM-DD and HH:MM.",
            fetch_daily_appointments(apt_date),
        )

    service = get_appointment_service()
    apt = service.schedule_appointment(patient_id, apt_datetime, notes)
    service.db.close()

    if apt:
        return (
            f"Success: Appointment scheduled for {apt['appointment_time']}",
            fetch_daily_appointments(apt_date),
        )
    return "Error: Could not schedule appointment.", fetch_daily_appointments(apt_date)


def fetch_daily_appointments(date_str):
    cols = ["ID", "Time", "Patient Name", "Phone", "Status", "Notes"]
    if not date_str:
        today = datetime.datetime.now().strftime("%Y-%m-%d")
        date_str = today

    service = get_appointment_service()
    apts = service.get_daily_appointments(date_str)
    service.db.close()

    if not apts:
        return pd.DataFrame(columns=cols)

    # Format for display: Time, Patient Name, Phone, Status, Notes
    result = []
    for apt in apts:
        try:
            # Parse the ISO string to a datetime object to format just the time
            dt = datetime.datetime.fromisoformat(apt["appointment_time"])
            time_str = dt.strftime("%H:%M")
        except:
            time_str = apt["appointment_time"]

        result.append(
            [
                apt["id"],
                time_str,
                apt["patient_name"],
                apt["patient_phone"],
                apt["status"],
                apt["notes"] or "",
            ]
        )
    return pd.DataFrame(result, columns=cols)


def update_appointment_status(apt_id, status, date_str):
    if not apt_id:
        return fetch_daily_appointments(date_str)

    service = get_appointment_service()
    service.update_status(apt_id, status)
    service.db.close()

    return fetch_daily_appointments(date_str)


def calendar_tab_ui():
    today_str = datetime.datetime.now().strftime("%Y-%m-%d")

    with gr.Row():
        with gr.Column(scale=1):
            gr.Markdown("### Schedule Appointment")

            patient_dropdown = gr.Dropdown(label="Select Patient", choices=[])
            refresh_patients_btn = gr.Button("↻ Refresh Patient List", size="sm")

            with gr.Row():
                date_input = gr.Textbox(label="Date (YYYY-MM-DD)", value=today_str)
                time_input = gr.Textbox(label="Time (HH:MM)", placeholder="e.g., 14:30")

            notes_input = gr.Textbox(label="Notes (Optional)", lines=2)
            schedule_btn = gr.Button("Schedule", variant="primary")
            status_output = gr.Markdown("")

            gr.Markdown("---")
            gr.Markdown("### Update Status")
            apt_id_input = gr.Textbox(label="Appointment ID (copy from table)")
            status_dropdown = gr.Dropdown(
                label="New Status", choices=["Scheduled", "Completed", "Cancelled"]
            )
            update_status_btn = gr.Button("Update Status")

        with gr.Column(scale=2):
            gr.Markdown("### Daily Calendar")
            with gr.Row():
                view_date_input = gr.Textbox(
                    label="View Date (YYYY-MM-DD)", value=today_str, scale=3
                )
                view_btn = gr.Button("View", scale=1)

            calendar_list = gr.Dataframe(
                headers=["ID", "Time", "Patient Name", "Phone", "Status", "Notes"],
                value=pd.DataFrame(
                    columns=["ID", "Time", "Patient Name", "Phone", "Status", "Notes"]
                ),
            )

    # Event listeners
    refresh_patients_btn.click(
        refresh_patient_choices, inputs=[], outputs=[patient_dropdown]
    )

    schedule_btn.click(
        schedule_new_appointment,
        inputs=[patient_dropdown, date_input, time_input, notes_input],
        outputs=[status_output, calendar_list],
    )

    view_btn.click(
        fetch_daily_appointments, inputs=[view_date_input], outputs=[calendar_list]
    )

    update_status_btn.click(
        update_appointment_status,
        inputs=[apt_id_input, status_dropdown, view_date_input],
        outputs=[calendar_list],
    )

    return patient_dropdown, calendar_list, view_date_input
