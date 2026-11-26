"""Convert docs/FruitNet_LK_Assignment.md into a Word document (.docx).

    .venv/bin/pip install python-docx
    .venv/bin/python docs/build_docx.py

Handles the simple Markdown used in the document: headings, paragraphs,
bullet lists, tables, images, code blocks, **bold**, *italic* and `code`.
"""

import os
import re
import shutil

from docx import Document
from docx.shared import Cm, Pt

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.join(HERE, "FruitNet_LK_Assignment.md")
TARGET = os.path.join(HERE, "FruitNet_LK_Assignment.docx")
OUTPUT = os.path.join(os.path.dirname(HERE), "output")
FIGURES = os.path.join(HERE, "figures")
FIGURE_SOURCES = {
    "communication.png": "communication", "negotiation.png": "communication",
    "coordination.png": "coordination", "butterfly.png": "butterfly",
    "market_price.png": "emergence", "supplier_network.png": "emergence",
    "service_level.png": "resilience", "mango_shortage.png": "governance",
}


def copy_figures():
    """Copy the latest charts from output/ into docs/figures/."""
    os.makedirs(FIGURES, exist_ok=True)
    for name, scenario in FIGURE_SOURCES.items():
        src = os.path.join(OUTPUT, scenario, name)
        if os.path.exists(src):
            shutil.copy(src, os.path.join(FIGURES, name))


def add_inline(paragraph, text):
    for part in re.split(r"(\*\*[^*]+\*\*|\*[^*]+\*|`[^`]+`)", text):
        if not part:
            continue
        if part.startswith("**"):
            paragraph.add_run(part[2:-2]).bold = True
        elif part.startswith("`"):
            run = paragraph.add_run(part[1:-1])
            run.font.name = "Courier New"
            run.font.size = Pt(9)
        elif part.startswith("*"):
            paragraph.add_run(part[1:-1]).italic = True
        else:
            paragraph.add_run(part)


def add_table(doc, rows):
    cells = [[c.strip() for c in r.strip().strip("|").split("|")] for r in rows]
    cells = [r for r in cells if not all(set(c) <= set("-: ") for c in r)]
    table = doc.add_table(rows=len(cells), cols=len(cells[0]))
    table.style = "Light Grid Accent 1"
    for i, row in enumerate(cells):
        for j, text in enumerate(row):
            cell = table.cell(i, j)
            cell.text = ""
            add_inline(cell.paragraphs[0], text)
            for run in cell.paragraphs[0].runs:
                run.font.size = Pt(9)
                if i == 0:
                    run.bold = True
    doc.add_paragraph()


def build():
    copy_figures()
    doc = Document()
    style = doc.styles["Normal"]
    style.font.name = "Calibri"
    style.font.size = Pt(11)
    lines = open(SOURCE, encoding="utf-8").read().splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]
        if line.startswith("```"):
            i += 1
            code = []
            while i < len(lines) and not lines[i].startswith("```"):
                code.append(lines[i])
                i += 1
            p = doc.add_paragraph()
            run = p.add_run("\n".join(code))
            run.font.name = "Courier New"
            run.font.size = Pt(9)
        elif line.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                rows.append(lines[i])
                i += 1
            add_table(doc, rows)
            continue
        elif line.startswith("!["):
            path = os.path.join(HERE, re.search(r"\((.+)\)", line).group(1))
            if os.path.exists(path):
                doc.add_picture(path, width=Cm(16))
        elif line.startswith("#"):
            level = len(line) - len(line.lstrip("#"))
            doc.add_heading(line.lstrip("#").strip(), level=min(level - 1, 3) if level > 1 else 0)
        elif line.startswith("- "):
            add_inline(doc.add_paragraph(style="List Bullet"), line[2:])
        elif line.strip() == "---":
            pass
        elif line.strip():
            text = line.strip()
            while i + 1 < len(lines) and lines[i + 1].strip() and not re.match(r"[#|!`-]", lines[i + 1]):
                i += 1
                text += " " + lines[i].strip()
            add_inline(doc.add_paragraph(), text)
        i += 1
    doc.save(TARGET)
    print("Saved", TARGET)


if __name__ == "__main__":
    build()
