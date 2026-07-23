# boopfont

A compact, warm humanist monospace for writing code. Boopfont has calm letterforms,
a gently slashed zero, clear `I` / `l` / `1` differentiation, and a restrained set
of programming ligatures tuned for Python-heavy work.

![Python specimen](specimen/python-sample.png)

## What is included

- Regular, Medium, and Bold weights with true italics
- Installable TrueType files for Linux and macOS
- WOFF2 files for the web
- Printable ASCII, Latin-1, common punctuation and math, arrows, box drawing,
  block elements, and terminal-friendly geometric symbols
- Standard `liga` and `calt` features, so common coding ligatures work without a
  long list of stylistic-set settings
- A reproducible build and complete [character map](specimen/all-characters.png)

## Install

Download or clone the repository, then install every file in `dist/` ending in
`.ttf`.

### Linux

```sh
mkdir -p ~/.local/share/fonts/boopfont
cp dist/*.ttf ~/.local/share/fonts/boopfont/
fc-cache -f
```

Restart applications after installing.

### macOS

Select the `.ttf` files in `dist/`, open them with Font Book, and choose
**Install**. Restart applications afterward.

## Configure

VS Code `settings.json`:

```json
{
  "editor.fontFamily": "'Boopfont', monospace",
  "editor.fontLigatures": true,
  "terminal.integrated.fontFamily": "Boopfont",
  "terminal.integrated.fontLigatures.enabled": true
}
```

Ghostty config:

```ini
font-family = Boopfont
font-feature = liga, calt
```

## Build

The build uses [uv](https://docs.astral.sh/uv/) to pin an isolated Python
environment:

```sh
make all
```

This rebuilds the desktop and web fonts, renders both review images, and runs
structural checks. The base drawing is Monaspace Argon 1.400; its pinned source
font and license are kept under `vendor/monaspace/` so builds remain reproducible.

## Design notes

Boopfont uses a 1152-unit cell on a 2000-unit em (0.576 em), about seven percent
more compact than its source drawing. Horizontal outlines, sidebearings, composite
placements, and terminal symbols are transformed together so every cell remains
aligned. The slashed-zero alternate is baked into the default glyph. Common
equality, comparison, arrow, markup, repeated-punctuation, colon, dotted-operator,
and shift ligatures are folded into the standard `liga` feature.

## License and provenance

Boopfont is a modified version of [Monaspace Argon](https://github.com/githubnext/monaspace),
originally designed by Lettermatic with GitHub Next. `Monaspace` and `Argon` are
Reserved Font Names and are not used as the name of this modified font.

Boopfont is distributed under the [SIL Open Font License 1.1](LICENSE.txt). You
may use, study, embed, modify, and redistribute it under the terms of that license.

