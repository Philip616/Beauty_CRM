import cv2
import numpy as np
import os

def preprocess_skin_image(image_path: str, output_path: str) -> dict:
    """
    Applies CLAHE (Contrast Limited Adaptive Histogram Equalization) and glare reduction
    Returns a dictionary of simple extracted metrics (e.g. brightness, contrast before/after).
    """
    if not os.path.exists(image_path):
        raise FileNotFoundError(f"Image not found: {image_path}")

    # Read image
    img = cv2.imread(image_path)
    if img is None:
        raise ValueError(f"Could not read image: {image_path}")

    # Convert to LAB color space for CLAHE
    lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB)
    l, a, b = cv2.split(lab)

    # Calculate initial metrics
    initial_brightness = np.mean(l)
    initial_contrast = np.std(l)

    # Apply CLAHE to L-channel
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    cl = clahe.apply(l)

    # Simple glare reduction: threshold high intensity pixels and inpaint or just reduce their intensity
    cl[cl > 240] = 240

    # Calculate final metrics
    final_brightness = np.mean(cl)
    final_contrast = np.std(cl)

    # Merge channels and convert back to BGR
    limg = cv2.merge((cl, a, b))
    processed_img = cv2.cvtColor(limg, cv2.COLOR_LAB2BGR)

    # Save processed image
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    cv2.imwrite(output_path, processed_img)

    return {
        "initial_brightness": float(initial_brightness),
        "initial_contrast": float(initial_contrast),
        "final_brightness": float(final_brightness),
        "final_contrast": float(final_contrast),
        "glare_reduced": True
    }
