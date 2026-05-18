import os
from typing import Optional

import PIL.Image
from dotenv import load_dotenv
from google import genai

# 安全機制：載入 .env 變數（如 GOOGLE_API_KEY）
load_dotenv()

# ── CV 指標元數據：(中文名稱, 單位/量測說明, 臨床參考範圍) ──────────────────
_PATH_KEYS = {"melanin_map_path", "hemoglobin_map_path"}

_METRIC_META: dict[str, tuple[str, str, str]] = {
    "initial_brightness": (
        "初始亮度",
        "0–255，越高越亮",
        "建議 100–160；>200 過曝，<60 過暗，均影響分析準確性",
    ),
    "initial_contrast": (
        "初始對比度",
        "標準差，越高細節越豐富",
        "正常皮膚影像約 20–50；過低代表影像偏平淡",
    ),
    "final_brightness": (
        "CLAHE 處理後亮度",
        "0–255",
        "理想範圍 110–170；相較初始亮度偏高屬正常（CLAHE 增強效果）",
    ),
    "final_contrast": (
        "CLAHE 處理後對比度",
        "標準差",
        "應高於初始對比度；若增幅 <5 代表原圖已夠清晰",
    ),
    "glare_reduced": (
        "已執行光暈抑制",
        "是/否",
        "所有影像均通過亮點壓制步驟（固定為是）",
    ),
    "redness_index": (
        "紅斑指數（血紅素 L*a*b* 代理）",
        "L*a*b* a* 通道均值，中性值 ≈ 128",
        "a* >135 明顯泛紅/血管擴張；115–135 正常；<115 偏蒼白",
    ),
    "pigmentation_index": (
        "色素沉著指數（黑色素 L*a*b* 代理）",
        "255 − 平均亮度，0–255",
        "<80 膚色較白；80–140 正常；>140 色素明顯沉著/斑點",
    ),
    "yellowness_index": (
        "黃化指數（類胡蘿蔔素）",
        "L*a*b* b* 通道均值，中性值 ≈ 128",
        "b* >138 偏黃（疲勞/肝因素）；<120 偏藍冷色調",
    ),
    "melanin_concentration": (
        "黑色素濃度（FastICA）",
        "RMS 強度，相對值（無單位）",
        "越高代表黑色素成分越強；建議跨時間趨勢比較，勿以絕對值判斷",
    ),
    "hemoglobin_concentration": (
        "血紅素濃度（FastICA）",
        "RMS 強度，相對值（無單位）",
        "越高代表微血管擴張或血流旺盛；紅斑肌膚通常此值明顯偏高",
    ),
    "melanin_uniformity": (
        "黑色素均勻度（FastICA）",
        "分布標準差，越低越均勻",
        "<0.05 均勻；0.05–0.15 有局部斑點；>0.15 色斑集中明顯",
    ),
    "ica_iterations": (
        "FastICA 收斂迭代次數",
        "次，建議 <200",
        "<100 收斂良好；>200 影像雜訊高或特徵不明顯，結果可信度較低",
    ),
    "error": (
        "前處理錯誤",
        "",
        "影像前處理異常，請確認照片格式與品質",
    ),
    "chromophore_error": (
        "色素分離錯誤",
        "",
        "FastICA 分析異常，黑色素/血紅素指標不可用",
    ),
}


def _build_cv_metrics_block(cv_metrics: dict) -> str:
    """
    將 cv_metrics 轉換成給 LLM 閱讀的結構化文字區塊。
    每個指標包含：中文名稱、英文 key、數值、量測說明、臨床參考範圍。
    """
    if not cv_metrics:
        return ""

    lines = ["=== 電腦視覺（CV）量化分析結果 ==="]
    lines.append(
        "以下指標由 OpenCV 影像前處理（CLAHE 增強、光暈抑制）"
        "與 FastICA Beer-Lambert 色素分離演算法自動計算，"
        "請結合視覺觀察與臨床脈絡進行綜合判斷。\n"
    )

    for key, value in cv_metrics.items():
        if key in _PATH_KEYS:
            continue  # 略過路徑欄位

        if key in _METRIC_META:
            label, unit, hint = _METRIC_META[key]
            if isinstance(value, bool):
                display_val = "是" if value else "否"
            elif isinstance(value, float):
                display_val = f"{value:.4f}"
            else:
                display_val = str(value)

            unit_str = f"  單位/量測：{unit}" if unit else ""
            lines.append(f"【{label}】（{key}）")
            lines.append(f"  數值：{display_val}{unit_str}")
            lines.append(f"  臨床參考：{hint}")
            lines.append("")
        else:
            lines.append(f"【{key}】數值：{value}\n")

    return "\n".join(lines)


def analyze_skin_with_llm(
    image_path: str,
    additional_context: str = "",
    cv_metrics: Optional[dict] = None,
) -> str:
    """
    Sends the image, CV metrics, and optional context to Google GenAI for skin analysis.

    Args:
        image_path: Path to the preprocessed skin image.
        additional_context: Free-text clinical notes (e.g., patient notes).
        cv_metrics: Dict of quantitative CV metrics from preprocess_skin_image
                    and compute_chromophore_maps. Will be formatted and injected
                    into the prompt to provide objective reference data.
    """
    api_key = os.environ.get("GOOGLE_API_KEY")
    if not api_key:
        return "Error: GOOGLE_API_KEY environment variable not set. Please set it in .env file."

    try:
        client = genai.Client(api_key=api_key)

        if not os.path.exists(image_path):
            return "Error: Image file not found."

        image = PIL.Image.open(image_path)

        prompt = (
            "你是一位專業的皮膚科醫師助理，擅長結合影像視覺觀察與量化數據進行皮膚狀況評估。\n"
            "請分析以下提供的臉部皮膚影像，並搭配電腦視覺量化指標進行綜合判讀。\n\n"
            "分析時請涵蓋：\n"
            "1. 整體皮膚狀況（膚質、紋理、毛孔）\n"
            "2. 色素分布（斑點、均勻度、色素沉著）\n"
            "3. 血管狀態（泛紅、紅斑、微血管擴張）\n"
            "4. 量化指標解讀：結合下方 CV 指標說明，指出哪些數值偏離參考範圍及其臨床意義\n"
            "5. 建議的護膚方向或後續觀察重點\n\n"
            "請以繁體中文撰寫，語氣專業但易於非醫療背景人員理解。\n"
        )

        # Inject CV metrics block
        if cv_metrics:
            cv_block = _build_cv_metrics_block(cv_metrics)
            if cv_block:
                prompt += f"\n{cv_block}\n"

        # Inject patient notes
        if additional_context:
            prompt += f"\n=== 病患備註 ===\n{additional_context}\n"

        response = client.models.generate_content(
            model="gemini-3.1-flash-lite", contents=[prompt, image]
        )

        return response.text
    except Exception as e:
        return f"Error analyzing image with LLM: {str(e)}"
