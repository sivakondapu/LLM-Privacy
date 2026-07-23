"""
presidio-image-redactor — redacts PII found inside images.

Since we don't have a real scanned document handy, this script first
synthesizes one: a plain image with a few lines of "form" text (name,
email, phone, SSN) drawn on it with Pillow. It's saved to data/, then
run through ImageRedactorEngine (which OCRs the image with Tesseract,
runs presidio-analyzer on the extracted text, and paints black boxes
over the PII). The redacted result is also saved to data/ for
side-by-side comparison.

Requires the Tesseract OCR binary to be installed and on PATH
(https://github.com/UB-Mannheim/tesseract/wiki on Windows).

Run: python src/03_presidio_image_redactor_demo.py
"""

import shutil
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

DATA_DIR = Path(__file__).resolve().parent.parent / "data"

FORM_LINES = [
    "Patient Intake Form",
    "",
    "Name: Sarah Connor",
    "Email: sarah.connor@example.com",
    "Phone: 415-555-0132",
    "SSN: 219-09-9999",
    "Address: 1200 Cyberdyne Way, Los Angeles, CA",
]


def _configure_tesseract() -> None:
    """Point pytesseract at the Tesseract binary if it isn't already on PATH."""
    import pytesseract

    if shutil.which("tesseract"):
        return
    default_win_path = Path(r"C:\Program Files\Tesseract-OCR\tesseract.exe")
    if default_win_path.exists():
        pytesseract.pytesseract.tesseract_cmd = str(default_win_path)


def make_synthetic_form(path: Path) -> None:
    img = Image.new("RGB", (700, 320), color="white")
    draw = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype("arial.ttf", 24)
    except OSError:
        font = ImageFont.load_default()

    y = 20
    for line in FORM_LINES:
        draw.text((20, y), line, fill="black", font=font)
        y += 38

    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path)


def main() -> None:
    _configure_tesseract()

    from presidio_image_redactor import ImageRedactorEngine

    source_path = DATA_DIR / "synthetic_form.png"
    redacted_path = DATA_DIR / "synthetic_form_redacted.png"

    make_synthetic_form(source_path)
    print(f"Created synthetic form image: {source_path}")

    engine = ImageRedactorEngine()
    image = Image.open(source_path)
    redacted_image = engine.redact(image, fill=(0, 0, 0))
    redacted_image.save(redacted_path)

    print(f"Saved redacted image: {redacted_path}")
    print("Open both PNGs in data/ to compare before/after.")


if __name__ == "__main__":
    main()
