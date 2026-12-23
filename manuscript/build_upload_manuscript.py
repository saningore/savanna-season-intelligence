"""Build the upload manuscript from the baseline Markdown file.

The script does not submit, email, or publish the article.
"""

from __future__ import annotations

import re
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    Image,
    KeepTogether,
    ListFlowable,
    ListItem,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)
from reportlab.lib import colors

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "savanna-season-baseline-manuscript.md"
DOCX_OUT = ROOT / "savanna-season-baseline-manuscript-for-upload.docx"
PDF_OUT = ROOT / "savanna-season-baseline-manuscript-for-upload.pdf"


def clean_inline(text: str) -> str:
    text = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
    text = re.sub(r"(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)", r"<i>\1</i>", text)
    text = text.replace("`", "")
    return text


def plain(text: str) -> str:
    text = re.sub(r"\*\*(.+?)\*\*", r"\1", text)
    text = re.sub(r"(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)", r"\1", text)
    return text.replace("`", "")


def parse_blocks(markdown: str) -> list[tuple]:
    lines = markdown.splitlines()
    blocks: list[tuple] = []
    i = 0
    while i < len(lines):
        line = lines[i]
        if not line.strip():
            i += 1
            continue
        if line.startswith("# "):
            blocks.append(("title", line[2:].strip()))
            i += 1
            continue
        if line.startswith("## "):
            blocks.append(("h1", line[3:].strip()))
            i += 1
            continue
        if line.startswith("### "):
            blocks.append(("h2", line[4:].strip()))
            i += 1
            continue
        if line.startswith("!["):
            match = re.match(r"!\[(.*?)\]\((.*?)\)", line)
            if match:
                blocks.append(("image", match.group(1), match.group(2)))
            i += 1
            continue
        if line.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                cells = [cell.strip() for cell in lines[i].strip("|").split("|")]
                if not all(re.fullmatch(r":?-{3,}:?", cell) for cell in cells):
                    rows.append(cells)
                i += 1
            blocks.append(("table", rows))
            continue
        if re.match(r"^\d+\.\s", line) or line.startswith("- "):
            items = []
            ordered = bool(re.match(r"^\d+\.\s", line))
            while i < len(lines) and (
                re.match(r"^\d+\.\s", lines[i]) or lines[i].startswith("- ")
            ):
                items.append(re.sub(r"^(\d+\.\s|- )", "", lines[i]).strip())
                i += 1
            blocks.append(("list", ordered, items))
            continue
        paragraph = [line.strip()]
        i += 1
        while i < len(lines) and lines[i].strip() and not lines[i].startswith(("#", "|", "!", "- ")) and not re.match(r"^\d+\.\s", lines[i]):
            paragraph.append(lines[i].strip())
            i += 1
        blocks.append(("p", " ".join(paragraph)))
    return blocks


def set_run_font(run, size=12, bold=False, italic=False):
    run.font.name = "Times New Roman"
    run._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic
    run.font.color.rgb = RGBColor(0, 0, 0)


def add_docx_runs(paragraph, text, size=12):
    parts = re.split(r"(\*\*.+?\*\*|\*.+?\*|`.+?`)", text)
    for part in parts:
        if not part:
            continue
        if part.startswith("**") and part.endswith("**"):
            run = paragraph.add_run(part[2:-2])
            set_run_font(run, size=size, bold=True)
        elif part.startswith("*") and part.endswith("*"):
            run = paragraph.add_run(part[1:-1])
            set_run_font(run, size=size, italic=True)
        elif part.startswith("`") and part.endswith("`"):
            run = paragraph.add_run(part[1:-1])
            set_run_font(run, size=size)
        else:
            run = paragraph.add_run(part)
            set_run_font(run, size=size)


def build_docx(blocks: list[tuple]) -> None:
    doc = Document()
    section = doc.sections[0]
    section.top_margin = Inches(1)
    section.bottom_margin = Inches(1)
    section.left_margin = Inches(1)
    section.right_margin = Inches(1)
    style = doc.styles["Normal"]
    style.font.name = "Times New Roman"
    style.font.size = Pt(12)
    style.paragraph_format.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
    style.paragraph_format.space_after = Pt(8)

    for block in blocks:
        kind = block[0]
        if kind == "title":
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            add_docx_runs(p, block[1], size=16)
            for run in p.runs:
                run.bold = True
        elif kind in {"h1", "h2"}:
            p = doc.add_paragraph()
            add_docx_runs(p, block[1], size=13 if kind == "h1" else 12)
            for run in p.runs:
                run.bold = True
        elif kind == "p":
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            add_docx_runs(p, block[1])
        elif kind == "list":
            for item in block[2]:
                p = doc.add_paragraph(style="List Number" if block[1] else "List Bullet")
                add_docx_runs(p, item)
        elif kind == "table":
            rows = block[1]
            table = doc.add_table(rows=len(rows), cols=len(rows[0]))
            table.style = "Table Grid"
            for r, row in enumerate(rows):
                for c, cell in enumerate(row):
                    table.rows[r].cells[c].text = ""
                    paragraph = table.rows[r].cells[c].paragraphs[0]
                    run = paragraph.add_run(cell)
                    set_run_font(run, size=9, bold=(r == 0))
            doc.add_paragraph()
        elif kind == "image":
            image_path = ROOT / block[2]
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            run = p.add_run()
            run.add_picture(str(image_path), width=Inches(6.2))
    doc.save(DOCX_OUT)


def pdf_styles():
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="PaperTitle", fontName="Times-Bold", fontSize=16, leading=20, spaceAfter=10))
    styles.add(ParagraphStyle(name="PaperH1", fontName="Times-Bold", fontSize=13, leading=16, spaceBefore=12, spaceAfter=6))
    styles.add(ParagraphStyle(name="PaperH2", fontName="Times-Bold", fontSize=12, leading=15, spaceBefore=8, spaceAfter=4))
    styles.add(ParagraphStyle(name="PaperBody", fontName="Times-Roman", fontSize=12, leading=18, alignment=TA_LEFT, spaceAfter=8))
    styles.add(ParagraphStyle(name="PaperCaption", fontName="Times-Roman", fontSize=11, leading=14, alignment=TA_LEFT, spaceBefore=2, spaceAfter=10))
    styles.add(ParagraphStyle(name="PaperCell", fontName="Times-Roman", fontSize=7.5, leading=9.5))
    styles.add(ParagraphStyle(name="PaperCellHead", fontName="Times-Bold", fontSize=7.5, leading=9.5))
    styles.add(ParagraphStyle(name="PaperFooter", fontName="Times-Roman", fontSize=9, alignment=TA_CENTER))
    return styles


def table_col_widths(rows: list[list[str]], usable: float) -> list[float]:
    col_count = len(rows[0])
    weights = []
    for c in range(col_count):
        longest = max(len(plain(row[c])) for row in rows)
        weights.append(max(longest, 4))
    total = sum(weights)
    widths = [usable * weight / total for weight in weights]
    minimum = 12 * mm
    if col_count <= 6:
        return widths
    adjusted = [max(width, minimum) for width in widths]
    scale = usable / sum(adjusted)
    return [width * scale for width in adjusted]


def protect_table_text(text: str) -> str:
    return clean_inline(text)


def build_pdf(blocks: list[tuple]) -> None:
    styles = pdf_styles()
    story = []
    pending_caption = None
    pending_image = None
    pending_caption_text = None
    usable = A4[0] - 36 * mm

    def footer(canvas, doc):
        canvas.saveState()
        canvas.setFont("Times-Roman", 9)
        canvas.drawCentredString(A4[0] / 2, 12 * mm, f"{doc.page}")
        canvas.restoreState()

    for block in blocks:
        kind = block[0]
        if kind == "title":
            story.append(Paragraph(clean_inline(block[1]), styles["PaperTitle"]))
        elif kind == "h1":
            story.append(Paragraph(clean_inline(block[1]), styles["PaperH1"]))
        elif kind == "h2":
            story.append(Paragraph(clean_inline(block[1]), styles["PaperH2"]))
        elif kind == "p":
            if block[1].startswith("**Table"):
                pending_caption = Paragraph(clean_inline(block[1]), styles["PaperCaption"])
            elif block[1].startswith("**Figure") and pending_image is not None:
                story.append(
                    KeepTogether(
                        [
                            pending_image,
                            Spacer(1, 4),
                            Paragraph(clean_inline(block[1]), styles["PaperCaption"]),
                        ]
                    )
                )
                pending_image = None
                pending_caption_text = None
            else:
                if pending_image is not None:
                    caption = pending_caption_text or "Figure"
                    story.append(
                        KeepTogether(
                            [
                                pending_image,
                                Spacer(1, 4),
                                Paragraph(clean_inline(caption), styles["PaperCaption"]),
                            ]
                        )
                    )
                    pending_image = None
                    pending_caption_text = None
                style = styles["PaperCaption"] if block[1].startswith("**Figure") else styles["PaperBody"]
                story.append(Paragraph(clean_inline(block[1]), style))
        elif kind == "list":
            for index, item in enumerate(block[2], start=1):
                marker = f"{index}." if block[1] else "•"
                story.append(Paragraph(f"{marker}&nbsp;&nbsp;{clean_inline(item)}", styles["PaperBody"]))
            story.append(Spacer(1, 4))
        elif kind == "table":
            rows = block[1]
            col_count = len(rows[0])
            data = []
            for r, row in enumerate(rows):
                style = styles["PaperCellHead"] if r == 0 else styles["PaperCell"]
                data.append([Paragraph(protect_table_text(cell), style) for cell in row])
            table = Table(data, colWidths=table_col_widths(rows, usable), repeatRows=1)
            table.setStyle(
                TableStyle(
                    [
                        ("GRID", (0, 0), (-1, -1), 0.4, colors.black),
                        ("VALIGN", (0, 0), (-1, -1), "TOP"),
                        ("LEFTPADDING", (0, 0), (-1, -1), 3),
                        ("RIGHTPADDING", (0, 0), (-1, -1), 3),
                        ("TOPPADDING", (0, 0), (-1, -1), 3),
                        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
                        ("BACKGROUND", (0, 0), (-1, 0), colors.Color(0.93, 0.93, 0.93)),
                    ]
                )
            )
            group = [table, Spacer(1, 8)]
            if pending_caption is not None:
                group = [pending_caption, table, Spacer(1, 8)]
                pending_caption = None
            story.append(KeepTogether(group))
        elif kind == "image":
            image_path = ROOT / block[2]
            img = Image(str(image_path))
            max_width = usable
            max_height = 88 * mm
            scale = min(max_width / img.imageWidth, max_height / img.imageHeight)
            img.drawWidth = img.imageWidth * scale
            img.drawHeight = img.imageHeight * scale
            img.hAlign = "CENTER"
            pending_image = img
            alt = block[1].strip()
            if alt:
                pending_caption_text = alt if alt.lower().startswith("figure") else f"Figure. {alt}"

    if pending_image is not None:
        caption = pending_caption_text or "Figure"
        story.append(
            KeepTogether(
                [
                    pending_image,
                    Spacer(1, 4),
                    Paragraph(clean_inline(caption), styles["PaperCaption"]),
                ]
            )
        )

    doc = SimpleDocTemplate(
        str(PDF_OUT),
        pagesize=A4,
        leftMargin=18 * mm,
        rightMargin=18 * mm,
        topMargin=18 * mm,
        bottomMargin=18 * mm,
        title="A reproducible climate baseline for rainy-season onset and dry-spell risk in six northern Ghana communities",
        author="Samuel Amidini Aningore",
    )
    doc.build(story, onFirstPage=footer, onLaterPages=footer)


def main() -> None:
    blocks = parse_blocks(SOURCE.read_text(encoding="utf-8"))
    build_docx(blocks)
    build_pdf(blocks)
    print(DOCX_OUT)
    print(PDF_OUT)


if __name__ == "__main__":
    main()
