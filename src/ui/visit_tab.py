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


def get_visits_with_analysis(patient_id):
    """Return dropdown choices: all visits that have at least one AI analysis."""
    if not patient_id:
        return gr.update(choices=[])

    vs = get_visit_service()
    visits = vs.get_visits_for_patient(patient_id)
    vs.db.close()

    an = get_analysis_service()
    analyses = an.get_analyses_for_patient(patient_id)
    an.db.close()

    visit_ids_with_analysis = {str(a["visit_id"]) for a in analyses}

    choices = []
    for v in visits:
        vid = str(v["id"])
        has_analysis = vid in visit_ids_with_analysis
        date_str = v["visit_date"][:10]
        time_str = v["visit_date"][11:16] if len(v["visit_date"]) > 10 else ""
        notes_preview = (v["notes"][:20] + "...") if v.get("notes") else "（尚無備注）"
        tag = "🔬 " if has_analysis else ""
        label = f"{tag}{date_str} {time_str}　{notes_preview}"
        choices.append((label, vid))

    return gr.update(choices=choices)


def load_visit_notes(visit_id):
    """Load existing notes for a visit to pre-fill the textarea."""
    if not visit_id:
        return ""
    vs = get_visit_service()
    visits = vs.get_visits_for_patient.__self__ if hasattr(vs.get_visits_for_patient, '__self__') else None
    # Directly query by ID
    from src.models.visit_record import VisitRecord
    import uuid
    try:
        v_uid = uuid.UUID(visit_id)
    except Exception:
        vs.db.close()
        return ""
    record = vs.db.query(VisitRecord).filter(VisitRecord.id == v_uid).first()
    notes = record.notes or "" if record else ""
    vs.db.close()
    return notes


def save_visit_notes(visit_id, notes):
    """Save/update notes for the selected visit."""
    if not visit_id:
        return "❌ 錯誤：請先選擇一筆訪問紀錄。"
    vs = get_visit_service()
    result = vs.update_notes(visit_id, notes)
    vs.db.close()
    if result:
        return "✅ 備注已儲存。"
    return "❌ 錯誤：無法儲存備注。"


def fetch_visit_history(patient_id, date_ts):
    cols = ["日期", "時間", "筆記", "AI 分析"]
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
        has_ai = f"🔬 {photo_count} 筆" if photo_count > 0 else "—"
        visit_dt = v["visit_date"]
        date_part = visit_dt[:10]
        time_part = visit_dt[11:16] if len(visit_dt) > 10 else ""
        data.append([date_part, time_part, v["notes"] or "", has_ai])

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
        img_path = a.get("processed_image_path") or a.get("original_image_path")
        if img_path:
            choices.append((label, str(a["id"])))

    return gr.update(choices=choices), gr.update(choices=choices)


def load_analysis_by_id(patient_id, analysis_id):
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
        # ── Section 1: Visit History ─────────────────────────────────
        gr.Markdown("## 訪問歷程")
        with gr.Row():
            with gr.Column(scale=1):
                patient_dropdown = gr.Dropdown(label="選擇病患", choices=[])
                refresh_patients_btn = gr.Button("↻ 重新整理病患清單", size="sm")

            with gr.Column(scale=2):
                with gr.Row():
                    visit_date_input = gr.DateTime(
                        label="篩選日期（不選則顯示全部）", include_time=False, scale=3
                    )
                    view_visits_btn = gr.Button("查閱", scale=1)

        visit_list = gr.HTML(
            value=pd.DataFrame(columns=["日期", "時間", "筆記", "AI 分析"]).to_html(
                classes="table table-striped", index=False
            )
        )

        # ── Section 2: Edit Visit Notes ───────────────────────────────
        gr.Markdown("---")
        gr.Markdown("## 編輯訪問備注")
        gr.Markdown("*🔬 標記表示該紀錄有 AI 分析資料*")
        with gr.Row():
            visit_select_dropdown = gr.Dropdown(
                label="選擇訪問紀錄（含 AI 分析者優先顯示）", choices=[], scale=3
            )
            load_notes_btn = gr.Button("載入備注", scale=1)
        notes_input = gr.Textbox(label="訪問備注", lines=4)
        save_notes_btn = gr.Button("💾 儲存備注", variant="primary")
        notes_status = gr.Markdown("")

        # ── Section 3: Analysis Comparison ───────────────────────────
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

        # ── Events ───────────────────────────────────────────────────
        refresh_patients_btn.click(refresh_patient_choices, inputs=[], outputs=[patient_dropdown])

        # When patient changes → refresh visit list, note-edit dropdown, compare dropdowns
        patient_dropdown.change(
            fetch_visit_history,
            inputs=[patient_dropdown, visit_date_input],
            outputs=[visit_list],
        )
        patient_dropdown.change(
            get_visits_with_analysis,
            inputs=[patient_dropdown],
            outputs=[visit_select_dropdown],
        )
        patient_dropdown.change(
            refresh_analysis_choices,
            inputs=[patient_dropdown],
            outputs=[compare_dropdown_1, compare_dropdown_2],
        )

        view_visits_btn.click(
            fetch_visit_history,
            inputs=[patient_dropdown, visit_date_input],
            outputs=[visit_list],
        )

        load_notes_btn.click(
            load_visit_notes,
            inputs=[visit_select_dropdown],
            outputs=[notes_input],
        )

        save_notes_btn.click(
            save_visit_notes,
            inputs=[visit_select_dropdown, notes_input],
            outputs=[notes_status],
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
