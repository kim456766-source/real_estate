"""PDF reports, branded: the logo at the top of every page, a faint logo watermark, and the copyright,
website and page number at the bottom. Built with ReportLab (pure Python, no system libraries)."""
from io import BytesIO

from django.conf import settings
from django.contrib.staticfiles import finders
from django.utils import timezone
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.platypus import KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

GREEN = colors.HexColor("#146c43")
LIGHT = colors.HexColor("#eef6f1")
GREY = colors.HexColor("#5f6b76")

_styles = getSampleStyleSheet()
TITLE = ParagraphStyle("tp-title", parent=_styles["Title"], fontSize=17, textColor=GREEN, alignment=0, spaceAfter=2)
SUB = ParagraphStyle("tp-sub", parent=_styles["Normal"], fontSize=9, textColor=GREY, spaceAfter=8)
H2 = ParagraphStyle("tp-h2", parent=_styles["Heading2"], fontSize=12, textColor=GREEN, spaceBefore=10, spaceAfter=4)
CELL = ParagraphStyle("tp-cell", parent=_styles["Normal"], fontSize=7.6, leading=9.2)
HEAD = ParagraphStyle("tp-head", parent=CELL, textColor=colors.white, fontName="Helvetica-Bold")


def _logo():
    path = finders.find("img/logo.png")
    return ImageReader(path) if path else None


def _brand(site_name, site_url):
    """Draws the logo, watermark and copyright footer on every page."""
    logo = _logo()

    def on_page(canvas, doc):
        w, h = doc.pagesize
        canvas.saveState()
        if logo:  # faint watermark in the middle of the page
            iw, ih = logo.getSize()
            ww = w * 0.45
            canvas.setFillAlpha(0.06)
            canvas.drawImage(logo, (w - ww) / 2, (h - ww * ih / iw) / 2, ww, ww * ih / iw, mask="auto")
            canvas.setFillAlpha(1)
            canvas.drawImage(logo, doc.leftMargin, h - 16 * mm, 26 * mm, 26 * mm * ih / iw, mask="auto")
        canvas.setFont("Helvetica-Bold", 10)
        canvas.setFillColor(GREEN)
        canvas.drawRightString(w - doc.rightMargin, h - 11 * mm, site_name)
        canvas.setFont("Helvetica", 7.5)
        canvas.setFillColor(GREY)
        canvas.drawRightString(w - doc.rightMargin, h - 15 * mm, site_url)
        canvas.setStrokeColor(GREEN)
        canvas.setLineWidth(1.2)
        canvas.line(doc.leftMargin, h - 18 * mm, w - doc.rightMargin, h - 18 * mm)
        # footer: copyright + page number
        canvas.setLineWidth(0.4)
        canvas.line(doc.leftMargin, 13 * mm, w - doc.rightMargin, 13 * mm)
        canvas.setFont("Helvetica", 7.5)
        canvas.drawString(doc.leftMargin, 9 * mm,
                          f"© {timezone.localdate().year} {site_name}. All rights reserved. Confidential: for internal use only.")
        canvas.drawRightString(w - doc.rightMargin, 9 * mm, f"{site_url}  ·  Page {doc.page}")
        canvas.restoreState()

    return on_page


def _table(header, rows, widths=None):
    data = [[Paragraph(str(h), HEAD) for h in header]]
    for r in rows:
        data.append([Paragraph(("" if v is None else str(v)).replace("&", "&amp;").replace("<", "&lt;"), CELL) for v in r])
    t = Table(data, colWidths=widths, repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), GREEN),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT]),
        ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#cfd8d3")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]))
    return t


def render_pdf(title, blocks, site_name, site_url, wide=False, generated_by=""):
    """`blocks`: list of ("h2", text) | ("table", header, rows) | ("text", text). Returns PDF bytes."""
    buf = BytesIO()
    size = landscape(A4) if wide else A4
    doc = SimpleDocTemplate(buf, pagesize=size, leftMargin=14 * mm, rightMargin=14 * mm, topMargin=24 * mm,
                            bottomMargin=18 * mm, title=title, author=site_name)
    when = timezone.localtime().strftime("%d %b %Y %H:%M")
    story = [Paragraph(title, TITLE),
             Paragraph(f"Generated {when}" + (f" by {generated_by}" if generated_by else ""), SUB)]
    usable = size[0] - 28 * mm
    for block in blocks:
        if block[0] == "h2":
            story.append(Paragraph(block[1], H2))
        elif block[0] == "text":
            story.append(Paragraph(block[1], CELL))
        elif block[0] == "table":
            header, rows = block[1], block[2]
            if not rows:
                story.append(Paragraph("No data.", CELL))
                continue
            widths = [usable / len(header)] * len(header)
            table = _table(header, rows, widths)
            story.append(KeepTogether([table]) if len(rows) < 12 else table)
        story.append(Spacer(1, 4))
    brand = _brand(site_name, site_url)
    doc.build(story, onFirstPage=brand, onLaterPages=brand)
    return buf.getvalue()
