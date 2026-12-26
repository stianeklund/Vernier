# Vernier

Vernier is a free font for amateur radio displays: a large frequency, a clock, and many short labels on a dark screen.

Its letters and digits are based on **Milford by Roger White** (1994). Roger White declared the Milford fonts public
domain, and asked commercial users to name the source. Thank you, Roger White. [ORIGIN.md](ORIGIN.md) has that
statement, the source files, and all changes to the outlines.

The font comes in four cuts:

- **Vernier Bold** is for the frequency and the clock. Every digit has the same width, so the numbers don't move
  sideways while you tune. It also works as a lighter weight for notes.
- **Vernier Text** is for labels in tight places, from about 16 to 36 px.
- **Vernier Wide** is for labels with room around them.
- **Vernier Keys** is for large words and numbers on keys. It is Vernier Wide, 8 % narrower with the same strokes, so the
  text can be larger on the same key.

![The four cuts of Vernier](specimen.png)

To try the font, open `vernier-demo.html` in a browser. You can type your own text, look at every character, and change
the fonts on the screens of a radio display. The page works without a network.

## Try other fonts and sizes on the display

`vernier-demo.html` shows 27 screens of RemoteRadioDisplay, for 800×480 and 1280×720:

1. Click a text. All texts of the same kind get an outline, and the panel shows their cut and size.
2. Change the cut, size, letter spacing, thickness or colour. A red mark shows a text that no longer fits, and by how
   many pixels.
3. Hold "Hold to see defaults" to compare, or show the defaults or a saved version beside the picture.
4. Save what you like as a version. The browser keeps it.
5. "Copy my changes" gives a short list with the places in the firmware. "Paste changes" reads that list again.

## Files

| File | What it is |
|---|---|
| `Vernier-Bold.otf` | The font for the frequency and the clock |
| `VernierText-Bold.otf` | The font for labels in tight places |
| `VernierWide-Bold.otf` | The font for other labels |
| `VernierKeys-Bold.otf` | The font for large keys |
| `vernier-demo.html` | The page to try the font |
| `firmware/` | The digits of the frequency as C files for the display library LVGL |
| `ORIGIN.md` | Source, rights and all changes to the outlines |
| `OFL.txt` | The license |

`dist/Vernier-2.100.zip` holds these files, this README and its picture. The repository also has what you need to
build the fonts:

| File | What it is |
|---|---|
| `sources/milford/` | The files of Milford, unchanged |
| `design/` | The outlines: Milford Bold after cleaning, and the signs that Milford doesn't have |
| `build_vernier.py` | Builds the four fonts from `design/` |
| `tools/clean_milford.py` | Makes the cleaned outlines from the source |
| `tools/make_firmware.py` | Makes the files in `firmware/` (needs Node.js) |
| `demo/`, `tools/make_demo.py` | The parts of the demo page, and the script that joins them |
| `demo/roles.json` | Every kind of text on the display, with its cut, size and place in the firmware |
| `tools/screens/` | Takes the screens of the demo page from the firmware |
| `tools/compare_fonts.py` | Lists every difference between two versions of the fonts |
| `tools/make_release.py` | Makes the zip file |

To build everything, with [uv](https://docs.astral.sh/uv/):

```
uv run --with fonttools --with numpy --with skia-pathops build_vernier.py
uv run tools/make_firmware.py
uv run --with fonttools tools/make_demo.py
uv run --with fonttools tools/make_release.py
```

## Characters

All cuts have the same 247 characters:

- All printable ASCII
- All letters of Latin-1: `À` to `ÿ`, so also `Æ Ø Å Ä Ö Ü ß é ñ ç ð þ`
- `Œ œ Š š Ž ž Ÿ`
- Signs and units: `− ± × ÷ ° µ Ω Δ ∞ – — … · • € ½ ¼ ¾ ¹ ² ³`
- Curly quotes: `‘ ’ “ ” ‚ „ ‹ › « »`
- Arrows and marks: `← ↑ → ↓ ↔ ⇄ ▶ ◀ ▲ ▼ ■ ● ○ ✓`
- `U+2212` minus: as wide as `+`, so a RIT offset doesn't move when its sign changes
- `U+2007` and `U+2008`: blanks one digit and one period wide
- Ω, Δ and µ on both of their codes: `U+2126` and `U+03A9`, `U+2206` and `U+0394`, `U+00B5` and `U+03BC`
- `U+E000` closed padlock, `U+E001` open padlock, `U+E030` slashed zero (private-use codes)
- Symbols for a display, also private-use codes:

| Code | Symbol | Code | Symbol | Code | Symbol |
|---|---|---|---|---|---|
| `U+E010` | Gear, settings | `U+E013` | Display | `U+E016` | Audio |
| `U+E011` | Main screen | `U+E014` | Antenna | `U+E017` | Macros |
| `U+E012` | Meters | `U+E015` | CW | `U+E018` | CAT and transverter |

Letters are kerned, for example `AV`, `To`, `LY` and `P.`. Digits, colon, spaces, signs and symbols are never kerned,
so numbers stay in place.

## Use in RemoteRadioDisplay

Put the four `.otf` files in `assets/fonts` and run `tools/make_ui_fonts.py` of that project. It makes all font files
of the display. The cuts are used for:

| Cut | Used for |
|---|---|
| Vernier Bold | The frequency, the clock and notes |
| Vernier Text | Labels in tight places |
| Vernier Wide | Other labels, names of macros |
| Vernier Keys | The keys for bands and modes, 32 px on 800×480 and 48 px on 1280×720 |

**The digits of 2.100 need more room than those of 2.000.** They are 5.6 % wider: 0.528 of the font size, before 0.5.
A frequency such as 14.205.040 becomes 4.8 % wider, because the periods are as before. A layout made for 2.000 must
be changed before it gets the new files:

| | 2.000 | 2.100 |
|---|---|---|
| `kDigitEm` in `widgets/frequency.h` | 0.5 | 0.528 |
| Cells of digit and period, 800×480 | 57, 38 and 31, 21 | 60, 39 and 33, 20 |
| Cells of digit and period, 1280×720 | 93, 63 and 51, 33 | 99, 61 and 53, 35 |
| `kClockWidth` in `main_screen/top_layout.h` | 145 | 152 |
| Start of the clock, from the left side of the RX mark | 55 | 52 |

The capitals are 0.74 of the font size high: `kCapitalHeight = 0.74f` in `main/ui/theme/typography.h`.

If you only want the digits of the frequency, copy the four files in `firmware/` to `main/ui/theme/fonts/`. They have
the digits and the period in 62 and 114 px for the 800×480 screen, and 101 and 187 px for the 1280×720 screen.

## Convert for LVGL

Use `--autohint-off` for every size and every cut, after `--font`:

```
npx lv_font_conv@1.5.3 --size 26 --bpp 4 --font VernierWide-Bold.otf --autohint-off \
  -r 0x20-0x7E --format lvgl --no-compress --lv-include lvgl.h -o ui_font_wide_26.c
```

Without it, the converter rounds the height of the letters to whole pixels but leaves their width alone. Letters then
look pressed or stretched. In Vernier Wide at 39 px, the 0 became 28 px high; its shape needs 29.8 px. At 20 px, `H`
became 16 px high instead of 14.8 px. With `--autohint-off` all sizes keep their shape, and the edges are about as
sharp.

## The symbols

The symbols from `U+E010` sit in a square cell that is as wide as the font size: 24 px gives a cell of 24 by 24
pixels. The middle of the cell is on the middle of the capitals. Each cut is drawn for its own sizes, and there
straight edges fall on whole pixels:

| Symbols | 800×480 | 1280×720 |
|---|---|---|
| Menu and padlock, `0xE000,0xE011-0xE018` | Vernier Text, 24 px | Vernier Bold, 36 px |
| Gear of 28, `0xE010` | Vernier Bold, 28 px | Vernier Bold, 42 px |
| Gear of 32, `0xE010` | Vernier Text, 32 px | Vernier Text, 48 px |

Other sizes work too, with softer edges. To make a small LVGL font with only the symbols of the menu and the padlock
(about 1.5 KB at 24 px, 3.3 KB at 36 px):

```
npx lv_font_conv@1.5.3 --size 24 --bpp 4 --font VernierText-Bold.otf \
  --autohint-off --no-kerning -r 0xE000,0xE011-0xE018 --format lvgl --no-compress \
  --lv-include lvgl.h -o ui_font_symbols_24.c
```

The edges of the symbols are already on whole pixels. The baseline is 3 px above the lower edge of the cell at
24 px, 5 px at 36 px, 4 px at 28 and 32 px, and 6 px at 42 and 48 px. The padlock is narrower, 0.6 of the font size,
and stands on the baseline.

## Design notes

- **Letters.** Milford Bold, cleaned. A few differ on purpose: `l` has a small foot, so that it doesn't look like an
  `I`, the tail of `Q` is longer, and `6` and `9` are more open.
- **Strokes.** All cuts look equally dark beside each other; only the letters of Vernier Bold are a little lighter, for
  notes. Letters with little room inside, such as `a`, `e`, `m` and `B`, have slightly thinner strokes. The sides of
  the digits are thicker than their tops. In thousandths of the font size:

  | Cut | Stem of `H` | Side of `0` | Top of `0` | Width of a digit |
  |---|---|---|---|---|
  | Vernier Bold | 148 | 160 | 110 | 528 |
  | Vernier Text | 160 | 160 | 103 | 508 |
  | Vernier Wide | 161 | 163 | 103 | 584 |
  | Vernier Keys | 161 | 163 | 103 | 548 |

- **Heights.** The same in all cuts: capitals 740, digits 764 with their round ends, small letters 560.
- **Kerning.** Milford's pairs. No pair is moved closer than 46 units, one pixel at 22 px.
- **Signs and symbols.** Milford has no arrows, padlocks or symbols for a display. Those were drawn for this font.

## License

The fonts, the files made from them and the scripts are under the SIL Open Font License 1.1, see `OFL.txt`. You may
use, change and share them. No font name is reserved, so changed and converted versions may keep the name Vernier. If
you share them, please also name Roger White.

## Changelog

### 2.100 (2026-12-26)

- New: the cut Vernier Keys.
- Thicker strokes in Vernier Text (stem of `H` 160, before 140) and in Vernier Bold (letters 148, before 126; sides of
  the digits 160, before 137).
- **Wider digits.** In Vernier Bold 528, before 500. In Vernier Text 508, before 500. Old layouts need more room for
  the frequency and the clock, see "Use in RemoteRadioDisplay". Most letters of these two cuts are also slightly wider.
- Vernier Wide, all symbols, and the heights of letters and digits are the same as in 2.000.
- The README now says to convert with `--autohint-off`, and why.

### 2.000 (2026-12-26)

- New: all letters, digits and most signs now come from Milford Bold by Roger White.
- New: the cut Vernier Wide.
- New: 47 characters, such as curly quotes, `€`, `½` and `Œ`.
- New: the demo page.
- The widths of digits, period and colon in Vernier Bold and all symbols are the same as in 1.300.
- Against the prototype 1.900, only five characters look different: the ring on `Å` and `å` is more open, and `½ ¼ ¾`
  have more room around the slash. All widths, kerning and line heights are the same.

### 1.000 to 1.300 (2026-12-26)

These versions had other letters and digits. They are replaced, see the end of [ORIGIN.md](ORIGIN.md). The padlocks
and the symbols from `U+E010` came with them and are still here.
