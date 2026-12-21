"""Render the memo markdown to a one-page PDF with the locally installed Chrome."""

from __future__ import annotations

import html
import re
import subprocess
from pathlib import Path

CHROME = Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
CSS = """body{font:12.5px/1.5 -apple-system,Helvetica,Arial,sans-serif;color:#1c1917;margin:34px 44px;max-width:760px}
h1{font-size:20px;color:#561329;margin:0 0 4px}h2{font-size:13px;text-transform:uppercase;letter-spacing:.06em;color:#7a1f3d;margin:16px 0 6px}
p{margin:6px 0}ol{padding-left:20px}li{margin:0 0 9px}em{color:#7a1f3d;font-style:normal;font-weight:650}.meta{color:#57534e;font-size:11.5px}"""


def md_to_html(md: str) -> str:
    out, in_ol = [], False
    for line in md.splitlines():
        line = html.escape(line)
        line = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", line)
        line = re.sub(r"\*(.+?)\*", r"<em>\1</em>", line)
        if line.startswith("# "):
            out.append(f"<h1>{line[2:]}</h1>")
        elif line.startswith("## "):
            if in_ol:
                out.append("</ol>")
                in_ol = False
            out.append(f"<h2>{line[3:]}</h2>")
        elif re.match(r"\d+\. ", line):
            if not in_ol:
                out.append("<ol>")
                in_ol = True
            item = re.sub(r"^\d+\. ", "", line)
            out.append(f"<li>{item}</li>")
        elif line.strip():
            out.append(
                f'<p class="meta">{line}</p>' if line.startswith("<b>For") else f"<p>{line}</p>"
            )
    if in_ol:
        out.append("</ol>")
    return (
        f"<!doctype html><meta charset=utf-8><title>Insights memo</title><style>{CSS}</style>"
        + "\n".join(out)
    )


def main() -> None:
    md = Path("docs/INSIGHTS_MEMO.md").read_text(encoding="utf8")
    page = Path("docs/INSIGHTS_MEMO.html")
    page.write_text(md_to_html(md), encoding="utf8")
    if CHROME.exists():
        subprocess.run(
            [
                str(CHROME),
                "--headless=new",
                "--disable-gpu",
                "--no-pdf-header-footer",
                f"--print-to-pdf={Path('docs/INSIGHTS_MEMO.pdf').resolve()}",
                f"file://{page.resolve()}",
            ],
            check=True,
            capture_output=True,
            timeout=120,
        )
        print("wrote docs/INSIGHTS_MEMO.pdf")
    else:
        print("Chrome not found: HTML memo only")


if __name__ == "__main__":
    main()
