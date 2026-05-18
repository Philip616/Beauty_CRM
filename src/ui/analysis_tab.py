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
    choices = [(f"{p['name']} ({p['phone']})", p["id"]) for p in patients]
    return gr.update(choices=choices)


def get_visits_for_dropdown(patient_id):
    if not patient_id:
        return gr.update(choices=[])

    _, vs, _ = get_services()
    visits = vs.get_visits_for_patient(patient_id)
    vs.db.close()

    choices = []
    for v in visits:
        date_str = v["visit_date"][:10]
        time_str = v["visit_date"][11:16] if len(v["visit_date"]) > 10 else ""
        notes_preview = (v["notes"][:20] + "...") if v.get("notes") else "（無備註）"
        label = f"{date_str} {time_str}　{notes_preview}"
        choices.append((label, v["id"]))
    return gr.update(choices=choices)


def analyze_image(visit_id, image_path):
    if not visit_id or not image_path:
        return (
            "❌ 錯誤：請選擇訪問紀錄並提供照片。",
            None,
            None,
            None,
            "",
        )

    _, _, analysis_service = get_services()
    result = analysis_service.analyze_visit_image(visit_id, image_path)
    analysis_service.db.close()

    if not result:
        return "❌ 分析失敗，請稍後再試。", None, None, None, ""

    metrics_str = (
        "\n".join([f"{k}: {v}" for k, v in result["cv_metrics"].items()])
        if result.get("cv_metrics")
        else "無指標資料"
    )

    return (
        f"✅ 分析完成！",
        result["original_image_path"],
        result["processed_image_path"],
        metrics_str,
        result["llm_evaluation"],
    )


def analysis_tab_ui():
    with gr.Row():
        with gr.Column(scale=1):
            gr.Markdown("### 肌膚 AI 分析")

            patient_dropdown = gr.Dropdown(label="1. 選擇病患", choices=[])
            refresh_btn = gr.Button("↻ 重新整理", size="sm")

            visit_dropdown = gr.Dropdown(label="2. 選擇訪問紀錄", choices=[])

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
                proc_img = gr.Image(
                    label="處理後照片（降光暈 / 增強）",
                    interactive=False,
                )

            metrics_output = gr.Textbox(label="電腦視覺指標", lines=3, interactive=False)
            llm_output = gr.Textbox(
                label="AI 評估與建議", lines=6, interactive=False
            )

    refresh_btn.click(refresh_patient_choices, inputs=[], outputs=[patient_dropdown])

    patient_dropdown.change(
        get_visits_for_dropdown, inputs=[patient_dropdown], outputs=[visit_dropdown]
    )

    analyze_btn.click(
        analyze_image,
        inputs=[visit_dropdown, image_input],
        outputs=[status_output, orig_img, proc_img, metrics_output, llm_output],
    )

    return patient_dropdown
