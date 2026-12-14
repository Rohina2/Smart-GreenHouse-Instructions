"""Make the printable product identity for one unit: device label + quick-start card.

    pip install "qrcode[pil]" reportlab svglib
    python docs/product/make_print_materials.py --device-id gh-0001

Writes docs/product/label-<id>.pdf and quick-start-<id>.pdf (print at 100 %, no scaling).
"""
import argparse
from pathlib import Path

import qrcode
from reportlab.graphics import renderPDF
from reportlab.lib.colors import HexColor, white
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas
from svglib.svglib import svg2rlg

PRODUCT = "RD Smart GreenHouse"
TAGLINE = "Self-watering, self-ventilating, cloud-connected greenhouse"
GUIDE_URL = "https://github.com/Rohina2/Smart-GreenHouse-Instructions"   # same link as the team's printed QR
GREEN, OLIVE, LIGHT = HexColor("#173F35"), HexColor("#8C8B45"), HexColor("#EEF2EC")

HERE = Path(__file__).resolve().parent
LOGO_SVG = HERE.parent / "img" / "logo.svg"

WHAT_IT_DOES = ("A Raspberry Pi 5 greenhouse kit that measures soil moisture and air temperature, "
                "waters and ventilates automatically, and sends its readings to AWS IoT Core "
                "for live Grafana monitoring and historical analysis.")

# The team's kit list (from the first printed quick-start card).
CONTENTS = [
    "Raspberry Pi 5 kit",
    "MCP3008 ADC module",
    "Soil moisture sensor",
    "Temperature sensor (NTC thermistor)",
    "5V relay module",
    "Water pump and tubing",
    "Fan and motor driver",
    "Jumper wires and breadboard",
    "Greenhouse enclosure",
    "Water reservoir, soil and plant",
]

BEFORE_POWERING_ON = [
    "Keep water away from the Raspberry Pi and exposed electronics.",
    "Use the correct power supply for the Pi, pump and fan.",
    "Check the wiring and the common ground before switching on.",
    "Never run the pump dry.",
]

# The five steps required by the brief (HW-04).
STEPS = [
    ("Place the unit", "On a flat surface, out of direct sunlight, near a power outlet and within Wi-Fi range."),
    ("Fill the reservoir", "Fill it with water up to the marked line."),
    ("Plug in both adapters", "First the Raspberry Pi, then the pump supply."),
    ("Provision it from the README", "Scan the QR code and follow the set-up guide with the Device ID above. "
                                     "One CloudFormation stack creates the whole cloud side."),
    ("Open the dashboard", "Open the Grafana URL given at the end of the provisioning "
                           "and watch your greenhouse live."),
]

AUTOMATIC_OPERATION = [
    ("Every 5 seconds:", "the Pi reads the sensors, applies the control rules and sends the readings to the cloud."),
    ("Soil moisture:", "below 25 %: pump 3 s;  25-50 %: pump 1 s;  otherwise off.  Pump cooldown: 60 s."),
    ("Temperature:", "below 24 °C: fan off;  24-28 °C: fan 2 s;  28 °C or above: fan 3 s."),
    ("Alarms:", "TEMP_HIGH at 27 °C (clears at 25 °C);  SOIL_LOW below 25 % (clears at 30 %)."),
]

FOOTER = "Champlain College · Academic Smart Greenhouse Project"


def draw_logo(c, x, y, height):
    """Draw the vector logo with its bottom-left corner at (x, y)."""
    d = svg2rlg(str(LOGO_SVG))
    s = height / d.height
    d.scale(s, s)
    d.width, d.height = d.width * s, d.height * s
    renderPDF.draw(d, c, x, y)
    return d.width


def qr_image(url):
    q = qrcode.QRCode(border=1, box_size=10, error_correction=qrcode.constants.ERROR_CORRECT_M)
    q.add_data(url)
    q.make(fit=True)
    return ImageReader(q.make_image(fill_color="#173F35", back_color="white").get_image())


def wrap(c, text, font, size, width):
    """Split text into lines that fit width."""
    lines, line = [], ""
    for word in text.split():
        trial = f"{line} {word}".strip()
        if c.stringWidth(trial, font, size) <= width:
            line = trial
        else:
            lines.append(line)
            line = word
    return lines + [line]


def make_label(device_id, out):
    """90 x 50 mm label for the greenhouse: logo, name, Device ID, QR."""
    W, H = 90 * mm, 50 * mm
    c = canvas.Canvas(str(out), pagesize=(W, H))
    c.setTitle(f"{PRODUCT} label {device_id}")
    c.setStrokeColor(GREEN)
    c.setLineWidth(1.2)
    c.roundRect(1.5 * mm, 1.5 * mm, W - 3 * mm, H - 3 * mm, 3 * mm)

    draw_logo(c, 5 * mm, H - 21 * mm, 15 * mm)
    c.setFillColor(GREEN)
    c.setFont("Helvetica-Bold", 12)
    c.drawString(25 * mm, H - 10 * mm, "RD Smart")
    c.drawString(25 * mm, H - 15.5 * mm, "GreenHouse")

    c.setFont("Helvetica", 7)
    c.drawString(5 * mm, 20 * mm, "DEVICE ID")
    c.setFont("Helvetica-Bold", 20)
    c.drawString(5 * mm, 12 * mm, device_id)
    c.setFont("Helvetica", 6)
    c.setFillColor(OLIVE)
    c.drawString(5 * mm, 6 * mm, "Set-up guide: scan the code")

    c.drawImage(qr_image(GUIDE_URL), W - 28 * mm, 5 * mm, 23 * mm, 23 * mm)
    c.showPage()
    c.save()


def make_card(device_id, out):
    """One-page (US Letter) quick-start card."""
    W, H = letter
    M = 15 * mm
    c = canvas.Canvas(str(out), pagesize=letter)
    c.setTitle(f"{PRODUCT} quick-start {device_id}")

    def heading(x, y, text):
        c.setFillColor(GREEN)
        c.setFont("Helvetica-Bold", 12.5)
        c.drawString(x, y, text)
        c.setStrokeColor(OLIVE)
        c.setLineWidth(0.8)
        c.line(x, y - 2 * mm, x + 18 * mm, y - 2 * mm)

    def bullets(x, y, items, width, size=9.2, gap=4.3 * mm):
        for item in items:
            lines = wrap(c, item, "Helvetica", size, width - 5 * mm)
            c.setFillColor(OLIVE)
            c.circle(x + 1.6 * mm, y + 1.1 * mm, 0.9 * mm, stroke=0, fill=1)
            c.setFillColor(GREEN)
            c.setFont("Helvetica", size)
            for i, line in enumerate(lines):
                c.drawString(x + 5 * mm, y - i * 3.9 * mm, line)
            y -= gap + (len(lines) - 1) * 3.9 * mm
        return y

    # Header band: logo, name, tagline, what it does
    band = 50 * mm
    c.setFillColor(LIGHT)
    c.rect(0, H - band, W, band, stroke=0, fill=1)
    draw_logo(c, M, H - 33 * mm, 24 * mm)
    tx = M + 33 * mm
    c.setFillColor(GREEN)
    c.setFont("Helvetica-Bold", 24)
    c.drawString(tx, H - 17 * mm, PRODUCT)
    c.setFont("Helvetica", 10)
    c.setFillColor(OLIVE)
    c.drawString(tx, H - 23.5 * mm, TAGLINE)
    c.setFillColor(GREEN)
    c.setFont("Helvetica-Bold", 10)
    c.drawString(tx, H - 30 * mm, "QUICK-START CARD  |  AUTOMATED MONITORING & CARE")
    c.setFont("Helvetica", 9)
    for i, line in enumerate(wrap(c, "What it does: " + WHAT_IT_DOES, "Helvetica", 9, W - 2 * M)):
        c.drawString(M, H - 40 * mm - i * 4 * mm, line)

    # Device ID + QR
    top = H - band - 6 * mm
    box_h = 36 * mm
    c.setStrokeColor(GREEN)
    c.setLineWidth(1.4)
    c.roundRect(M, top - box_h, W - 2 * M, box_h, 4 * mm)
    c.setFillColor(GREEN)
    c.setFont("Helvetica", 9.5)
    c.drawString(M + 7 * mm, top - 10 * mm, "YOUR DEVICE ID")
    c.setFont("Helvetica-Bold", 30)
    c.drawString(M + 7 * mm, top - 22 * mm, device_id)
    c.setFont("Helvetica", 8.5)
    for i, line in enumerate(wrap(c, "Every cloud resource of this unit is created from this ID. "
                                     "It is also printed on the label of the greenhouse.",
                                  "Helvetica", 8.5, 92 * mm)):
        c.drawString(M + 7 * mm, top - 28.5 * mm - i * 3.8 * mm, line)
    qr = 30 * mm
    c.drawImage(qr_image(GUIDE_URL), W - M - qr - 4 * mm, top - box_h + 3 * mm, qr, qr)
    c.setFont("Helvetica-Bold", 7.5)
    c.drawRightString(W - M - qr - 7 * mm, top - box_h + 10 * mm, "SCAN FOR FULL SET-UP")
    c.drawRightString(W - M - qr - 7 * mm, top - box_h + 6.5 * mm, "AND TROUBLESHOOTING")

    # Two columns
    col_top = top - box_h - 10 * mm
    gutter = 8 * mm
    col_w = (W - 2 * M - gutter) / 2
    lx, rx = M, M + col_w + gutter

    # Left: in the box, before powering on
    heading(lx, col_top, "In the box")
    y = bullets(lx, col_top - 8 * mm, CONTENTS, col_w)
    y -= 4 * mm
    heading(lx, y, "Before powering on")
    left_end = bullets(lx, y - 8 * mm, BEFORE_POWERING_ON, col_w)

    # Right: the five steps
    heading(rx, col_top, "Get started in 5 steps")
    y = col_top - 9 * mm
    text_w = col_w - 10 * mm
    for n, (title, body) in enumerate(STEPS, 1):
        c.setFillColor(GREEN)
        c.circle(rx + 3.3 * mm, y + 1.2 * mm, 3.3 * mm, stroke=0, fill=1)
        c.setFillColor(white)
        c.setFont("Helvetica-Bold", 9.5)
        c.drawCentredString(rx + 3.3 * mm, y - 0.2 * mm, str(n))
        c.setFillColor(GREEN)
        c.setFont("Helvetica-Bold", 10.5)
        c.drawString(rx + 10 * mm, y + 0.4 * mm, title)
        c.setFont("Helvetica", 9)
        lines = wrap(c, body, "Helvetica", 9, text_w)
        for i, line in enumerate(lines):
            c.drawString(rx + 10 * mm, y - 4.3 * mm - i * 3.9 * mm, line)
        y -= 9.5 * mm + len(lines) * 3.9 * mm
    right_end = y

    # Automatic operation (full width)
    y = min(left_end, right_end) - 4 * mm
    box_h = 31 * mm
    c.setFillColor(LIGHT)
    c.roundRect(M, y - box_h, W - 2 * M, box_h, 3 * mm, stroke=0, fill=1)
    heading(M + 5 * mm, y - 7 * mm, "Automatic operation")
    ly = y - 14 * mm
    for label, text in AUTOMATIC_OPERATION:
        c.setFillColor(GREEN)
        c.setFont("Helvetica-Bold", 9)
        c.drawString(M + 5 * mm, ly, label)
        c.setFont("Helvetica", 9)
        c.drawString(M + 33 * mm, ly, text)
        ly -= 4.4 * mm

    # Footer
    c.setStrokeColor(OLIVE)
    c.setLineWidth(0.6)
    c.line(M, 16 * mm, W - M, 16 * mm)
    c.setFillColor(GREEN)
    c.setFont("Helvetica", 8)
    c.drawString(M, 11.5 * mm, f"{FOOTER}  |  Device ID: {device_id}  |  Keep this card with the kit.")
    c.drawString(M, 7.5 * mm, "Full instructions and troubleshooting: scan the QR code.")
    c.showPage()
    c.save()


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--device-id", default="gh-0001")
    ap.add_argument("--out-dir", default=str(HERE))
    a = ap.parse_args()
    out = Path(a.out_dir)
    make_label(a.device_id, out / f"label-{a.device_id}.pdf")
    make_card(a.device_id, out / f"quick-start-{a.device_id}.pdf")
    print("wrote", out / f"label-{a.device_id}.pdf", "and", out / f"quick-start-{a.device_id}.pdf")


if __name__ == "__main__":
    main()
