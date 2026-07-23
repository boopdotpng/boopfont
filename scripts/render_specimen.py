#!/usr/bin/env python3
"""Render review images directly from the built Regular face."""

from __future__ import annotations

import math
from pathlib import Path

from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFont, features


ROOT = Path(__file__).resolve().parents[1]
FONT_PATH = ROOT / "dist" / "Boopfont-Regular.ttf"
OUT = ROOT / "specimen"

BG = "#111317"
PANEL = "#181b20"
GRID = "#2b3038"
INK = "#f5efe6"
MUTED = "#9299a6"
ACCENT = "#f3a6b9"
GOLD = "#e9c46a"


def ui_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    candidates = (
        "/usr/share/fonts/google-noto-vf/NotoSans[wght].ttf",
        "/usr/share/fonts/dejavu-sans-fonts/DejaVuSans.ttf",
    )
    for path in candidates:
        if Path(path).exists():
            return ImageFont.truetype(path, size=size)
    return ImageFont.load_default(size=size)


def centered(draw: ImageDraw.ImageDraw, xy: tuple[float, float], text: str, font, fill: str, **kwargs) -> None:
    draw.text(xy, text, font=font, fill=fill, anchor="mm", **kwargs)


def render_all_characters() -> None:
    tt = TTFont(FONT_PATH)
    cmap = tt.getBestCmap()
    codepoints = [cp for cp in sorted(cmap) if cp >= 0x20 and cp != 0x00A0]

    columns = 10
    cell_w, cell_h = 286, 184
    margin_x, header_h, footer_h = 70, 230, 70
    rows = math.ceil(len(codepoints) / columns)
    width = margin_x * 2 + columns * cell_w
    height = header_h + rows * cell_h + footer_h

    image = Image.new("RGB", (width, height), BG)
    draw = ImageDraw.Draw(image)
    glyph_font = ImageFont.truetype(FONT_PATH, size=104)
    title_font = ui_font(62)
    copy_font = ui_font(25)
    label_font = ui_font(20)

    draw.text((margin_x, 52), "boopfont", font=title_font, fill=INK)
    draw.text(
        (margin_x, 132),
        f"complete character map  ·  {len(codepoints)} mapped characters  ·  regular",
        font=copy_font,
        fill=MUTED,
    )

    for index, cp in enumerate(codepoints):
        row, col = divmod(index, columns)
        x0 = margin_x + col * cell_w
        y0 = header_h + row * cell_h
        x1, y1 = x0 + cell_w, y0 + cell_h
        draw.rounded_rectangle((x0 + 5, y0 + 5, x1 - 5, y1 - 5), 12, fill=PANEL, outline=GRID, width=2)

        char = chr(cp)
        display = char if not char.isspace() else "SP"
        glyph_fill = ACCENT if char in "0Il1" else INK
        centered(draw, (x0 + cell_w / 2, y0 + 78), display, glyph_font, glyph_fill)
        centered(draw, (x0 + cell_w / 2, y0 + 147), f"U+{cp:04X}", label_font, MUTED)

    OUT.mkdir(exist_ok=True)
    image.save(OUT / "all-characters.png", optimize=True)
    print(f"rendered all-characters.png ({width}×{height})")


def render_python_sample() -> None:
    width, height = 2400, 1680
    image = Image.new("RGB", (width, height), BG)
    draw = ImageDraw.Draw(image)
    title_font = ui_font(64)
    copy_font = ui_font(26)
    code_font = ImageFont.truetype(FONT_PATH, size=46, layout_engine=ImageFont.Layout.RAQM)
    detail_font = ImageFont.truetype(FONT_PATH, size=82, layout_engine=ImageFont.Layout.RAQM)

    draw.text((100, 70), "boopfont", font=title_font, fill=INK)
    draw.text((100, 155), "compact humanist monospace · Python and ligature proof", font=copy_font, fill=MUTED)
    draw.rounded_rectangle((80, 240, width - 80, 1240), 24, fill=PANEL, outline=GRID, width=2)

    code = [
        "from collections.abc import Iterable",
        "",
        "def fibonacci(limit: int = 100) -> Iterable[int]:",
        "    previous, current = 0, 1",
        "    while current <= limit:",
        "        yield current  # 0Il1 stay unmistakable",
        "        previous, current = current, previous + current",
        "",
        "values := [n ** 2 for n in fibonacci() if n != 13]",
        "assert values[0] == 1  # -> >= <= != == := ** // ...",
    ]
    y = 300
    for line_no, line in enumerate(code, 1):
        draw.text((120, y), f"{line_no:>2}", font=code_font, fill="#5f6773")
        draw.text((240, y), line, font=code_font, fill=INK, features=["liga", "calt"])
        y += 88

    draw.text((100, 1325), "0  O    I  l  1    {}  []  ()    !=  ==  <=  >=  ->  :=  ...", font=detail_font, fill=GOLD, features=["liga", "calt"])
    draw.text((100, 1485), "the quick brown fox jumps over the lazy dog · 0123456789", font=code_font, fill=ACCENT)
    draw.text((100, 1570), "RAQM shaping: available" if features.check("raqm") else "RAQM shaping: unavailable", font=copy_font, fill=MUTED)

    OUT.mkdir(exist_ok=True)
    image.save(OUT / "python-sample.png", optimize=True)
    print(f"rendered python-sample.png ({width}×{height})")


def main() -> None:
    if not FONT_PATH.exists():
        raise SystemExit("Run scripts/build.py first")
    render_all_characters()
    render_python_sample()


if __name__ == "__main__":
    main()

