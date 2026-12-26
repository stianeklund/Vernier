# Design

Where the outlines come from is in [ORIGIN.md](../ORIGIN.md).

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
