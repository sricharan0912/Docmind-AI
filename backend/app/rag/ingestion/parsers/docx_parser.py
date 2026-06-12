"""DOCX text extraction preserving paragraph and table structure."""
from pathlib import Path

from docx import Document


def parse(path: str | Path) -> str:
    doc = Document(str(path))
    parts: list[str] = []

    for element in doc.element.body:
        tag = element.tag.split("}")[-1] if "}" in element.tag else element.tag

        if tag == "p":
            # Paragraph
            from docx.oxml.ns import qn
            para_text = "".join(
                node.text for node in element.iter(qn("w:t")) if node.text
            )
            if para_text.strip():
                parts.append(para_text.strip())

        elif tag == "tbl":
            # Table — render as pipe-separated markdown
            rows: list[str] = []
            from docx.oxml.ns import qn
            for row_el in element.iter(qn("w:tr")):
                cells = [
                    "".join(n.text for n in cell_el.iter(qn("w:t")) if n.text)
                    for cell_el in row_el.iter(qn("w:tc"))
                ]
                rows.append(" | ".join(cells))
            if rows:
                parts.append("\n".join(rows))

    return "\n\n".join(parts)
