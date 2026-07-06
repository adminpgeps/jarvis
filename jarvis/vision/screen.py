"""Screen capture, OCR, and simple UI element detection.

Heavy dependencies (mss, opencv, pytesseract) are optional and imported
lazily so the rest of JARVIS works without the vision extra installed.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any


def capture_screen(path: str | None = None, monitor: int = 1) -> str:
    """Capture the screen to a PNG file and return its path."""
    import mss
    import mss.tools

    target = path or str(Path.home() / ".jarvis" / "capture.png")
    Path(target).parent.mkdir(parents=True, exist_ok=True)
    with mss.mss() as sct:
        shot = sct.grab(sct.monitors[monitor])
        mss.tools.to_png(shot.rgb, shot.size, output=target)
    return target


def ocr_image(image_path: str) -> str:
    """Extract text from an image using Tesseract OCR."""
    import pytesseract
    from PIL import Image

    return pytesseract.image_to_string(Image.open(image_path))


def detect_ui_elements(image_path: str, min_area: int = 400) -> list[dict[str, Any]]:
    """Detect rectangular UI elements (buttons, inputs, panels) via contours."""
    import cv2

    image = cv2.imread(image_path)
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    edges = cv2.Canny(gray, 50, 150)
    contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    elements: list[dict[str, Any]] = []
    for contour in contours:
        x, y, w, h = cv2.boundingRect(contour)
        if w * h >= min_area:
            elements.append({"x": int(x), "y": int(y), "width": int(w), "height": int(h)})
    elements.sort(key=lambda e: (e["y"], e["x"]))
    return elements
