import gradio as gr
import datetime
import pandas as pd
from src.services.appointment_service import AppointmentService
from src.services.patient_service import PatientService
from src.models.database import SessionLocal


HOURS = [f"{h:02d}:{m:02d}" for h in range(8, 22) for m in (0, 30)]
STATUS_OPTIONS = ["Scheduled", "Completed", "Cancelled"]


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


def refresh_view_patient_choices():
    """專門為篩選下拉選單提供的選項，預設加上『顯示全部預約』項目"""
    service = get_patient_service()
    patients = service.list_patients()
    service.db.close()
    choices = [("✨ 顯示全部預約", "")] + [(f"{p['name']} ({p['phone']})", p["id"]) for p in patients]
    return gr.update(choices=choices)


def _timestamp_to_date(val) -> str:
    if not val:
        return datetime.datetime.now().strftime("%Y-%m-%d")
    try:
        ts = float(val)
        return datetime.datetime.fromtimestamp(ts).strftime("%Y-%m-%d")
    except (TypeError, ValueError):
        return str(val)[:10]


def schedule_new_appointment(patient_id, apt_date_ts, apt_time, notes):
    date_str = _timestamp_to_date(apt_date_ts)

    if not patient_id:
        df, ids, _ = fetch_daily_appointments(apt_date_ts)
        return "❌ 錯誤：請選擇病患。", df, ids, gr.update()
    if not apt_time:
        df, ids, _ = fetch_daily_appointments(apt_date_ts)
        return "❌ 錯誤：請選擇時間。", df, ids, gr.update()

    try:
        apt_datetime = datetime.datetime.strptime(f"{date_str} {apt_time}", "%Y-%m-%d %H:%M")
    except ValueError:
        df, ids, _ = fetch_daily_appointments(apt_date_ts)
        return "❌ 錯誤：日期/時間格式不正確。", df, ids, gr.update()

    service = get_appointment_service()
    apt = service.schedule_appointment(patient_id, apt_datetime, notes)
    service.db.close()

    df, ids, _ = fetch_daily_appointments(apt_date_ts)
    if apt:
        return f"✅ 成功：已新增預約 {apt_datetime.strftime('%Y-%m-%d %H:%M')}", df, ids, gr.update(value=None)
    return "❌ 錯誤：無法新增預約。", df, ids, gr.update()


def _format_apts(apts, include_date=False):
    cols = ["時間", "病患姓名", "電話", "狀態", "備註"]
    if not apts:
        return pd.DataFrame(columns=cols), []

    result = []
    apt_ids = []
    for apt in apts:
        try:
            dt = datetime.datetime.fromisoformat(apt["appointment_time"])
            if include_date:
                time_str = dt.strftime("%Y-%m-%d %H:%M")
            else:
                time_str = dt.strftime("%H:%M")
        except Exception:
            time_str = str(apt["appointment_time"])

        result.append([time_str, apt["patient_name"], apt["patient_phone"], apt["status"], apt["notes"] or ""])
        apt_ids.append(apt["id"])

    return pd.DataFrame(result, columns=cols), apt_ids


def fetch_daily_appointments(date_ts):
    date_str = _timestamp_to_date(date_ts)
    service = get_appointment_service()
    apts = service.get_daily_appointments(date_str)
    service.db.close()
    df, ids = _format_apts(apts, include_date=False)
    title_markdown = f"### 📅 正在顯示 **{date_str}** 的所有預約紀錄"
    return df, ids, title_markdown


def fetch_patient_appointments(patient_id, date_ts):
    if not patient_id:
        return fetch_daily_appointments(date_ts)
    service = get_appointment_service()
    # 獲取該病患的所有歷史與未來預約（不限日期）
    apts = service.get_patient_appointments(patient_id, None)
    service.db.close()
    
    df, ids = _format_apts(apts, include_date=True)
    
    patient_name = "該病患"
    if apts:
        patient_name = f"{apts[0]['patient_name']} ({apts[0]['patient_phone']})"
        
    title_markdown = f"### 👥 正在顯示 **{patient_name}** 的所有歷史預約紀錄（跨日期）"
    return df, ids, title_markdown


def on_calendar_row_select(evt: gr.SelectData, apt_ids: list):
    """When a row in the calendar Dataframe is clicked, return the apt_id."""
    if not apt_ids:
        return gr.update(), gr.update()
    try:
        row_idx = evt.index[0]
        apt_id = apt_ids[row_idx]
        return apt_id, gr.update()
    except (IndexError, TypeError):
        return gr.update(), gr.update()


def update_selected_status(apt_id, new_status, view_patient_id, date_ts):
    """Update the status of the selected appointment."""
    if not apt_id or not new_status:
        df, ids, title = fetch_patient_appointments(view_patient_id, date_ts)
        return df, ids, gr.update(), title
    service = get_appointment_service()
    service.update_status(apt_id, new_status)
    service.db.close()
    df, ids, title = fetch_patient_appointments(view_patient_id, date_ts)
    return df, ids, gr.update(value=None), title


def calendar_tab_ui():
    apt_ids_state = gr.State([])
    selected_apt_id = gr.State(None)

    with gr.Blocks():
        with gr.Row():
            with gr.Column(scale=1):
                gr.Markdown("### 新增預約")

                patient_dropdown = gr.Dropdown(label="選擇病患", choices=[], allow_custom_value=True)
                refresh_patients_btn = gr.Button("↻ 重新整理病患清單", size="sm")

                date_input = gr.DateTime(label="選擇日期", include_time=False)
                time_input = gr.Dropdown(label="選擇時間", choices=HOURS)

                notes_input = gr.Textbox(label="備註（選填）", lines=2)
                schedule_btn = gr.Button("新增預約", variant="primary")
                schedule_status = gr.Markdown("")

            with gr.Column(scale=2):
                gr.Markdown("### 預約行事曆")
                with gr.Row():
                    view_patient_dropdown = gr.Dropdown(
                        label="篩選病患（顯示全部預約）", choices=[], scale=2, allow_custom_value=True
                    )
                    view_date_input = gr.DateTime(label="查看單日", include_time=False, scale=2)
                    view_btn = gr.Button("查看單日預約", scale=1)

                # 新增：動態檢視模式標題
                calendar_title = gr.Markdown("### 📅 正在顯示單日預約")

                gr.Markdown("*點擊任一列選取預約，再使用下方選單更改狀態*")
                calendar_list = gr.Dataframe(
                    headers=["時間", "病患姓名", "電話", "狀態", "備註"],
                    value=pd.DataFrame(columns=["時間", "病患姓名", "電話", "狀態", "備註"]),
                    interactive=False,
                )

                with gr.Row():
                    selected_label = gr.Textbox(label="已選取預約", interactive=False, scale=2)
                    new_status_dropdown = gr.Dropdown(
                        label="更改為", choices=STATUS_OPTIONS, scale=1
                    )
                    update_btn = gr.Button("✅ 更新狀態", variant="primary", scale=1)
                update_status_output = gr.Markdown("")

        # Events
        refresh_patients_btn.click(refresh_patient_choices, inputs=[], outputs=[patient_dropdown])
        refresh_patients_btn.click(refresh_view_patient_choices, inputs=[], outputs=[view_patient_dropdown])

        schedule_btn.click(
            schedule_new_appointment,
            inputs=[patient_dropdown, date_input, time_input, notes_input],
            outputs=[schedule_status, calendar_list, apt_ids_state, time_input],
        )

        view_btn.click(
            fetch_daily_appointments,
            inputs=[view_date_input],
            outputs=[calendar_list, apt_ids_state, calendar_title],
        )

        view_patient_dropdown.change(
            fetch_patient_appointments,
            inputs=[view_patient_dropdown, view_date_input],
            outputs=[calendar_list, apt_ids_state, calendar_title],
        )

        def on_row_select(evt: gr.SelectData, apt_ids):
            if not apt_ids:
                return None, "（未選取）"
            try:
                row_idx = evt.index[0]
                apt_id = apt_ids[row_idx]
                return apt_id, f"已選取第 {row_idx + 1} 筆預約"
            except (IndexError, TypeError):
                return None, "（選取失敗）"

        calendar_list.select(
            on_row_select,
            inputs=[apt_ids_state],
            outputs=[selected_apt_id, selected_label],
        )

        update_btn.click(
            update_selected_status,
            inputs=[selected_apt_id, new_status_dropdown, view_patient_dropdown, view_date_input],
            outputs=[calendar_list, apt_ids_state, new_status_dropdown, calendar_title],
        )

    return patient_dropdown, calendar_list, view_date_input, apt_ids_state, view_patient_dropdown, calendar_title
