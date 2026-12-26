# Where the outlines of Vernier come from

Since version 2.000 (and its prototype 1.900), the letters, digits and most signs of Vernier are the outlines of
**Milford Bold by Roger White, 1994**, cleaned and changed as described below. Thank you, Roger White.

## The source files

| | |
|---|---|
| Downloaded | 26 December 2026, without login |
| Page | https://www.fontspace.com/milford-font-f5857 (listed as: Roger White, Public Domain) |
| File | https://www.fontspace.com/get/family/jmz2, `milford.zip`, 409682 bytes |

SHA-256:

```
c59531eeb77eb65d460234901aaee9ad9d95756d9b2a86d615caac8e10c94089  milford.zip
1d63d2bfa5a7fcd19b51984286020109d99402713cb8e8baa3d7b2db5ad1c774  MilfordBold-Mp7P.ttf
1e2c2a482088576a6d61b7f37facc9564f044f1150a903ce97ed3d2752a6f262  MilfordCondensedBold-ldjw.ttf
31c0b9c4d77f2f94c1b6a25c55a24aa6e34fc54e64ca17d77895abbb09a43239  MILF___B-3f89.txt
f3387136527be0f58ec7411c03ebd47fe95cef8aa12e51ca13552d44d5d029bd  MILFCD_B-6326.txt
```

`sources/milford/` has the two fonts, their readme files and the `info.txt` of the site, unchanged. The rest of the
family (12 styles) is not used and not here.

They are the same fonts that the older firmware of RemoteRadioDisplay used: its five bitmap files (Milford Bold 21, 29
and 54 px, Condensed Bold 21 px, regular 29 px) were made again from the download with lv_font_conv 1.5.3, and all
pixels, widths and kerning pairs are identical.

## The rights

Roger White wrote on the site of the fonts, rogersfonts.org.uk:

> Despite what is said in the readme files associated with the fonts all fonts on this site are now public domain, whether
> used for personal use or for commercial purposes. All that I ask is that the source is acknowledged if you are using any
> for commercial purposes

The site is gone. The words are in the web archive, read on 26 December 2026:
http://web.archive.org/web/20080724224405/http://www.rogersfonts.org.uk/body_index.html

**The readme files in the download still say something else**: copyright, no alteration or conversion, and a fee for
commercial use. We read them as older than the statement above, because it names them and says that it holds despite
them. This is our reading, not legal advice. The readme files are in `sources/milford/`, so you can judge for
yourself.

The name Milford is not used in the names of the fonts. Vernier itself is under the SIL Open Font License (`OFL.txt`).

## What was done to the outlines

1. **Cleaning** (`tools/clean_milford.py`, result in `design/milford-bold-clean.json`). Milford was made from scanned
   drawings. The outlines are scaled so that the capitals are 740 units high (from 752), new curves are fitted through
   them with points only at corners, extremes and the ends of straight parts, and edges, bars, stems and heights that
   are meant to be equal get equal values. Symmetrical letters get equal halves. The new line is at most 4.4 units (of
   1000) from the scaled original.
2. **Changes to some characters** (`edit_master` in `build_vernier.py`):
   - 2, 3, 5, 6, a and u: drawn again on Milford's points, with even curves where the scan had corners. At most 19
     units from Milford (upper left of the 3), 0.4 to 1.6 units on average.
   - 6: the end of the stroke is shorter, for a larger opening. The 9 is this 6 turned round.
   - Q: a longer tail. l: the foot of Milford's t.
3. **Four cuts** (`CUTS` in `build_vernier.py`). Vernier Wide is the cleaned letter at its own width. Vernier Keys,
   Vernier Text and Vernier Bold are narrower, and the strokes are corrected afterwards. In 2.100 the strokes of
   Vernier Text and of the digits of Vernier Bold were made thicker, to 0.216 of the height of the capitals. That is
   about the thickness of Milford Bold itself (0.218). Letters with little room inside got less of it. The digits of
   Vernier Bold also became 5.6 % wider. (Milford Condensed Bold is Milford Bold pressed to 84.7 % of its width, so it adds nothing to
   start from.)
4. **Added characters.** Accented letters and ligatures are put together from Milford's parts, with a new ring for å
   and Å (made more open in 2.000). The minus, dashes, underscore and ellipsis are rectangles; µ and € are made from u
   and C; ½ ¼ ¾ ¹ ² ³ and the slashed zero from the new digits (½ ¼ ¾ got more room around the slash in 2.000).
   Overlapping parts are merged.
5. **Kerning.** Milford's own pairs, also for accented letters, limited so that no pair comes closer than 46 units.
   Digits are never kerned.
6. **Signs that are not from Milford** (`design/own-signs.json`): `@ Δ Ω`, arrows, `∞ ■ ▲ ▶ ▼ ◀ ○ ● ✓` and the symbols
   `U+E000`, `U+E001` and `U+E010` to `U+E018`. They are the same as in version 1.300.

## The digits before version 1.900

The digits of versions 1.000 to 1.300 were drawn from a table of numbers that had been fitted to another font, BDP
Fox, and to the display of a radio. That table, its drawing code (in `vernier-studio.html` and the old
`build_vernier.py`), and the font files made with it are not in this
repository, which starts at version 2.100.

The new digits do not use any of it. For completeness: during the work on 26 December 2026, the old build script was
listed in a terminal, and so the old outlines and some of their stroke values were on screen once. The points of the
new digits come from the files in `sources/milford/` through the scripts, and the stroke thickness from the written
brief (in 2.000 sides 0.13 to 0.14 of the font size, tops thinner). For 2.100 the thickness was measured on Milford
Bold and chosen from pictures of the display.
