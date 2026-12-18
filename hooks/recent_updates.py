"""Show the five newest entries from Updates on the homepage."""

import re
from pathlib import Path

MARKER = "<!-- recent-updates -->"
ENTRY = re.compile(r"^[ \t]*- (\*\*(\d{4}\.\d{2}\.\d{2})\*\* - .+)$", re.MULTILINE)


def render_recent_updates(timeline: str) -> str:
    entries = sorted(ENTRY.findall(timeline), key=lambda entry: entry[1], reverse=True)
    if not entries:
        raise ValueError("No dated entries found in News&history.md")
    entries_md = "\n\n".join(f"    {entry}" for entry, _ in entries[:5])
    return f'!!! note "Recent Updates"\n\n{entries_md}'


def on_page_markdown(markdown, *, page, config, files):
    if page.file.src_uri != "index.md" or MARKER not in markdown:
        return markdown
    timeline = (Path(config.docs_dir) / "News&history.md").read_text(encoding="utf-8")
    return markdown.replace(MARKER, render_recent_updates(timeline), 1)
