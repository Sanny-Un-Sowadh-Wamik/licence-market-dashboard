"""Copy the memo's numbered findings into the README between markers, so README figures cannot drift."""

from __future__ import annotations

import re
from pathlib import Path

START, END = "<!-- findings:start -->\n", "<!-- findings:end -->"


def findings(memo: str) -> str:
    items = [ln for ln in memo.splitlines() if re.match(r"\d+\. ", ln)]
    return "\n".join(items) + "\n"


def sync(readme: Path = Path("README.md"), memo: Path = Path("docs/INSIGHTS_MEMO.md")) -> None:
    block = findings(memo.read_text(encoding="utf8"))
    text = readme.read_text(encoding="utf8")
    new = re.sub(
        f"({re.escape(START)}).*?({re.escape(END)})",
        lambda m: m.group(1) + block + m.group(2),
        text,
        flags=re.S,
    )
    readme.write_text(new, encoding="utf8")


if __name__ == "__main__":
    sync()
    print("README findings synced")
