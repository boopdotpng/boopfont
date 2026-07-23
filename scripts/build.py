#!/usr/bin/env python3
"""Build compact, static Boopfont faces from Monaspace Argon."""

from __future__ import annotations

import copy
import hashlib
import math
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "vendor" / "monaspace" / "MonaspaceArgonVar.ttf"
DIST = ROOT / "dist"

FAMILY = "Boopfont"
VERSION = "1.000"
TARGET_CELL_WIDTH = 1152  # 0.576 em: compact, but not narrow.
COMMON_LIGATURE_SETS = {
    "ss01",  # equality: !=, ==, ===
    "ss02",  # comparisons: <=, >=
    "ss03",  # arrows: ->, ~>
    "ss04",  # markup: </, />
    "ss06",  # repeated punctuation
    "ss07",  # colons: ::, =:=
    "ss08",  # dotted operators: ..., .-
    "ss09",  # shifts and combined comparisons
}

FACES = (
    ("Regular", 400, 0),
    ("Italic", 400, -11),
    ("Medium", 500, 0),
    ("MediumItalic", 500, -11),
    ("Bold", 700, 0),
    ("BoldItalic", 700, -11),
)


def supported_unicodes() -> set[int]:
    """The intentionally modest character set: code, English, and terminals."""
    points: set[int] = set()
    for start, end in (
        (0x0020, 0x007E),  # printable ASCII
        (0x00A0, 0x00FF),  # Latin-1 punctuation and letters
        (0x2010, 0x2027),  # common typography
        (0x2030, 0x205E),  # general punctuation
        (0x20AC, 0x20AC),  # euro sign
        (0x2190, 0x21FF),  # arrows
        (0x2200, 0x22FF),  # mathematical operators
        (0x2300, 0x23FF),  # technical symbols
        (0x2500, 0x259F),  # box drawing and block elements
        (0x25A0, 0x25FF),  # geometric shapes
        (0xFFFD, 0xFFFD),  # replacement character
    ):
        points.update(range(start, end + 1))
    return points


def replace_zero_with_slash(font: TTFont) -> None:
    """Make Monaspace's quiet slashed-zero alternate the default zero."""
    glyphs = font["glyf"]
    if "zero.alt02" not in glyphs or "zero" not in glyphs:
        raise RuntimeError("Expected zero.alt02 in upstream font")
    glyphs["zero"] = copy.deepcopy(glyphs["zero.alt02"])
    font["hmtx"].metrics["zero"] = font["hmtx"].metrics["zero.alt02"]


def fold_common_ligatures_into_liga(font: TTFont) -> None:
    """Make ordinary coding ligatures work with the standard `liga` switch."""
    table = font["GSUB"].table
    records = table.FeatureList.FeatureRecord
    by_tag = {record.FeatureTag: record.Feature for record in records}
    liga = by_tag.get("liga")
    if liga is None:
        raise RuntimeError("Expected a liga feature in upstream font")

    lookups = list(liga.LookupListIndex)
    for tag in sorted(COMMON_LIGATURE_SETS):
        feature = by_tag.get(tag)
        if feature is None:
            raise RuntimeError(f"Expected {tag} feature in upstream font")
        for index in feature.LookupListIndex:
            if index not in lookups:
                lookups.append(index)
    liga.LookupListIndex = lookups
    liga.LookupCount = len(lookups)


def subset_font(font: TTFont) -> None:
    options = subset.Options()
    options.layout_features = [
        "calt",
        "liga",
        "cv01",
        "cv10",
        *sorted(COMMON_LIGATURE_SETS),
    ]
    options.name_IDs = [0, 1, 2, 3, 4, 5, 6, 8, 9, 10, 11, 12, 13, 14, 16, 17]
    options.name_languages = [0x409]
    options.recommended_glyphs = True
    options.notdef_outline = True
    options.recalc_average_width = True
    options.recalc_max_context = True

    worker = subset.Subsetter(options=options)
    worker.populate(unicodes=supported_unicodes())
    worker.subset(font)


def compact_horizontally(font: TTFont) -> None:
    glyf = font["glyf"]
    metrics = font["hmtx"].metrics
    space_name = font.getBestCmap()[0x20]
    source_width = metrics[space_name][0]
    scale = TARGET_CELL_WIDTH / source_width

    for glyph_name in font.getGlyphOrder():
        glyph = glyf[glyph_name]
        if glyph.numberOfContours > 0 and hasattr(glyph, "coordinates"):
            for index, (x, y) in enumerate(glyph.coordinates):
                glyph.coordinates[index] = (round(x * scale), y)
        elif glyph.isComposite():
            for component in glyph.components:
                if hasattr(component, "x"):
                    component.x = round(component.x * scale)
        glyph.recalcBounds(glyf)

        advance, lsb = metrics[glyph_name]
        metrics[glyph_name] = (round(advance * scale), round(lsb * scale))

    advances = [advance for advance, _ in metrics.values()]
    nonzero_advances = [advance for advance in advances if advance > 0]
    font["hhea"].advanceWidthMax = max(advances)
    font["OS/2"].xAvgCharWidth = round(sum(nonzero_advances) / len(nonzero_advances))
    font["OS/2"].panose.bProportion = 9
    font["post"].isFixedPitch = TARGET_CELL_WIDTH

    min_lsb = math.inf
    min_rsb = math.inf
    max_extent = -math.inf
    for glyph_name in font.getGlyphOrder():
        glyph = glyf[glyph_name]
        advance, lsb = metrics[glyph_name]
        width = getattr(glyph, "xMax", 0) - getattr(glyph, "xMin", 0)
        min_lsb = min(min_lsb, lsb)
        min_rsb = min(min_rsb, advance - lsb - width)
        max_extent = max(max_extent, lsb + width)
    font["hhea"].minLeftSideBearing = int(min_lsb)
    font["hhea"].minRightSideBearing = int(min_rsb)
    font["hhea"].xMaxExtent = int(max_extent)


def set_name(font: TTFont, name_id: int, value: str) -> None:
    names = font["name"]
    names.setName(value, name_id, 3, 1, 0x409)
    names.setName(value, name_id, 1, 0, 0)


def rename_and_style(font: TTFont, face: str, weight: int, slant: int) -> None:
    is_italic = slant != 0
    is_bold = weight >= 700
    display_style = {
        "MediumItalic": "Medium Italic",
        "BoldItalic": "Bold Italic",
    }.get(face, face)
    legacy_family = FAMILY if weight in (400, 700) else f"{FAMILY} Medium"
    if weight == 500:
        legacy_style = "Italic" if is_italic else "Regular"
    elif is_bold and is_italic:
        legacy_style = "Bold Italic"
    elif is_bold:
        legacy_style = "Bold"
    elif is_italic:
        legacy_style = "Italic"
    else:
        legacy_style = "Regular"

    full_name = FAMILY if face == "Regular" else f"{FAMILY} {display_style}"
    postscript_name = f"{FAMILY}-{face}"
    copyright_text = (
        "Copyright (c) 2023 GitHub and Monaspace contributors; "
        "Boopfont modifications copyright (c) 2026 boopdotpng."
    )
    description = (
        "Boopfont is a compact humanist monospace for code, derived from "
        "Monaspace Argon 1.400 and distributed under the SIL Open Font License 1.1."
    )

    font["name"].names = []
    values = {
        0: copyright_text,
        1: legacy_family,
        2: legacy_style,
        3: f"{VERSION};BOOP;{postscript_name}",
        4: full_name,
        5: f"Version {VERSION}",
        6: postscript_name,
        8: "Boopfont contributors",
        9: "Lettermatic (original design); Boopfont contributors (modifications)",
        10: description,
        11: "https://github.com/boopdotpng/boopfont",
        12: "https://github.com/githubnext/monaspace",
        13: "Licensed under the SIL Open Font License, Version 1.1.",
        14: "https://openfontlicense.org/open-font-license-official-text/",
        16: FAMILY,
        17: display_style,
    }
    for name_id, value in values.items():
        set_name(font, name_id, value)

    os2 = font["OS/2"]
    os2.usWeightClass = weight
    os2.fsType = 0
    os2.achVendID = "BOOP"
    os2.fsSelection &= ~((1 << 0) | (1 << 5) | (1 << 6))
    if is_italic:
        os2.fsSelection |= 1 << 0
    if is_bold:
        os2.fsSelection |= 1 << 5
    if not is_italic and not is_bold:
        os2.fsSelection |= 1 << 6

    font["head"].macStyle = (1 if is_bold else 0) | (2 if is_italic else 0)
    font["post"].italicAngle = float(slant)
    font["hhea"].caretSlopeRise = 1000
    font["hhea"].caretSlopeRun = round(-math.tan(math.radians(slant)) * 1000)
    font["hhea"].caretOffset = 0


def save_face(font: TTFont, face: str) -> None:
    ttf_path = DIST / f"{FAMILY}-{face}.ttf"
    font.flavor = None
    font.save(ttf_path, reorderTables=True)

    webfont = TTFont(ttf_path, recalcTimestamp=False)
    webfont.flavor = "woff2"
    webfont.save(DIST / f"{FAMILY}-{face}.woff2", reorderTables=True)


def build_face(face: str, weight: int, slant: int) -> None:
    font = TTFont(SOURCE, recalcTimestamp=False)
    font = instantiateVariableFont(
        font,
        {"wght": weight, "wdth": 100, "slnt": slant},
        inplace=True,
        optimize=True,
    )
    replace_zero_with_slash(font)
    fold_common_ligatures_into_liga(font)
    subset_font(font)
    compact_horizontally(font)
    rename_and_style(font, face, weight, slant)
    save_face(font, face)


def main() -> None:
    if not SOURCE.exists():
        raise SystemExit(f"Missing upstream font: {SOURCE}")
    DIST.mkdir(exist_ok=True)
    for old in (*DIST.glob("*.ttf"), *DIST.glob("*.woff2")):
        old.unlink()
    for face, weight, slant in FACES:
        build_face(face, weight, slant)
        print(f"built {FAMILY}-{face}.ttf/.woff2")

    release_files = sorted((*DIST.glob("*.ttf"), *DIST.glob("*.woff2")))
    checksum_lines = []
    for path in release_files:
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        checksum_lines.append(f"{digest}  {path.name}\n")
    (DIST / "SHA256SUMS").write_text("".join(checksum_lines), encoding="utf-8")


if __name__ == "__main__":
    main()
