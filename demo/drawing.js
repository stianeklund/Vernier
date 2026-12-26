// The texts of a radio screen, placed and drawn as the firmware does it: every letter on a whole pixel, no hinting
const DISPLAYS = { "800x480": { width: 800, height: 480, scale: 1 }, "1280x720": { width: 1280, height: 720, scale: 1.5 } };
const GROUPS = DATA.roles.groups.map(([title, roles]) => ({ title, roles }));
const ROLES = new Map(GROUPS.flatMap(({ roles }) => roles).map((role) => [role.id, role]));
const CUT_BY_NAME = new Map(CUTS.map((c) => [c.name, c]));
const CAPITALS = 0.74;  // Their height, as a share of the size
const TRIANGLE_WIDTH = 11;

const wholePixel = (value) => Math.floor(value + 0.501);
const hasOwnSizes = (role) => typeof role.size === "object";  // The frequency has another size on each display
const defaultSize = (role, display) => hasOwnSizes(role) ? role.size[display] : role.size;
const inPixels = (size, display) => Math.round(size * DISPLAYS[display].scale);

/** Outline, box and distance to the next letter. Kerning comes from the font itself */
const letters = (() => {
  const known = new Map(), pairs = new Map(), pen = document.createElement("canvas").getContext("2d");
  const letter = (cutName, c) => {
    const key = cutName + c;
    if (!known.has(key)) {
      const [advance, outline] = CUT_BY_NAME.get(cutName).glyphs[c] ?? [0, ""];
      const numbers = (outline.match(/-?[\d.]+/g) ?? []).map(Number), xs = numbers.filter((_, i) => i % 2 === 0), ys = numbers.filter((_, i) => i % 2);
      known.set(key, { advance, path: new Path2D(outline), empty: !xs.length, left: Math.min(...xs), right: Math.max(...xs), low: Math.min(...ys), high: Math.max(...ys) });
    }
    return known.get(key);
  };
  const kerning = (cutName, a, b) => {
    const key = cutName + a + b;
    if (!pairs.has(key)) {
      pen.font = `1000px "${cutName}"`;
      const width = (text) => pen.measureText(text).width;
      pairs.set(key, Math.round(width(a + b) - width(a) - width(b)));
    }
    return pairs.get(key);
  };
  const stem = (cutName) => { const { left, right } = letter(cutName, "I"); return right - left; };
  return { letter, kerning, stem };
})();

/** The look of a kind of text, with the changes. A text that the firmware made smaller itself keeps that until its cut or size is changed */
function lookOf(item, changes, display) {
  const role = ROLES.get(item.role), change = changes[item.role] ?? {};
  const size = hasOwnSizes(role) ? change.sizes?.[display] : change.size;
  const chosen = change.cut !== undefined || size !== undefined;
  return {
    cut: change.cut ?? (chosen ? role.cut : item.cut ?? role.cut),
    size: size ?? (chosen ? defaultSize(role, display) : item.size ?? defaultSize(role, display)),
    spacing: change.spacing ?? 0,
    thickness: change.thickness ?? 0,
    color: change.color ?? `#${item.color}`,
  };
}

/** From every letter to the next one, in pixels, The font files have widths and kerning in sixteenths of a pixel */
function steps(item, look, scale) {
  const pixels = Math.round(look.size * scale), role = ROLES.get(item.role), text = [...item.text];
  const sixteenths = (units) => Math.round(units * pixels / 1000 * 16) / 16;
  return text.map((c, i) => {
    const advance = sixteenths(letters.letter(look.cut, c).advance), after = text[i + 1];
    const step = role.whole_steps && look.cut === role.cut ? Math.round(advance) : advance + (after ? sixteenths(letters.kerning(look.cut, c, after)) : 0);
    return step + look.spacing * scale;
  });
}

/** The digits of a frequency stand in cells of whole pixels. They keep their right side and their middle */
function placeCells(item, look, display) {
  const { scale } = DISPLAYS[display], role = ROLES.get(item.role), size = defaultSize(role, display), text = [...item.text];
  const cell = (c, own) => Math.round((look.cut === role.cut ? own * look.size / size : letters.letter(look.cut, c).advance * look.size * scale / 1000) + look.spacing * scale);
  const digit = cell("0", item.cells[0]), point = cell(".", item.cells[1]);
  const widths = text.map((c) => c === "." ? point : digit), width = widths.reduce((sum, w) => sum + w, 0);
  const middle = item.y - size * CAPITALS / 2, pixels = Math.round(look.size * scale);
  let left = item.x - width;
  const glyphs = text.map((c, i) => {
    const start = left;
    left += widths[i];
    return { c, x: start };
  });
  return { glyphs, pixels, baseline: wholePixel((middle + look.size * CAPITALS / 2) * scale), left: item.x - width, right: item.x };
}

function placeLine(item, look, display, before) {
  const { scale } = DISPLAYS[display], widths = steps(item, look, scale);
  const width = widths.reduce((sum, w) => sum + w, 0), whole = width + (item.triangle ? (item.triangle + TRIANGLE_WIDTH) * scale : 0);
  const start = Math.fround(before ? before.right + item.after[1] * scale : item.x * scale - { left: 0, centre: whole / 2, right: whole }[item.align]);
  let at = start;
  const glyphs = [...item.text].map((c, i) => {
    const x = Math.floor(at + 0.5);
    at = Math.fround(at + widths[i]);
    return { c, x };
  });
  const caret = item.caret && start + widths.slice(0, item.caret[0]).reduce((sum, w) => sum + w, 0);
  return { glyphs, pixels: Math.round(look.size * scale), baseline: wholePixel((item.y + look.size * CAPITALS / 2) * scale), left: start, right: start + width, caret };
}

/** What a text really covers, in pixels */
function inkOf({ glyphs, pixels, baseline, right }, look, item, scale) {
  const box = [Infinity, Infinity, -Infinity, -Infinity], more = strokeWidth(look, pixels) / 2;
  for (const { c, x } of glyphs) {
    const letter = letters.letter(look.cut, c);
    if (letter.empty) continue;
    box[0] = Math.min(box[0], x + letter.left * pixels / 1000 - more);
    box[1] = Math.min(box[1], baseline - letter.high * pixels / 1000 - more);
    box[2] = Math.max(box[2], x + letter.right * pixels / 1000 + more);
    box[3] = Math.max(box[3], baseline - letter.low * pixels / 1000 + more);
  }
  if (item.triangle) box[2] = Math.max(box[2], right + (item.triangle + TRIANGLE_WIDTH) * scale);
  return box;
}

/** Thickness is a change of the stems in percent. Half of it goes to each side of a stroke */
const strokeWidth = (look, pixels) => letters.stem(look.cut) * look.thickness / 100 * pixels / 1000;

/** Every text of a screen with its place */
function layOut(screen, display, changes) {
  const items = DATA.screens[screen][display], placed = [];
  const place = (i) => placed[i] ??= (() => {
    const item = items[i], look = lookOf(item, changes, display);
    const line = item.cells ? placeCells(item, look, display) : placeLine(item, look, display, item.after && place(item.after[0]));
    return { item, look, changed: item.role in changes, ...line, ink: inkOf(line, look, item, DISPLAYS[display].scale) };
  })();
  items.forEach((_, i) => place(i));
  return placed;
}

const scratch = document.createElement("canvas").getContext("2d", { willReadFrequently: true });

/** Fills the letters. A thinner preview cuts away an outline, which must not touch what is behind the text */
function drawLetters(pen, { glyphs, pixels, baseline, look, ink }, color) {
  const width = strokeWidth(look, pixels) * 1000 / pixels, thinner = width < 0;
  const target = thinner ? scratch : pen, dx = thinner ? Math.floor(ink[0]) - 4 : 0, dy = thinner ? Math.floor(ink[1]) - 4 : 0;
  if (thinner) {
    scratch.canvas.width = Math.ceil(ink[2]) - dx + 8;
    scratch.canvas.height = Math.ceil(ink[3]) - dy + 8;
  }
  target.fillStyle = target.strokeStyle = color;
  target.lineWidth = Math.abs(width);
  for (const { c, x } of glyphs) {
    const { path } = letters.letter(look.cut, c);
    target.setTransform(pixels / 1000, 0, 0, -pixels / 1000, x - dx, baseline - dy);
    target.fill(path);
    if (!width) continue;
    if (thinner) target.globalCompositeOperation = "destination-out";
    target.stroke(path);
    target.globalCompositeOperation = "source-over";
  }
  target.setTransform(1, 0, 0, 1, 0, 0);
  if (thinner && scratch.canvas.width && scratch.canvas.height) pen.drawImage(scratch.canvas, dx, dy);
}

function drawText(pen, text, display, tint) {
  const { scale } = DISPLAYS[display], { item, right, left, caret } = text, color = tint ?? text.look.color;
  const box = (x, y, width, height, fill) => {
    const x0 = wholePixel(x), y0 = wholePixel(y * scale);
    pen.fillStyle = fill;
    pen.fillRect(x0, y0, wholePixel(x + width) - x0, wholePixel((y + height) * scale) - y0);
  };
  if (item.bar) box(left, item.bar[0], right - left - 0.05 * scale, item.bar[1], `#${item.bar[2]}`);
  drawLetters(pen, text, color);
  if (item.triangle) {
    const x = right + item.triangle * scale, y = item.y * scale;
    pen.fillStyle = item.triangle_color && !tint ? `#${item.triangle_color}` : color;
    pen.beginPath();
    pen.moveTo(x, y - 3 * scale);
    pen.lineTo(x + 11 * scale, y - 3 * scale);
    pen.lineTo(x + 5.5 * scale, y + 4 * scale);
    pen.fill();
  }
  if (item.caret) box(caret, item.caret[1], 3 * scale, item.caret[2], `#${item.caret[3]}`);
}

const pictures = new Map();

/** The screen without its texts, as the firmware draws it */
async function pictureOf(screen, display) {
  const key = `${screen} ${display}`;
  if (!pictures.has(key)) pictures.set(key, await createImageBitmap(new Blob([bytes(DATA.pictures[screen][display])], { type: "image/png" })));
  return pictures.get(key);
}
