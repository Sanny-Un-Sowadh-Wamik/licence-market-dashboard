"""Inline CSS, JS and data.json into one self-contained dist/index.html (works offline)."""

from __future__ import annotations

from pathlib import Path


def build(root: Path = Path(".")) -> Path:
    tpl = (root / "dashboard/index.template.html").read_text(encoding="utf8")
    out = (
        tpl.replace("/*__STYLE__*/", (root / "dashboard/style.css").read_text(encoding="utf8"))
        .replace("/*__APP__*/", (root / "dashboard/app.js").read_text(encoding="utf8"))
        .replace(
            "/*__DATA__*/null",
            (root / "dist/data.json").read_text(encoding="utf8").replace("</", "<\\/"),
        )
    )
    dest = root / "dist/index.html"
    dest.write_text(out, encoding="utf8")
    return dest


if __name__ == "__main__":
    p = build()
    print(p, round(p.stat().st_size / 1e6, 2), "MB")
