"""Plain text and Markdown parser — strips BOM, normalises line endings."""
from pathlib import Path


def parse(path: str | Path) -> str:
    content = Path(path).read_text(encoding="utf-8-sig")  # utf-8-sig strips BOM
    # Normalise Windows line endings
    return content.replace("\r\n", "\n").replace("\r", "\n").strip()
