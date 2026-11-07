"""Build the three-page CS527 midterm PDF from its editable Markdown source."""

from __future__ import annotations

from html import escape
from pathlib import Path
import re

from pypdf import PdfReader
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import (
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "docs" / "MIDTERM_REPORT_DRAFT.md"
OUTPUT = ROOT / "output" / "pdf" / "CS527_Midterm_Report.pdf"


def inline_markup(value: str) -> str:
    result = escape(value)
    result = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", result)
    result = re.sub(r"`(.+?)`", r"<font name='Courier'>\1</font>", result)
    return result


def add_footer(canvas, doc) -> None:
    canvas.saveState()
    canvas.setStrokeColor(colors.HexColor("#D5DCE4"))
    canvas.setLineWidth(0.5)
    canvas.line(0.74 * inch, 0.58 * inch, 7.76 * inch, 0.58 * inch)
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(colors.HexColor("#52606D"))
    canvas.drawString(0.74 * inch, 0.39 * inch, "CS527 Midterm Report | November 5, 2026")
    canvas.drawRightString(7.76 * inch, 0.39 * inch, f"{doc.page} / 3")
    canvas.restoreState()


def build() -> None:
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    doc = SimpleDocTemplate(
        str(OUTPUT), pagesize=letter,
        leftMargin=0.74 * inch, rightMargin=0.74 * inch,
        topMargin=0.62 * inch, bottomMargin=0.72 * inch,
        title="Differential Execution Feedback for Bug Reproduction Tests",
        author="Edward Shang",
    )
    styles = {
        "title": ParagraphStyle(
            "title", fontName="Helvetica-Bold", fontSize=17.2, leading=20.8,
            textColor=colors.HexColor("#17324D"), alignment=TA_LEFT, spaceAfter=9,
        ),
        "meta": ParagraphStyle(
            "meta", fontName="Helvetica", fontSize=9.5, leading=12,
            textColor=colors.HexColor("#52606D"), spaceAfter=11,
        ),
        "heading": ParagraphStyle(
            "heading", fontName="Helvetica-Bold", fontSize=11.7, leading=14.4,
            textColor=colors.HexColor("#17324D"), spaceBefore=8, spaceAfter=4,
            keepWithNext=True,
        ),
        "body": ParagraphStyle(
            "body", fontName="Helvetica", fontSize=10.2, leading=13.6,
            textColor=colors.HexColor("#17212B"), spaceAfter=6.5,
        ),
        "cell": ParagraphStyle(
            "cell", fontName="Helvetica", fontSize=8.7, leading=11.3,
            textColor=colors.HexColor("#17212B"),
        ),
        "cell_header": ParagraphStyle(
            "cell_header", fontName="Helvetica-Bold", fontSize=8.7, leading=11.3,
            textColor=colors.white,
        ),
        "reference": ParagraphStyle(
            "reference", fontName="Helvetica", fontSize=8.2, leading=9.8,
            textColor=colors.HexColor("#334155"), spaceAfter=3,
        ),
    }
    pages = SOURCE.read_text(encoding="utf-8").split("<!-- PAGE BREAK -->")
    if len(pages) != 3:
        raise ValueError("report source must contain exactly three page sections")
    story = []
    for page_number, page in enumerate(pages):
        if page_number:
            story.append(PageBreak())
        lines = page.strip().splitlines()
        position = 0
        in_references = False
        while position < len(lines):
            line = lines[position].strip()
            if not line:
                position += 1
                continue
            if line.startswith("# "):
                story.append(Paragraph(inline_markup(line[2:]), styles["title"]))
                position += 1
                continue
            if line.startswith("## "):
                heading = line[3:]
                in_references = heading == "References"
                story.append(Paragraph(inline_markup(heading), styles["heading"]))
                position += 1
                continue
            if line.startswith("|"):
                table_lines = []
                while position < len(lines) and lines[position].strip().startswith("|"):
                    table_lines.append(lines[position].strip())
                    position += 1
                rows = []
                for table_line in table_lines:
                    cells = [cell.strip() for cell in table_line.strip("|").split("|")]
                    if all(re.fullmatch(r":?-{3,}:?", cell) for cell in cells):
                        continue
                    style = styles["cell_header"] if not rows else styles["cell"]
                    rows.append([Paragraph(inline_markup(cell), style) for cell in cells])
                table = Table(rows, colWidths=[1.65 * inch, 2.38 * inch, 1.59 * inch, 1.4 * inch],
                              repeatRows=1, hAlign="LEFT")
                table.setStyle(TableStyle([
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#17324D")),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F2F5F8")]),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 6),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                    ("TOPPADDING", (0, 0), (-1, -1), 5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                    ("LINEBELOW", (0, -1), (-1, -1), 0.4, colors.HexColor("#D5DCE4")),
                ]))
                story.append(table)
                story.append(Spacer(1, 5))
                continue
            paragraph_lines = []
            while position < len(lines):
                candidate = lines[position].strip()
                if not candidate or candidate.startswith(("# ", "## ", "|")):
                    break
                paragraph_lines.append(candidate)
                position += 1
            paragraph = " ".join(paragraph_lines)
            if page_number == 0 and paragraph.startswith("Edward Shang"):
                style = styles["meta"]
            else:
                style = styles["reference"] if in_references else styles["body"]
            story.append(Paragraph(inline_markup(paragraph), style))
    doc.build(story, onFirstPage=add_footer, onLaterPages=add_footer)
    pages_written = len(PdfReader(str(OUTPUT)).pages)
    if pages_written != 3:
        raise RuntimeError(f"midterm report must be exactly three pages, got {pages_written}")
    print(OUTPUT)


if __name__ == "__main__":
    build()
