import gradio as gr
import pandas as pd
import datetime
from src.services.visit_service import VisitService
from src.services.patient_service import PatientService
from src.services.analysis_service import AnalysisService
from src.models.database import SessionLocal


def get_analysis_service():
    return AnalysisService(SessionLocal())


def get_visit_service():
    return VisitService(SessionLocal())


def get_patient_service():
    return PatientService(SessionLocal())


def refresh_patient_choices():
    service = get_patient_service()
    patients = service.list_patients()
    service.db.close()
    choices = [(f"{p['name']} ({p['phone']})", p["id"]) for p in patients]
    return gr.update(choices=choices)


def _ts_to_date(val) -> str:
    if not val:
        return None
    try:
        ts = float(val)
        return datetime.datetime.fromtimestamp(ts).strftime("%Y-%m-%d")
    except (TypeError, ValueError):
        return str(val)[:10]


def log_new_visit(patient_id, notes):
    if not patient_id:
        return "錯誤：請選擇病患。", gr.update()
    service = get_visit_service()
    visit = service.log_visit(patient_id, notes)
    service.db.close()
    if visit:
        return f"✅ 成功：已新增 {visit['visit_date'][:10]} 的訪問紀錄！", gr.update()
    return "❌ 錯誤：無法新增訪問紀錄。", gr.update()


def fetch_visit_history(patient_id, date_ts):
    cols = ["日期", "時間", "筆記", "照片數量"]
    empty = pd.DataFrame(columns=cols).to_html(classes="table table-striped", index=False)

    if not patient_id:
        return empty

    date_str = _ts_to_date(date_ts)

    service = get_visit_service()
    visits = service.get_visits_for_patient(patient_id)
    service.db.close()

    if not visits:
        return empty

    if date_str:
        visits = [v for v in visits if v["visit_date"][:10] == date_str]

    if not visits:
        return f"<p>所選日期（{date_str}）無訪問紀錄。</p>"

    analysis_service = get_analysis_service()
    analyses = analysis_service.get_analyses_for_patient(patient_id)
    analysis_service.db.close()
    visit_photos = {}
    for a in analyses:
        vid = str(a["visit_id"])
        visit_photos[vid] = visit_photos.get(vid, 0) + 1

    data = []
    for v in visits:
        vid = str(v["id"])
        photo_count = visit_photos.get(vid, 0)
        has_photo = f"✅ {photo_count} 張" if photo_count > 0 else "❌ 無"
        visit_dt = v["visit_date"]
        date_part = visit_dt[:10]
        time_part = visit_dt[11:16] if len(visit_dt) > 10 else ""
        data.append([date_part, time_part, v["notes"] or "", has_photo])

    df = pd.DataFrame(data, columns=cols)
    return df.to_html(classes="table table-striped", index=False)


def refresh_analysis_choices(patient_id):
    if not patient_id:
        return gr.update(choices=[]), gr.update(choices=[])

    service = get_analysis_service()
    analyses = service.get_analyses_for_patient(patient_id)
    service.db.close()

    choices = []
    for idx, a in enumerate(analyses, 1):
        created = a.get("created_at", "")
        label = f"#{idx} — {created[:10]} {created[11:16]}" if created else f"#{idx} — 未知時間"
        # Prefer processed image; fall back to original
        img_path = a.get("processed_image_path") or a.get("original_image_path")
        if img_path:
            # Store (label, analysis_id) so we can look up details
            choices.append((label, str(a["id"])))

    return gr.update(choices=choices), gr.update(choices=choices)


def load_analysis_by_id(patient_id, analysis_id):
    """Load image + metrics + LLM text for a given analysis ID."""
    if not patient_id or not analysis_id:
        return None, "", ""
    service = get_analysis_service()
    analyses = service.get_analyses_for_patient(patient_id)
    service.db.close()
    for a in analyses:
        if str(a["id"]) == str(analysis_id):
            img_path = a.get("processed_image_path") or a.get("original_image_path")
            metrics = ""
            if a.get("cv_metrics"):
                metrics = "\n".join([f"{k}: {v}" for k, v in a["cv_metrics"].items()])
            return img_path, metrics, a.get("llm_evaluation") or ""
    return None, "", ""


def visit_tab_ui():
    with gr.Blocks():
        # Top section: Log visit + View history
        with gr.Row():
            with gr.Column(scale=1):
                gr.Markdown("### 新增訪問紀錄")

                patient_dropdown = gr.Dropdown(label="選擇病患", choices=[])
                refresh_patients_btn = gr.Button("↻ 重新整理病患清單", size="sm")

                notes_input = gr.Textbox(label="訪問備註", lines=3)
                log_btn = gr.Button("新增紀錄", variant="primary")
                status_output = gr.Markdown("")

            with gr.Column(scale=2):
                gr.Markdown("### 病患訪問歷程")
                with gr.Row():
                    visit_date_input = gr.DateTime(
                        label="選擇日期（不選則顯示全部）", include_time=False, scale=3
                    )
                    view_visits_btn = gr.Button("查閱", scale=1)

                visit_list = gr.HTML(
                    value=pd.DataFrame(columns=["日期", "時間", "筆記", "照片數量"]).to_html(
                        classes="table table-striped", index=False
                    )
                )

        # Bottom section: Analysis comparison
        gr.Markdown("---")
        gr.Markdown("## 分析照片對比")
        gr.Markdown("*選擇上方的病患後，從下方選擇兩筆分析紀錄進行左右比較*")

        with gr.Row():
            with gr.Column():
                compare_dropdown_1 = gr.Dropdown(label="選擇紀錄 1（左）", choices=[])
                img1 = gr.Image(label="照片 1（處理後）", interactive=False)
                metrics_1 = gr.Textbox(label="CV 指標 1", lines=3, interactive=False)
                llm_1 = gr.Textbox(label="AI 評估 1", lines=5, interactive=False)
            with gr.Column():
                compare_dropdown_2 = gr.Dropdown(label="選擇紀錄 2（右）", choices=[])
                img2 = gr.Image(label="照片 2（處理後）", interactive=False)
                metrics_2 = gr.Textbox(label="CV 指標 2", lines=3, interactive=False)
                llm_2 = gr.Textbox(label="AI 評估 2", lines=5, interactive=False)

        # — Events —
        refresh_patients_btn.click(refresh_patient_choices, inputs=[], outputs=[patient_dropdown])

        view_visits_btn.click(
            fetch_visit_history,
            inputs=[patient_dropdown, visit_date_input],
            outputs=[visit_list],
        )

        patient_dropdown.change(
            fetch_visit_history,
            inputs=[patient_dropdown, visit_date_input],
            outputs=[visit_list],
        )

        patient_dropdown.change(
            refresh_analysis_choices,
            inputs=[patient_dropdown],
            outputs=[compare_dropdown_1, compare_dropdown_2],
        )

        log_btn.click(
            log_new_visit,
            inputs=[patient_dropdown, notes_input],
            outputs=[status_output, visit_list],
        )

        compare_dropdown_1.change(
            load_analysis_by_id,
            inputs=[patient_dropdown, compare_dropdown_1],
            outputs=[img1, metrics_1, llm_1],
        )

        compare_dropdown_2.change(
            load_analysis_by_id,
            inputs=[patient_dropdown, compare_dropdown_2],
            outputs=[img2, metrics_2, llm_2],
        )

    return patient_dropdown, visit_list
