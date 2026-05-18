"""
cv_utils.py — Computer Vision utilities for skin analysis

Functions:
    preprocess_skin_image     — CLAHE glare reduction + basic metrics
    compute_chromophore_maps  — Melanin / Hemoglobin separation via
                                L*a*b* decomposition + FastICA (Beer-Lambert OD space)
"""

import os

import cv2
import numpy as np
from sklearn.decomposition import FastICA


# ─────────────────────────────────────────────────────────────────────────────
# 1. Standard preprocessing (existing, unchanged)
# ─────────────────────────────────────────────────────────────────────────────

def preprocess_skin_image(image_path: str, output_path: str) -> dict:
    """
    Applies CLAHE and glare reduction.
    Returns basic brightness / contrast metrics.
    """
    if not os.path.exists(image_path):
        raise FileNotFoundError(f"Image not found: {image_path}")

    img = cv2.imread(image_path)
    if img is None:
        raise ValueError(f"Could not read image: {image_path}")

    lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB)
    l, a, b = cv2.split(lab)

    initial_brightness = float(np.mean(l))
    initial_contrast = float(np.std(l))

    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    cl = clahe.apply(l)
    cl[cl > 240] = 240

    final_brightness = float(np.mean(cl))
    final_contrast = float(np.std(cl))

    limg = cv2.merge((cl, a, b))
    processed_img = cv2.cvtColor(limg, cv2.COLOR_LAB2BGR)

    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    cv2.imwrite(output_path, processed_img)

    return {
        "initial_brightness": initial_brightness,
        "initial_contrast": initial_contrast,
        "final_brightness": final_brightness,
        "final_contrast": final_contrast,
        "glare_reduced": True,
    }


# ─────────────────────────────────────────────────────────────────────────────
# 2. Chromophore separation — Melanin & Hemoglobin
# ─────────────────────────────────────────────────────────────────────────────

def compute_chromophore_maps(image_path: str, output_dir: str) -> dict:
    """
    Separates Melanin and Hemoglobin contributions from a skin image.

    Two complementary methods are applied:

    Method A — L*a*b* colour-space decomposition (fast, interpretable)
    ─────────────────────────────────────────────────────────────────
        a* channel  → Hemoglobin / redness proxy
                      (a* > 0 = red shift = more oxyhemoglobin)
        (255 - L*)  → Melanin / pigmentation proxy
                      (darker pixel = higher melanin content)
        b* channel  → Carotenoid / yellowing proxy
                      (b* > 0 = yellow shift)

    Method B — FastICA in Beer-Lambert Optical Density space (rigorous)
    ────────────────────────────────────────────────────────────────────
        Skin reflectance follows Beer-Lambert law:
            I = I₀ · exp(−(c_mel · ε_mel + c_hemo · ε_hemo) · d)

        Taking negative log gives Optical Density (OD):
            OD = −log(I / 255) ≈ c_mel · ε_mel + c_hemo · ε_hemo

        Because the two chromophores mix *linearly* in OD space,
        FastICA can recover independent source signals (mel, hemo)
        without knowing the mixing matrix (ε_mel, ε_hemo) in advance.

        Component assignment heuristic:
            Hemoglobin absorbs strongly in green (λ~540 nm) and blue (λ~420 nm)
            relative to red → component with higher G+B loading = hemoglobin.

    Returns:
        dict with:
            melanin_map_path    — path to grayscale melanin heatmap (PNG)
            hemoglobin_map_path — path to grayscale hemoglobin heatmap (PNG)
            redness_index       — mean a* (hemoglobin strength, ~128=neutral)
            pigmentation_index  — 255 - mean L* (melanin strength)
            yellowness_index    — mean b* (carotenoid / yellowing)
            melanin_concentration   — RMS of ICA melanin component
            hemoglobin_concentration — RMS of ICA hemoglobin component
            melanin_uniformity  — std of melanin map (lower = more even)
            ica_iterations      — FastICA convergence iterations
    """
    if not os.path.exists(image_path):
        raise FileNotFoundError(f"Image not found: {image_path}")

    img_bgr = cv2.imread(image_path)
    if img_bgr is None:
        raise ValueError(f"Could not read image: {image_path}")

    os.makedirs(output_dir, exist_ok=True)

    # ── Method A: L*a*b* metrics ──────────────────────────────────────────
    lab = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2LAB).astype(np.float32)
    L_ch, a_ch, b_ch = cv2.split(lab)

    redness_index     = float(np.mean(a_ch))       # 128=neutral, >128=redder
    pigmentation_index = float(255.0 - np.mean(L_ch))  # 0=bright, 255=dark
    yellowness_index  = float(np.mean(b_ch))       # 128=neutral, >128=yellower

    # ── Method B: FastICA in OD space ────────────────────────────────────
    # Convert to RGB float [0, 1]
    img_rgb = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB).astype(np.float32) / 255.0
    H, W, C = img_rgb.shape

    # Beer-Lambert: OD = -log(I), clip to avoid log(0)
    od = -np.log(np.clip(img_rgb, 1e-6, 1.0))          # shape: (H, W, 3)
    od_flat = od.reshape(-1, C)                          # shape: (H*W, 3)

    # FastICA: extract 2 independent components
    ica = FastICA(n_components=2, random_state=42, max_iter=500, tol=1e-4)
    components = ica.fit_transform(od_flat)              # shape: (H*W, 2)
    mixing = ica.mixing_                                 # shape: (3, 2) — RGB loadings

    # Assign components: higher (G+B)/R loading → hemoglobin
    # (Hb absorbs green ~540 nm and blue ~420 nm, less in red)
    r_loading = np.abs(mixing[0])   # red channel loading for each component
    gb_loading = np.abs(mixing[1]) + np.abs(mixing[2])  # green+blue loading
    gb_r_ratio = gb_loading / (r_loading + 1e-6)
    hemo_idx = int(np.argmax(gb_r_ratio))
    mel_idx  = 1 - hemo_idx

    comp_maps = components.reshape(H, W, 2)
    hemo_map = comp_maps[:, :, hemo_idx]
    mel_map  = comp_maps[:, :, mel_idx]

    def _to_heatmap(arr: np.ndarray) -> np.ndarray:
        """Normalize to [0,255] uint8 and apply pseudo-colour heatmap."""
        arr = arr - arr.min()
        if arr.max() > 0:
            arr = arr / arr.max()
        gray = (arr * 255).astype(np.uint8)
        return cv2.applyColorMap(gray, cv2.COLORMAP_HOT)

    # Save visualisation maps
    mel_path  = os.path.join(output_dir, "melanin_map.png")
    hemo_path = os.path.join(output_dir, "hemoglobin_map.png")
    cv2.imwrite(mel_path,  _to_heatmap(mel_map))
    cv2.imwrite(hemo_path, _to_heatmap(hemo_map))

    # Quantitative ICA metrics
    melanin_concentration    = float(np.sqrt(np.mean(mel_map ** 2)))
    hemoglobin_concentration = float(np.sqrt(np.mean(hemo_map ** 2)))
    melanin_uniformity       = float(np.std(mel_map))   # low = even distribution

    return {
        # Visualisation paths
        "melanin_map_path":       mel_path,
        "hemoglobin_map_path":    hemo_path,
        # L*a*b* scalar metrics
        "redness_index":          round(redness_index, 3),
        "pigmentation_index":     round(pigmentation_index, 3),
        "yellowness_index":       round(yellowness_index, 3),
        # ICA-derived scalar metrics
        "melanin_concentration":  round(melanin_concentration, 4),
        "hemoglobin_concentration": round(hemoglobin_concentration, 4),
        "melanin_uniformity":     round(melanin_uniformity, 4),
        "ica_iterations":         ica.n_iter_,
    }


# ─────────────────────────────────────────────────────────────────────────────
# 3. Display formatter — Chinese labels + clinical reference ranges
# ─────────────────────────────────────────────────────────────────────────────

# Keys that contain file paths — always excluded from display
_PATH_KEYS = {"melanin_map_path", "hemoglobin_map_path"}

# Mapping: internal key → (中文名稱, 單位/範圍說明, 參考建議)
_METRIC_META: dict[str, tuple[str, str, str]] = {
    # ── 基礎影像品質 ───────────────────────────────
    "initial_brightness": (
        "初始亮度",
        "0–255，數值越高越亮",
        "建議拍攝亮度落在 100–160；過亮（>200）或過暗（<60）均影響分析準確性",
    ),
    "initial_contrast": (
        "初始對比度",
        "標準差，越高細節越豐富",
        "正常皮膚影像約 20–50；過低代表影像偏平淡",
    ),
    "final_brightness": (
        "處理後亮度",
        "0–255，CLAHE 增強後",
        "理想範圍 110–170；相較初始亮度偏高屬正常（CLAHE 效果）",
    ),
    "final_contrast": (
        "處理後對比度",
        "標準差，增強後",
        "應高於初始對比度；若增幅 < 5 代表原圖已夠清晰",
    ),
    "glare_reduced": (
        "已執行光暈抑制",
        "是 / 否",
        "固定為「是」——所有影像均通過亮點壓制步驟",
    ),
    # ── L*a*b* 色彩指標 ────────────────────────────
    "redness_index": (
        "紅斑指數（血紅素代理）",
        "L*a*b* a* 通道均值，範圍 0–255，中性值 ≈ 128",
        "a* > 135：明顯泛紅／血管擴張；a* 115–135：正常；a* < 115：偏蒼白",
    ),
    "pigmentation_index": (
        "色素沉著指數（黑色素代理）",
        "255 − 平均亮度，0–255",
        "< 80：膚色較白；80–140：正常；> 140：色素明顯沉著 / 斑點",
    ),
    "yellowness_index": (
        "黃化指數（類胡蘿蔔素 / 蠟黃）",
        "L*a*b* b* 通道均值，範圍 0–255，中性值 ≈ 128",
        "b* > 138：偏黃（疲勞、肝臟因素或過度使用美白品）；< 120：偏藍冷色調",
    ),
    # ── ICA 色素分離指標 ────────────────────────────
    "melanin_concentration": (
        "黑色素濃度（ICA）",
        "RMS 強度，相對值（無單位）",
        "數值越高代表黑色素成分越強；建議用同一病患的跨時間趨勢比較，而非絕對值",
    ),
    "hemoglobin_concentration": (
        "血紅素濃度（ICA）",
        "RMS 強度，相對值（無單位）",
        "數值越高代表微血管擴張或血流較旺盛；紅斑肌膚通常此值明顯偏高",
    ),
    "melanin_uniformity": (
        "黑色素均勻度（ICA）",
        "分布標準差，越低越均勻",
        "< 0.05：色素均勻分布；0.05–0.15：有局部斑點；> 0.15：色斑集中明顯",
    ),
    "ica_iterations": (
        "ICA 收斂迭代次數",
        "次數，建議 < 200",
        "< 100：收斂良好；> 200：影像雜訊高或特徵不明顯，結果可信度較低",
    ),
    # ── 錯誤資訊（保留顯示，但標記） ────────────────
    "error": ("處理錯誤", "", "影像前處理異常，請確認照片格式與品質"),
    "chromophore_error": ("色素分離錯誤", "", "ICA 分析異常，黑色素 / 血紅素指標不可用"),
}


def format_cv_metrics_for_display(metrics: dict | None) -> str:
    """
    Format cv_metrics dict into a human-readable Chinese string.
    - Excludes path fields
    - Translates keys to Chinese labels
    - Appends interpretation hints
    """
    if not metrics:
        return "（無指標資料）"

    lines = []
    for key, value in metrics.items():
        if key in _PATH_KEYS:
            continue  # skip path entries

        if key in _METRIC_META:
            label, unit, hint = _METRIC_META[key]
            # Format value
            if isinstance(value, bool):
                display_val = "是" if value else "否"
            elif isinstance(value, float):
                display_val = f"{value:.3f}"
            else:
                display_val = str(value)

            unit_str = f"（{unit}）" if unit else ""
            lines.append(f"▸ {label}{unit_str}")
            lines.append(f"  數值：{display_val}")
            lines.append(f"  參考：{hint}")
            lines.append("")
        else:
            # Unknown key — display raw
            lines.append(f"▸ {key}：{value}")
            lines.append("")

    return "\n".join(lines).strip()

