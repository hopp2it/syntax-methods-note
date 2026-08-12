#!/usr/bin/env python3
"""Render the versioned SYNTAX methods note to web Markdown and PDF."""

from __future__ import annotations

import html
import re
import shutil
from pathlib import Path

from reportlab.graphics import renderPDF
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    BaseDocTemplate,
    Frame,
    KeepTogether,
    ListFlowable,
    ListItem,
    PageTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)
from svglib.svglib import svg2rlg


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "research" / "syntax-methods-note-v1.0.md"
SVG = ROOT / "research" / "syntax-protocol-loop.svg"
PUBLIC = ROOT / "public" / "research"
PDF = PUBLIC / "syntax-methods-note-v1.0.pdf"
WEB_MD = PUBLIC / "syntax-methods-note-v1.0.md"
WEB_SVG = PUBLIC / "syntax-protocol-loop.svg"

CYAN = colors.HexColor("#00A8B5")
PINK = colors.HexColor("#C6009D")
INK = colors.HexColor("#111827")
MUTED = colors.HexColor("#4B5563")
SURFACE = colors.HexColor("#F3F7F8")


def inline_markup(text: str) -> str:
    escaped = html.escape(text.strip())
    escaped = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", escaped)
    escaped = re.sub(r"\*(.+?)\*", r"<i>\1</i>", escaped)
    escaped = re.sub(r"`(.+?)`", r"<font name='Courier'>\1</font>", escaped)
    escaped = re.sub(r"\[(.+?)\]\((https?://[^)]+)\)", r"<link href='\2' color='#007784'>\1</link>", escaped)
    return escaped


class MethodsNoteDoc(BaseDocTemplate):
    def __init__(self, filename: Path):
        super().__init__(
            str(filename),
            pagesize=letter,
            rightMargin=0.72 * inch,
            leftMargin=0.72 * inch,
            topMargin=0.76 * inch,
            bottomMargin=0.66 * inch,
            title="SYNTAX: A Human-AI Collaboration Protocol for Durable Agent Work",
            author="Jeff Hopp, QNTx Labs",
            subject="Methods Note v1.0",
        )
        frame = Frame(self.leftMargin, self.bottomMargin, self.width, self.height, id="body")
        self.addPageTemplates(PageTemplate(id="main", frames=frame, onPage=self.decorate))

    def decorate(self, canvas, doc):
        canvas.saveState()
        canvas.setStrokeColor(CYAN)
        canvas.setLineWidth(1.2)
        canvas.line(doc.leftMargin, letter[1] - 0.48 * inch, letter[0] - doc.rightMargin, letter[1] - 0.48 * inch)
        canvas.setFont("Helvetica", 7.5)
        canvas.setFillColor(MUTED)
        canvas.drawString(doc.leftMargin, 0.38 * inch, "QNTx Labs - SYNTAX Methods Note v1.0")
        canvas.drawRightString(letter[0] - doc.rightMargin, 0.38 * inch, f"{doc.page}")
        canvas.restoreState()


def make_styles():
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(
        name="TitleQ", parent=styles["Title"], fontName="Helvetica-Bold",
        fontSize=24, leading=29, textColor=INK, alignment=TA_LEFT, spaceAfter=12,
    ))
    styles.add(ParagraphStyle(
        name="SubtitleQ", parent=styles["Normal"], fontName="Courier-Bold",
        fontSize=10, leading=14, textColor=CYAN, spaceAfter=14,
    ))
    styles.add(ParagraphStyle(
        name="H2Q", parent=styles["Heading2"], fontName="Helvetica-Bold",
        fontSize=15, leading=19, textColor=INK, spaceBefore=16, spaceAfter=7,
        borderColor=CYAN, borderWidth=0, borderPadding=0,
    ))
    styles.add(ParagraphStyle(
        name="H3Q", parent=styles["Heading3"], fontName="Helvetica-Bold",
        fontSize=11.5, leading=15, textColor=PINK, spaceBefore=11, spaceAfter=5,
    ))
    styles.add(ParagraphStyle(
        name="BodyQ", parent=styles["BodyText"], fontName="Helvetica",
        fontSize=9.3, leading=13.2, textColor=INK, spaceAfter=7,
    ))
    styles.add(ParagraphStyle(
        name="MetaQ", parent=styles["BodyText"], fontName="Helvetica",
        fontSize=8.4, leading=12, textColor=MUTED, spaceAfter=2,
    ))
    styles.add(ParagraphStyle(
        name="SmallQ", parent=styles["BodyText"], fontName="Helvetica",
        fontSize=7.6, leading=10.2, textColor=INK,
    ))
    styles.add(ParagraphStyle(
        name="CalloutQ", parent=styles["BodyText"], fontName="Helvetica",
        fontSize=9.4, leading=13.4, textColor=INK, backColor=SURFACE,
        borderColor=CYAN, borderWidth=0.8, borderPadding=9, spaceBefore=5, spaceAfter=10,
    ))
    return styles


def markdown_blocks(lines):
    blocks = []
    paragraph = []
    i = 0
    while i < len(lines):
        line = lines[i].rstrip()
        if not line:
            if paragraph:
                blocks.append(("p", " ".join(paragraph)))
                paragraph = []
            i += 1
            continue
        if line.startswith("!["):
            if paragraph:
                blocks.append(("p", " ".join(paragraph)))
                paragraph = []
            blocks.append(("image", line))
            i += 1
            continue
        if line.startswith("### "):
            if paragraph:
                blocks.append(("p", " ".join(paragraph)))
                paragraph = []
            blocks.append(("h3", line[4:]))
            i += 1
            continue
        if line.startswith("## "):
            if paragraph:
                blocks.append(("p", " ".join(paragraph)))
                paragraph = []
            blocks.append(("h2", line[3:]))
            i += 1
            continue
        if line.startswith("- "):
            if paragraph:
                blocks.append(("p", " ".join(paragraph)))
                paragraph = []
            items = []
            while i < len(lines) and lines[i].startswith("- "):
                item = lines[i][2:].strip()
                i += 1
                while i < len(lines) and lines[i].startswith("  ") and not lines[i].lstrip().startswith("-"):
                    item += " " + lines[i].strip()
                    i += 1
                items.append(item)
            blocks.append(("ul", items))
            continue
        if re.match(r"^\d+\. ", line):
            if paragraph:
                blocks.append(("p", " ".join(paragraph)))
                paragraph = []
            items = []
            while i < len(lines) and re.match(r"^\d+\. ", lines[i]):
                item = re.sub(r"^\d+\. ", "", lines[i]).strip()
                i += 1
                while i < len(lines) and lines[i].startswith("   "):
                    item += " " + lines[i].strip()
                    i += 1
                items.append(item)
            blocks.append(("ol", items))
            continue
        if line.startswith("|") and i + 1 < len(lines) and re.match(r"^\|[ :\-|]+\|$", lines[i + 1].strip()):
            if paragraph:
                blocks.append(("p", " ".join(paragraph)))
                paragraph = []
            rows = [[cell.strip() for cell in line.strip("|").split("|")]]
            i += 2
            while i < len(lines) and lines[i].startswith("|"):
                rows.append([cell.strip() for cell in lines[i].strip("|").split("|")])
                i += 1
            blocks.append(("table", rows))
            continue
        paragraph.append(line.strip())
        i += 1
    if paragraph:
        blocks.append(("p", " ".join(paragraph)))
    return blocks


def build_pdf():
    text = SOURCE.read_text(encoding="utf-8")
    lines = text.splitlines()
    title = lines[0][2:]
    subtitle = lines[2]
    body_start = next(i for i, line in enumerate(lines) if line == "## Abstract")
    metadata = [line for line in lines[4:body_start] if line.strip()]
    styles = make_styles()
    story = [Spacer(1, 0.22 * inch), Paragraph(inline_markup(title), styles["TitleQ"]), Paragraph(inline_markup(subtitle), styles["SubtitleQ"])]
    for item in metadata:
        story.append(Paragraph(inline_markup(item.replace("  ", "")), styles["MetaQ"]))
    story.extend([Spacer(1, 0.18 * inch), Table([[""]], colWidths=[1.1 * inch], rowHeights=[3])])
    story[-1].setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), PINK)]))
    story.append(Spacer(1, 0.12 * inch))

    for kind, payload in markdown_blocks(lines[body_start:]):
        if kind == "h2":
            story.append(Paragraph(inline_markup(payload), styles["H2Q"]))
        elif kind == "h3":
            story.append(Paragraph(inline_markup(payload), styles["H3Q"]))
        elif kind == "p":
            style = styles["CalloutQ"] if payload.startswith("SYNTAX calls that failure") else styles["BodyQ"]
            story.append(Paragraph(inline_markup(payload), style))
        elif kind in {"ul", "ol"}:
            items = [ListItem(Paragraph(inline_markup(item), styles["BodyQ"]), leftIndent=10) for item in payload]
            story.append(ListFlowable(
                items, bulletType="1" if kind == "ol" else "bullet",
                start="1", leftIndent=20, bulletFontName="Helvetica-Bold",
                bulletFontSize=8.5, bulletColor=CYAN, spaceAfter=5,
            ))
        elif kind == "image":
            drawing = svg2rlg(str(SVG))
            scale = min((6.9 * inch) / drawing.width, (4.35 * inch) / drawing.height)
            drawing.width *= scale
            drawing.height *= scale
            drawing.scale(scale, scale)
            story.append(KeepTogether([Spacer(1, 5), drawing, Spacer(1, 8)]))
        elif kind == "table":
            rows = [[Paragraph(inline_markup(cell), styles["SmallQ"]) for cell in row] for row in payload]
            col_count = max(len(row) for row in rows)
            widths = [6.95 * inch / col_count] * col_count
            table = Table(rows, colWidths=widths, repeatRows=1, hAlign="LEFT")
            table.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#DFF8FA")),
                ("TEXTCOLOR", (0, 0), (-1, 0), INK),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#A7C4C8")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 5),
                ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]))
            story.extend([Spacer(1, 4), table, Spacer(1, 7)])

    doc = MethodsNoteDoc(PDF)
    doc.build(story)


def main():
    PUBLIC.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(SOURCE, WEB_MD)
    shutil.copyfile(SVG, WEB_SVG)
    build_pdf()
    print(f"Wrote {WEB_MD}")
    print(f"Wrote {WEB_SVG}")
    print(f"Wrote {PDF}")


if __name__ == "__main__":
    main()

