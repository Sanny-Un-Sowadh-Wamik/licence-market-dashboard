import re
from pathlib import Path

from licence_dash.build_data import haversine_m, km
from licence_dash.population import council_population, key


def test_kaplan_meier_known_example():
    # 4 licences: exits at t=2 and t=3 observed, two censored at t=5
    curve = km([2, 3, 5, 5], [True, True, False, False], horizon=5)
    assert [p[1] for p in curve] == [1.0, 1.0, 0.75, 0.5, 0.5, 0.5]
    assert [p[2] for p in curve] == [4, 4, 4, 3, 2, 2]


def test_haversine_one_degree_latitude_is_about_111km():
    assert 111_000 < haversine_m(-37.0, 144.0, -38.0, 144.0) < 111_400
    assert haversine_m(-37.8, 144.9, -37.8, 144.9) == 0


def test_council_names_map_to_abs_lga_keys():
    assert key("MERRI-BEK CITY COUNCIL") == "merri bek"
    assert key("Merri-bek") == "merri bek"
    assert key("QUEENSCLIFFE BOROUGH COUNCIL") == key("Queenscliffe")
    assert key("ARARAT RURAL CITY COUNCIL") == "ararat"
    erp = {"merri bek": {2025: 100}}
    assert council_population("MERRI-BEK CITY COUNCIL", erp, 2025) == 100
    assert council_population("INTERSTATE", erp, 2025) is None


def _lum(hex_: str) -> float:
    r, g, b = (int(hex_[i : i + 2], 16) / 255 for i in (1, 3, 5))
    f = lambda c: c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4  # noqa: E731
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)


def contrast(a: str, b: str) -> float:
    la, lb = sorted((_lum(a), _lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def _palette(block: str) -> dict[str, str]:
    return {
        m.group(1): m.group(2)
        for m in re.finditer(r"--(g\d|wine|ink|muted|good|bad|warn|card):(#[0-9a-f]{6})", block)
    }


def test_palette_meets_wcag_contrast_in_light_and_dark():
    css = Path("dashboard/style.css").read_text()
    light, dark = css.split("@media (prefers-color-scheme:dark)")
    for name, block in (("light", light), ("dark", dark.split("*{box-sizing")[0])):
        colours = _palette(block)
        card = colours.get("card", "#ffffff")
        for k in [f"g{i}" for i in range(7)] + ["good", "bad"]:
            assert contrast(colours[k], card) >= 3.0, (name, k)  # non-text graphics: 3:1
        for k in ("ink", "muted", "wine", "warn"):
            assert contrast(colours[k], card) >= 4.5, (name, k)  # text: 4.5:1


def test_no_hardcoded_colours_left_in_chart_code():
    js = Path("dashboard/app.js").read_text()
    assert not re.findall(r"[\"'(=: ]#[0-9a-fA-F]{3,6}\b|rgba?\(", js)
