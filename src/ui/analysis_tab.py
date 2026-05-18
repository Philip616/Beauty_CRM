import gradio as gr
from src.services.analysis_service import AnalysisService
from src.services.visit_service import VisitService
from src.services.patient_service import PatientService
from src.models.database import SessionLocal

def get_services():
    db = SessionLocal()
    return PatientService(db), VisitService(db), AnalysisService(db)

def refresh_patient_choices():
    ps, _, _ = get_services()
    patients = ps.list_patients()
    ps.db.close()
    
    choices = [(f"{p['name']} ({p['phone']})", p['id']) for p in patients]
    return gr.update(choices=choices)

def get_visits_for_dropdown(patient_id):
    if not patient_id:
        return gr.update(choices=[])
        
    _, vs, _ = get_services()
    visits = vs.get_visits_for_patient(patient_id)
    vs.db.close()
    
    choices = [(f"Visit on {v['visit_date'][:10]} - {v['notes'][:20]}...", v['id']) for v in visits]
    return gr.update(choices=choices)

def analyze_image(visit_id, image_path):
    if not visit_id or not image_path:
        return "Error: Please select a visit and provide an image.", None, None, None, ""
        
    _, _, analysis_service = get_services()
    
    status = "Analyzing... this might take a few seconds."
    
    # We call analyze_visit_image which does both CV and LLM
    result = analysis_service.analyze_visit_image(visit_id, image_path)
    analysis_service.db.close()
    
    if not result:
        return "Error analyzing image.", None, None, None, ""
        
    # Read metrics
    metrics_str = "\n".join([f"{k}: {v}" for k, v in result['cv_metrics'].items()]) if result.get('cv_metrics') else "No metrics"
    
    return (
        f"Success: Analysis ID {result['id']} completed.",
        result['original_image_path'],
        result['processed_image_path'],
        metrics_str,
        result['llm_evaluation']
    )

def analysis_tab_ui():
    with gr.Row():
        with gr.Column(scale=1):
            gr.Markdown("### Automated Skin Analysis")
            
            patient_dropdown = gr.Dropdown(label="1. Select Patient", choices=[])
            refresh_btn = gr.Button("↻ Refresh Data", size="sm")
            
            visit_dropdown = gr.Dropdown(label="2. Select Visit", choices=[])
            
            image_input = gr.Image(label="3. Upload or Capture Photo", sources=["upload", "clipboard", "webcam"], type="filepath")
            
            analyze_btn = gr.Button("Analyze Skin", variant="primary")
            status_output = gr.Markdown("")
            
        with gr.Column(scale=2):
            gr.Markdown("### Results")
            with gr.Row():
                orig_img = gr.Image(label="Original Image", interactive=False)
                proc_img = gr.Image(label="Processed Image (Glare Reduced / Enhanced)", interactive=False)
                
            metrics_output = gr.Textbox(label="CV Metrics", lines=3, interactive=False)
            llm_output = gr.Textbox(label="AI Assessment & Recommendations", lines=6, interactive=False)
            
    # Events
    refresh_btn.click(
        refresh_patient_choices,
        inputs=[],
        outputs=[patient_dropdown]
    )
    
    patient_dropdown.change(
        get_visits_for_dropdown,
        inputs=[patient_dropdown],
        outputs=[visit_dropdown]
    )
    
    analyze_btn.click(
        analyze_image,
        inputs=[visit_dropdown, image_input],
        outputs=[status_output, orig_img, proc_img, metrics_output, llm_output]
    )
    
    return patient_dropdown
