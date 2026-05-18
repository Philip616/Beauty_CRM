import gradio as gr
import uuid
import pandas as pd
from src.services.visit_service import VisitService
from src.services.patient_service import PatientService
from src.models.database import SessionLocal

def get_visit_service():
    return VisitService(SessionLocal())

def get_patient_service():
    return PatientService(SessionLocal())

def refresh_patient_choices():
    service = get_patient_service()
    patients = service.list_patients()
    service.db.close()
    
    choices = [(f"{p['name']} ({p['phone']})", p['id']) for p in patients]
    return gr.update(choices=choices)

def log_new_visit(patient_id, notes):
    if not patient_id:
        return "Error: Please select a patient.", refresh_visit_history(patient_id)
        
    service = get_visit_service()
    visit = service.log_visit(patient_id, notes)
    service.db.close()
    
    if visit:
        return f"Success: Visit logged for patient at {visit['visit_date']}!", refresh_visit_history(patient_id)
    return "Error: Could not log visit.", refresh_visit_history(patient_id)

def refresh_visit_history(patient_id):
    cols = ["ID", "Date", "Notes"]
    if not patient_id:
        return pd.DataFrame(columns=cols)
        
    service = get_visit_service()
    visits = service.get_patient_visits(patient_id)
    service.db.close()
    
    if not visits:
        return pd.DataFrame(columns=cols)
        
    data = [[v['id'], v['visit_date'][:10], v['notes'] or ""] for v in visits]
    return pd.DataFrame(data, columns=cols)

def visit_tab_ui():
    with gr.Row():
        with gr.Column(scale=1):
            gr.Markdown("### Log New Visit")
            
            patient_dropdown = gr.Dropdown(label="Select Patient", choices=[])
            refresh_patients_btn = gr.Button("↻ Refresh Patient List", size="sm")
            
            notes_input = gr.Textbox(label="Visit Notes", lines=3)
            log_btn = gr.Button("Log Visit", variant="primary")
            status_output = gr.Markdown("")
            
            gr.Markdown("---")
            gr.Markdown("### Upload Image (Will be connected to AI Analysis later)")
            image_input = gr.Image(label="Capture or Upload Photo", sources=["upload", "clipboard", "webcam"], type="filepath")
            upload_btn = gr.Button("Attach Image to Selected Visit")
            
        with gr.Column(scale=2):
            gr.Markdown("### Patient Visit History")
            visit_list = gr.Dataframe(
                headers=["Visit ID", "Date (UTC)", "Notes"],
                value=pd.DataFrame(columns=["Visit ID", "Date (UTC)", "Notes"])
            )
            
            gr.Markdown("### Side-by-Side Historical Comparison")
            with gr.Row():
                img1 = gr.Image(label="Previous Visit", interactive=False)
                img2 = gr.Image(label="Current Visit", interactive=False)
                
    refresh_patients_btn.click(
        refresh_patient_choices,
        inputs=[],
        outputs=[patient_dropdown]
    )
    
    patient_dropdown.change(
        refresh_visit_history,
        inputs=[patient_dropdown],
        outputs=[visit_list]
    )
    
    log_btn.click(
        log_new_visit,
        inputs=[patient_dropdown, notes_input],
        outputs=[status_output, visit_list]
    )
    
    return patient_dropdown, visit_list
