import gradio as gr
import pandas as pd
from src.services.patient_service import PatientService
from src.models.database import SessionLocal


def get_service():
    db = SessionLocal()
    return PatientService(db)


def create_patient_ui(name, phone, gender, age, address):
    if not name or not phone:
        return "❌ 錯誤：姓名和電話為必填欄位。", refresh_patient_list()

    service = get_service()
    age_val = int(age) if age else None
    patient = service.create_patient(name, phone, gender, age_val, address)
    service.db.close()
    return f"✅ 成功：已新增病患 {patient['name']}！", refresh_patient_list()


def delete_patient_ui(patient_id):
    if not patient_id:
        return "❌ 錯誤：請先選取一位病患。", refresh_patient_list()
    service = get_service()
    patient = service.get_patient(patient_id)
    if not patient:
        service.db.close()
        return "❌ 錯誤：找不到該病患。", refresh_patient_list()
    name = patient['name']
    ok = service.delete_patient(patient_id)
    service.db.close()
    if ok:
        return f"✅ 已刪除病患 {name} 的全部資料！", refresh_patient_list()
    return "❌ 錯誤：刪除失敗。", refresh_patient_list()


def update_patient_ui(patient_id, name, phone, gender, age, address):
    if not patient_id:
        return "❌ 錯誤：請先從表格中選取一位病患。", refresh_patient_list()
    if not name or not phone:
        return "❌ 錯誤：姓名和電話為必填欄位。", refresh_patient_list()

    service = get_service()
    age_val = int(age) if age else None
    patient = service.update_patient(patient_id, name=name, phone=phone,
                                     gender=gender, age=age_val, address=address)
    service.db.close()
    if patient:
        return f"✅ 成功：已更新病患 {patient['name']} 的資料！", refresh_patient_list()
    return "❌ 錯誤：找不到該病患。", refresh_patient_list()


def refresh_patient_list():
    service = get_service()
    patients = service.list_patients()
    service.db.close()

    cols = ["姓名", "電話", "性別", "年齡", "地址"]
    if not patients:
        return pd.DataFrame(columns=cols).to_html(classes="table table-striped", index=False)

    data = [[p["name"], p["phone"], p["gender"] or "", p["age"] or "", p["address"] or ""] for p in patients]
    df = pd.DataFrame(data, columns=cols)
    return df.to_html(classes="table table-striped", index=False)


def get_patient_for_edit(patient_id):
    """Load patient data into edit form by patient_id."""
    if not patient_id:
        return "", "", None, None, ""
    service = get_service()
    patient = service.get_patient(patient_id)
    service.db.close()
    if not patient:
        return "", "", None, None, ""
    return (
        patient["name"] or "",
        patient["phone"] or "",
        patient["gender"],
        patient["age"],
        patient["address"] or "",
    )


def patient_tab_ui():
    # State stores the currently selected patient_id for editing
    selected_patient_id = gr.State(None)

    with gr.Row():
        with gr.Column(scale=1):
            # Patient selector for editing
            gr.Markdown("### 選取病患以新增或修改")
            edit_patient_dropdown = gr.Dropdown(label="選擇病患（修改用）", choices=[], allow_custom_value=False)
            load_patient_btn = gr.Button("載入資料", size="sm")

            gr.Markdown("---")
            gr.Markdown("### 病患資料")
            name_input = gr.Textbox(label="姓名 *")
            phone_input = gr.Textbox(label="電話 *")
            gender_input = gr.Radio(["男", "女", "其他"], label="性別")
            age_input = gr.Number(label="年齡", precision=0)
            address_input = gr.Textbox(label="地址", lines=2)

            with gr.Row():
                create_btn = gr.Button("新增病患", variant="primary")
                update_btn = gr.Button("儲存修改", variant="secondary")
                delete_btn = gr.Button("刪除病患", variant="stop")

            status_output = gr.Markdown("")

        with gr.Column(scale=2):
            gr.Markdown("### 病患名單")
            patient_list = gr.HTML(
                value=pd.DataFrame(columns=["姓名", "電話", "性別", "年齡", "地址"]).to_html(
                    classes="table table-striped", index=False
                )
            )
            refresh_btn = gr.Button("重新整理")

    def refresh_edit_dropdown():
        service = get_service()
        patients = service.list_patients()
        service.db.close()
        choices = [(f"{p['name']} ({p['phone']})", p["id"]) for p in patients]
        return gr.update(choices=choices)

    def load_for_edit(patient_id):
        name, phone, gender, age, address = get_patient_for_edit(patient_id)
        return patient_id, name, phone, gender, age, address

    create_btn.click(
        create_patient_ui,
        inputs=[name_input, phone_input, gender_input, age_input, address_input],
        outputs=[status_output, patient_list],
    )
    create_btn.click(refresh_edit_dropdown, inputs=[], outputs=[edit_patient_dropdown])

    load_patient_btn.click(
        load_for_edit,
        inputs=[edit_patient_dropdown],
        outputs=[selected_patient_id, name_input, phone_input, gender_input, age_input, address_input],
    )

    update_btn.click(
        update_patient_ui,
        inputs=[selected_patient_id, name_input, phone_input, gender_input, age_input, address_input],
        outputs=[status_output, patient_list],
    )
    update_btn.click(refresh_edit_dropdown, inputs=[], outputs=[edit_patient_dropdown])

    delete_btn.click(
        delete_patient_ui,
        inputs=[selected_patient_id],
        outputs=[status_output, patient_list],
    )
    delete_btn.click(refresh_edit_dropdown, inputs=[], outputs=[edit_patient_dropdown])

    refresh_btn.click(refresh_patient_list, inputs=[], outputs=[patient_list])
    refresh_btn.click(refresh_edit_dropdown, inputs=[], outputs=[edit_patient_dropdown])

    return patient_list, edit_patient_dropdown
