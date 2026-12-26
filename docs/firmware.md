# Vernier in firmware

How to use the font with the display library LVGL and in RemoteRadioDisplay.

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
