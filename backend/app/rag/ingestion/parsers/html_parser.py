"""HTML parser — extracts body text and converts to Markdown for clean chunking."""
from pathlib import Path

from bs4 import BeautifulSoup
from markdownify import markdownify


_REMOVE_TAGS = ["script", "style", "nav", "footer", "header", "aside", "noscript"]


def parse(path: str | Path) -> str:
    html = Path(path).read_text(encoding="utf-8", errors="replace")
    soup = BeautifulSoup(html, "html.parser")

    for tag in soup.find_all(_REMOVE_TAGS):
        tag.decompose()

    body = soup.find("main") or soup.find("article") or soup.find("body") or soup
    markdown = markdownify(str(body), heading_style="ATX", bullets="-")

    # Collapse excessive blank lines
    import re
    return re.sub(r"\n{3,}", "\n\n", markdown).strip()
