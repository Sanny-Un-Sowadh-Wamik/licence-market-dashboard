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


SEARCH_META = (
    '<meta name="claude:search" content="Interactive dashboard of the Victorian liquor licence register: '
    "active licences over time, where licences cluster on a map, how many open and leave each month, how long new "
    "licences last, and how night-time footfall in the Melbourne CBD relates to late-night licences. Five tabs with "
    'category, area and trading-hours filters; a clean Apple-style look with light and dark appearance, like a Power BI report.">'
)


def bundle(root: Path = Path(".")) -> Path:
    """Multi-file build for hosting: data stays in data.json and is fetched, scripts stay readable."""
    out = root / "dist/publish"
    out.mkdir(parents=True, exist_ok=True)
    (out / "style.css").write_text(
        (root / "dashboard/style.css").read_text(encoding="utf8"), encoding="utf8"
    )
    (out / "app.js").write_text(
        (root / "dashboard/app.js").read_text(encoding="utf8"), encoding="utf8"
    )
    (out / "data.json").write_text(
        (root / "dist/data.json").read_text(encoding="utf8"), encoding="utf8"
    )
    tpl = (root / "dashboard/index.template.html").read_text(encoding="utf8")
    page = (
        tpl.replace("<!doctype html>", "<!DOCTYPE html>")
        .replace(
            "<title>Victorian liquor licence market</title>",
            "<title>Victorian liquor licence market</title>\n" + SEARCH_META,
        )
        .replace("<style>/*__STYLE__*/</style>", '<link rel="stylesheet" href="style.css">')
        .replace(
            "<script>window.__DATA__=/*__DATA__*/null;</script>\n<script>/*__APP__*/</script>",
            "<script>fetch('data.json').then(function(r){return r.json()}).then(function(d){window.__DATA__=d;"
            "var s=document.createElement('script');s.src='app.js';document.body.appendChild(s)})</script>",
        )
    )
    (out / "index.html").write_text(page, encoding="utf8")
    return out


if __name__ == "__main__":
    p = build()
    print(p, round(p.stat().st_size / 1e6, 2), "MB")
    print(bundle())
