# Vernier

A free font for amateur radio displays: a large frequency, a clock, and many short labels on a dark screen.
This is version 2.100.

![The four cuts of Vernier](specimen.png)

- **Digits that stand still.** They all have the same width, so the frequency doesn't move sideways while you tune.
- **Made for small screens.** The strokes are bold and the shapes stay open, from about 16 px.
- **Symbols included.** Padlocks, a gear, an antenna, a loudspeaker and others for menus, plus arrows and `µ Ω Δ ∞`.
- **247 characters** in every cut: ASCII, all letters of Latin-1 such as `Æ Ø Å ß é ñ`, and signs.

The letters and digits are based on **Milford by Roger White** (1994). Thank you, Roger White.

## The four cuts

| File | Use it for |
|---|---|
| [`Vernier-Bold.otf`](Vernier-Bold.otf) | The frequency, the clock, and notes |
| [`VernierText-Bold.otf`](VernierText-Bold.otf) | Labels in tight places |
| [`VernierWide-Bold.otf`](VernierWide-Bold.otf) | Labels with room around them |
| [`VernierKeys-Bold.otf`](VernierKeys-Bold.otf) | Large words and numbers on keys |

## Try it

Download [`vernier-demo.html`](vernier-demo.html) and open it in a browser. It is one file and works without a network.

![The design tool: a radio screen, and the font and size of the chosen text](docs/design-tool.png)

The page shows 27 screens of a radio display, at 800×480 and 1280×720. Click a text to see its cut and size, and change
them. It warns you when a text no longer fits. You can compare versions, and copy your changes as a short list. The page
also has a place for your own text, and a view of every character.

## Use it on a display

For [LVGL](https://lvgl.io), convert a cut to a C file with
[lv_font_conv](https://github.com/lvgl/lv_font_conv):

```
npx lv_font_conv@1.5.3 --size 26 --bpp 4 --font VernierWide-Bold.otf --autohint-off \
  -r 0x20-0x7E --format lvgl --no-compress --lv-include lvgl.h -o ui_font_wide_26.c
```

**Keep `--autohint-off`.** Without it, some sizes come out pressed or stretched.

`firmware/` has the digits of the frequency as finished C files. [docs/firmware.md](docs/firmware.md) has the details,
the codes and sizes for the symbols, and how RemoteRadioDisplay uses the font.

## Build it

You need [uv](https://docs.astral.sh/uv/), and Node.js for the second line:

```
uv run --with fonttools --with numpy --with skia-pathops build_vernier.py
uv run tools/make_firmware.py
uv run --with fonttools tools/make_demo.py
uv run --with fonttools tools/make_release.py
```

| Path | What it is |
|---|---|
| `design/` | The outlines, from which `build_vernier.py` makes the four fonts |
| `sources/milford/` | The files of Milford, unchanged |
| `demo/` | The parts of the demo page. `roles.json` lists every kind of text on the display |
| `tools/` | Scripts that clean the source, compare versions, and make the page, C files and zip |

## More

- [docs/design.md](docs/design.md): all characters, stroke widths and design choices
- [ORIGIN.md](ORIGIN.md): where the outlines come from, the rights, and every change
- [CHANGELOG.md](CHANGELOG.md): what is new in each version

## License

The fonts, the files made from them and the scripts are under the [SIL Open Font License 1.1](OFL.txt). You may use, change and
share them, also in products you sell, but not sell the fonts by themselves. Roger White declared the Milford fonts
public domain and asked commercial users to name the source, so please name Roger White if you share this font.
