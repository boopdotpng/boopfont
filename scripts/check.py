#!/usr/bin/env python3
"""Small structural checks for Boopfont release files."""

from __future__ import annotations

from pathlib import Path

from fontTools.ttLib import TTFont


ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
EXPECTED_FACES = ("Regular", "Italic", "Medium", "MediumItalic", "Bold", "BoldItalic")
ASCII = range(0x20, 0x7F)


def name_value(font: TTFont, name_id: int) -> str:
    value = font["name"].getDebugName(name_id)
    return value or ""


def check_face(face: str) -> None:
    path = DIST / f"Boopfont-{face}.ttf"
    font = TTFont(path)
    cmap = font.getBestCmap()
    missing = [codepoint for codepoint in ASCII if codepoint not in cmap]
    assert not missing, f"{path.name}: missing printable ASCII: {missing}"
    assert name_value(font, 16) == "Boopfont"
    assert name_value(font, 6) == f"Boopfont-{face}"
    assert font["post"].isFixedPitch != 0
    assert font["OS/2"].fsType == 0

    widths = {font["hmtx"].metrics[cmap[cp]][0] for cp in ASCII}
    assert widths == {1152}, f"{path.name}: ASCII widths are {sorted(widths)}"

    zero = cmap[ord("0")]
    letter_o = cmap[ord("O")]
    # The slashed zero has an extra contour beyond the outer/inner O-like rings.
    assert font["glyf"][zero].numberOfContours > font["glyf"][letter_o].numberOfContours

    tags = {record.FeatureTag for record in font["GSUB"].table.FeatureList.FeatureRecord}
    assert {"liga", "calt"}.issubset(tags)
    web_path = DIST / f"Boopfont-{face}.woff2"
    assert web_path.is_file()
    webfont = TTFont(web_path)
    assert name_value(webfont, 6) == f"Boopfont-{face}"
    print(f"ok {path.name}: {len(cmap)} mapped characters, width 1152/2000 em")


def main() -> None:
    for face in EXPECTED_FACES:
        check_face(face)


if __name__ == "__main__":
    main()
