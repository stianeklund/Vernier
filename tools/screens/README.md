# The screens of the design page

The design page (`vernier-demo.html`) shows the screens of RemoteRadioDisplay. These scripts take them from the
firmware itself, so the fonts, sizes and places on the page are those of the firmware.

- `demo/roles.json` is written by hand. It lists every kind of text, with its cut, its size and its place in the firmware.
- `demo/screens.json` and `demo/screens/` are made by `make_screens.py`: each text with its place, and each screen
  without its texts. The script stops if a text has no kind in `roles.json`, or another cut or size than it says.

You need them again only when the screens of the firmware change. The simulator needs clang, CMake, Ninja, and a copy
of LVGL from a finished build of the firmware (`managed_components/lvgl__lvgl`).

```
mkdir sim
git -C ../RemoteRadioDisplay archive HEAD main test/ui_sim tools assets/fonts dependencies.lock | tar -x -C sim
python tools/screens/patch_firmware.py sim
cmake -S sim/test/ui_sim -B build -G Ninja -DCMAKE_C_COMPILER=clang -DCMAKE_CXX_COMPILER=clang++ -DLVGL_DIR=path/to/lvgl__lvgl
ninja -C build render_800x480 render_1280x720
uv run --with fonttools --with pillow --with numpy tools/screens/make_screens.py sim build
uv run --with fonttools tools/make_demo.py
```

`patch_firmware.py` adds a log to the drawing code of that copy. The pictures stay the same. Put `sim` and `build`
outside this repository, or delete them afterwards.
