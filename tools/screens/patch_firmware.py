#!/usr/bin/env python3
"""Changes a scratch copy of RemoteRadioDisplay, for its simulator: it tells every text with its place in the code, and
can draw the screens without texts (NO_TEXT=1). Never run it on the project itself. README.md has the steps.

    python patch_firmware.py SIM
"""
import sys
from pathlib import Path

UI = Path(sys.argv[1]) / "main/ui"
if (UI.parents[1] / ".git").exists():
    sys.exit("This is a repository, not a scratch copy")


def change(name, *pairs):
    path = UI / name
    text = path.read_text(encoding="utf-8")
    for old, new in pairs:
        assert text.count(old) >= 1, (name, old)
        text = text.replace(old, new)
    path.write_text(text, encoding="utf-8", newline="\n")


LOC = "std::source_location loc = std::source_location::current()"
change("theme/painter.h",
       ('#include "lvgl.h"\n', '#include <source_location>\n#include <cstdio>\n#include <cstdlib>\n#include <cstring>\n#include "lvgl.h"\n'),
       ("void rect(const Rect &rect, lv_color_t color);", f"void rect(const Rect &rect, lv_color_t color, {LOC});"),
       ("float x, float y, const TextStyle &style);", f"float x, float y, const TextStyle &style, {LOC});"),
       ("DigitFont font, lv_color_t color);", f"DigitFont font, lv_color_t color, {LOC});"),
       ("void mask(const ShapeMask &mask, lv_color_t color);", f"void mask(const ShapeMask &mask, lv_color_t color, {LOC});"))
change("theme/painter.cpp",
       ("bool Painter::visible(", """static bool no_text() { static const bool no = std::getenv("NO_TEXT") != nullptr; return no; }
static const char *file_of(const std::source_location &loc) {
    const char *at = loc.file_name();
    for (const char *p = at; (p = std::strpbrk(p, "/\\\\")) != nullptr;) at = ++p;
    return at;
}
static bool in(const std::source_location &loc, std::initializer_list<const char *> files) {
    for (const char *f : files) if (std::strcmp(file_of(loc), f) == 0) return true;
    return false;
}
static unsigned rgb(lv_color_t c) { return c.red << 16 | c.green << 8 | c.blue; }

bool Painter::visible("""),
       ("void Painter::rect(const Rect &rect, lv_color_t color) {\n    const lv_area_t area = to_px(rect);\n    if (!visible(area)) return;\n",
        """void Painter::rect(const Rect &rect, lv_color_t color, std::source_location loc) {
    const lv_area_t area = to_px(rect);
    if (!visible(area)) return;
    std::printf("R\\t%s:%d\\t%.3f\\t%.3f\\t%.3f\\t%.3f\\t%06x\\n", file_of(loc), (int)loc.line(), rect.x, rect.y, rect.w, rect.h, rgb(color));
    const bool caret = in(loc, {"text_field.cpp"}) && rect.w == 3;
    if (no_text() && (caret || in(loc, {"lamp_word.cpp"}))) return;
"""),
       ("const TextStyle &style) {", "const TextStyle &style, std::source_location loc) {"),
       ("    float at = x * kScale;\n", """    if (text[0] != 0) std::printf("T\\t%s:%d\\t%.5f\\t%.5f\\t%d\\t%d\\t%d\\t%06x\\t%d,%d,%d,%d\\t%s\\n", file_of(loc), (int)loc.line(), x, y, (int)style.align,
                (int)style.size, (int)style.weight, rgb(style.color), (int)clip.x1, (int)clip.y1, (int)clip.x2, (int)clip.y2, text);
    if (no_text()) return;
    float at = x * kScale;
"""),
       ("DigitFont which, lv_color_t color) {\n", """DigitFont which, lv_color_t color, std::source_location loc) {
    std::printf("D\\t%s:%d\\t%.4f\\t%.4f\\t%.4f\\t%d\\t%06x\\t%c\\n", file_of(loc), (int)loc.line(), cell_x, cell_width, bottom, (int)which, rgb(color), digit);
    if (no_text()) return;
"""),
       ("void Painter::mask(const ShapeMask &mask, lv_color_t color) {\n    if (mask.empty() || !visible(mask.area())) return;\n",
        """void Painter::mask(const ShapeMask &mask, lv_color_t color, std::source_location loc) {
    if (mask.empty() || !visible(mask.area())) return;
    const lv_area_t &m = mask.area();
    std::printf("M\\t%s:%d\\t%d\\t%d\\t%d\\t%d\\t%06x\\n", file_of(loc), (int)loc.line(), (int)m.x1, (int)m.y1, (int)m.x2, (int)m.y2, rgb(color));
    if (no_text() && in(loc, {"function_word.cpp", "bottom_field.cpp", "filter_box.cpp", "line_field.cpp", "macros_key.cpp"})) return;
"""))
change("widgets/text_part.h", ('const char *text = "");', f'const char *text = "", {LOC});'),
       ("    TextStyle style_;", "    TextStyle style_;\n    std::source_location loc_;"))
change("widgets/text_part.cpp", ("const TextStyle &style, const char *text) {\n", "const TextStyle &style, const char *text, std::source_location loc) {\n    loc_ = loc;\n"),
       ("x_, y_, style_)", "x_, y_, style_, loc_)"))
change("widgets/key.h", ("TextSize largest = TextSize::k20);", f"TextSize largest = TextSize::k20, {LOC});"),
       ("    Label label_;", "    Label label_;\n    std::source_location loc_;"))
change("widgets/key.cpp", ("void Key::set_text(const char *text, TextSize largest) {\n", "void Key::set_text(const char *text, TextSize largest, std::source_location loc) {\n    loc_ = loc;\n"),
       ("y - shift, style)", "y - shift, style, loc_)"), ("y + shift, style)", "y + shift, style, loc_)"))
change("settings/macro_cell.h", ("    TextStyle style;\n", "    TextStyle style;\n    std::source_location loc;\n"),
       ("float x, float y, const TextStyle &style);", f"float x, float y, const TextStyle &style, {LOC});"),
       ("bool transmits, const MacroNameStyle &style);", f"bool transmits, const MacroNameStyle &style, {LOC});"))
change("settings/macro_cell.cpp", ("const char *text, float x, float y, const TextStyle &style) {", "const char *text, float x, float y, const TextStyle &style, std::source_location loc) {"),
       ("    line.style = style;", "    line.style = style;\n    line.loc = loc;"),
       ("bool transmits, const MacroNameStyle &style) {", "bool transmits, const MacroNameStyle &style, std::source_location loc) {"),
       (".weight = letters.weight});", ".weight = letters.weight}, loc);"), (".color = style.ink});", ".color = style.ink}, loc);"),
       ("line.y, line.style)", "line.y, line.style, line.loc)"))
