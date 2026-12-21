"""Create the three sample PDFs."""

import sys
from pathlib import Path

from arabic_reshaper import reshape
from bidi.algorithm import get_display
from PIL import Image, ImageDraw, ImageFont
from reportlab.pdfgen import canvas

OUT = Path(__file__).resolve().parents[1] / "tests/fixtures/pdfs"
OUT.mkdir(parents=True, exist_ok=True)

pdf = canvas.Canvas(str(OUT / "text_sample.pdf"))
pdf.drawString(72, 750, "Tender Notice: Supply of office equipment.")
pdf.drawString(72, 730, "Bids close on 15 January 2027 at 11:00.")
pdf.save()


def image_pdf(name, text, font_path):
    image = Image.new("RGB", (1240, 1754), "white")
    font = ImageFont.truetype(font_path, 48, layout_engine=ImageFont.Layout.BASIC)
    ImageDraw.Draw(image).text((1140, 150), text, font=font, fill="black", anchor="ra")
    image.save(OUT / name, resolution=150)


latin, urdu = sys.argv[1], sys.argv[2]
image_pdf("scanned_sample.pdf", "Tender Notice: Road repair works", latin)
image_pdf("urdu_sample.pdf", get_display(reshape("ٹینڈر نوٹس: سڑک کی مرمت")), urdu)
