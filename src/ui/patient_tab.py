import gradio as gr
import pandas as pd
from src.services.patient_service import PatientService
from src.models.database import SessionLocal


def get_service():
    db = SessionLocal()
    return PatientService(db)


def create_patient_ui(name, phone, gender, age, address):
    if not name or not phone:
        return "Error: Name and Phone are required.", refresh_patient_list()

    service = get_service()
    age = int(age) if age else None
    patient = service.create_patient(name, phone, gender, age, address)
    service.db.close()
    return f"Success: Patient {patient['name']} created!", refresh_patient_list()


def refresh_patient_list():
    service = get_service()
    patients = service.list_patients()
    service.db.close()

    cols = ["ID", "Name", "Phone", "Gender", "Age", "Address"]
    if not patients:
        return pd.DataFrame(columns=cols)

    data = [
        [p["id"], p["name"], p["phone"], p["gender"], p["age"], p["address"]]
        for p in patients
    ]
    return pd.DataFrame(data, columns=cols)


def patient_tab_ui():
    with gr.Row():
        with gr.Column(scale=1):
            gr.Markdown("### Create New Patient")
            name_input = gr.Textbox(label="Name *")
            phone_input = gr.Textbox(label="Phone *")
            gender_input = gr.Radio(["Male", "Female", "Other"], label="Gender")
            age_input = gr.Number(label="Age", precision=0)
            address_input = gr.Textbox(label="Address", lines=2)
            create_btn = gr.Button("Create Patient", variant="primary")
            status_output = gr.Markdown("")

        with gr.Column(scale=2):
            gr.Markdown("### Patient Directory")
            patient_list = gr.Dataframe(
                headers=["ID", "Name", "Phone", "Gender", "Age", "Address"],
                value=pd.DataFrame(
                    columns=["ID", "Name", "Phone", "Gender", "Age", "Address"]
                ),
            )
            refresh_btn = gr.Button("Refresh List")

    create_btn.click(
        create_patient_ui,
        inputs=[name_input, phone_input, gender_input, age_input, address_input],
        outputs=[status_output, patient_list],
    )

    refresh_btn.click(refresh_patient_list, inputs=[], outputs=[patient_list])

    return patient_list
