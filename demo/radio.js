// The main screen of the display, drawn at 800 x 480
const PANEL = "#101418", OFF = "#393c42", DIM = "#63656b", GREY = "#949ea5", KEY = "#23272e", LINE = "#2e333a", WHITE = "#fff";
const AMBER = "#efaa39", GREEN = "#52d784", BLUE = "#1886e7", RED = "#ff4131", PINK = "#d669ce";
const FUNCTION_CELLS = [16, 100, 184, 269, 353, 437, 537, 622, 706];
const METER = { x: 65, step: 9, blocks: 30, blue: 15 };
const BANDS = [["160 m", 1.8, 2, 1840000], ["80 m", 3.5, 3.8, 3650000], ["60 m", 5.25, 5.45, 5357000], ["40 m", 7, 7.2, 7025420], ["30 m", 10.1, 10.15, 10118000],
  ["20 m", 14, 14.35, 14195000], ["17 m", 18.068, 18.168, 18130000], ["15 m", 21, 21.45, 21285000], ["12 m", 24.89, 24.99, 24950000],
  ["10 m", 28, 29.7, 28495000], ["6 m", 50, 52, 50150000]];
const MODES = ["LSB", "USB", "CW", "CW-R", "FSK", "FSK-R", "AM", "FM"], AGC = ["SLOW", "FAST", "OFF"], ANTENNAS = ["Triband", "Inverted V", "Vertical"];
const LIMITS = [100000, 54000000];

const SCENES = {
  "Receive": { a: 14195000, mode: "USB", antenna: 0, split: false, rit: false, level: 21, peak: 22, on: ["AT", "PRE", "NR", "NB"] },
  "Split": { a: 14195000, mode: "USB", antenna: 0, split: true, rit: false, level: 26, peak: 25, on: ["AT", "PRE", "NR", "NB"] },
  "CW with RIT": { a: 7025420, mode: "CW", antenna: 1, split: false, rit: true, level: 15, peak: 16, on: ["BK-IN", "AT", "PRE", "NB"] },
  "Choose a band": { a: 14195000, mode: "USB", antenna: 0, split: false, rit: false, level: 21, peak: 22, on: ["AT", "PRE", "NR", "NB"], strip: "BAND" },
};
const state = {};

function showScene(scene) {
  Object.assign(state, { b: 14202300, agc: 0, xit: false, data: false, strip: null }, scene, { on: new Set(scene.on) });
  draw();
}

// y is the middle of the capitals
function word(text, x, y, size, { font = "Text", color = WHITE, anchor = "start", spacing = 0 } = {}) {
  const family = font === "Bold" ? "Vernier" : `Vernier ${font}`;
  return `<text x="${x}" y="${y + size * 0.37}" font-family="${family}" font-size="${size}" fill="${color}" text-anchor="${anchor}" letter-spacing="${spacing}">${text}</text>`;
}
const box = (x, y, w, h, color) => `<rect x="${x}" y="${y}" width="${w}" height="${h}" fill="${color}"/>`;
const frame = (x, y, w, h, line, color) => `<rect x="${x + line / 2}" y="${y + line / 2}" width="${w - line}" height="${h - line}" fill="none" stroke="${color}" stroke-width="${line}"/>`;
const arrow = (x, y, color) => `<path d="M${x} ${y - 3}h11l-5.5 6.5z" fill="${color}"/>`;

function textWidth(text, size, font) {
  const glyphs = CUTS.find((c) => c.name === (font === "Bold" ? "Vernier" : `Vernier ${font}`)).glyphs;
  return [...text].reduce((sum, c) => sum + glyphs[c][0], 0) * size / 1000;
}

/** A word in the middle of a key, with an arrow if the key opens a choice */
function keyWord(text, middle, y, size, color, opens) {
  if (!opens) return word(text, middle, y, size, { font: "Wide", color, anchor: "middle" });
  const width = textWidth(text, size, "Wide");
  const x = middle - (width + 16) / 2;
  return word(text, x, y, size, { font: "Wide", color }) + arrow(x + width + 5, y, color);
}

const key = (name, label, on, [x, y, w, h], content) =>
  `<g data-key="${name}" role="button" tabindex="0" aria-label="${label}"${on === null ? "" : ` aria-pressed="${on}"`}><rect x="${x}" y="${y}" width="${w}" height="${h}" fill="${PANEL}"/>${content}</g>`;

function meters() {
  let out = "";
  [["S", 25, WHITE], ["ALC", 52, GREY], ["SWR", 79, GREY]].forEach(([name, y, color], row) => {
    out += word(name, 16, y + 11, 22, { color });
    for (let i = 0; i < METER.blocks; i++) {
      const lit = row === 0 && (i < state.level || i === state.peak);
      out += box(METER.x + i * METER.step, y, 7, 22, lit ? (i < METER.blue ? BLUE : RED) : OFF);
    }
  });
  for (const [text, x] of [["1", 87], ["3", 113.5], ["5", 140], ["7", 167.5], ["9", 194.5]]) out += word(text, x, 12.5, 22, { anchor: "middle" });
  for (const [text, x] of [["20", 240], ["40", 294], ["60", 329]]) out += word(text, x, 12.5, 22, { color: RED, anchor: "middle" });
  for (const [text, x] of [["1", 73], ["1.5", 118.5], ["2", 172.5], ["3", 199.5]]) out += word(text, x, 113, 22, { color: GREY, anchor: "middle" });
  return out + word("∞", 323.5, 113, 28, { color: GREY, anchor: "middle" });
}

function filter() {
  const cw = state.mode.startsWith("CW");
  const [shape, low, high] = cw ? ["400,100 411,66 433,66 444,100", ["450", 402], ["950", 442]] : ["369,100 384,66 469,66 484,100", ["200", 375], ["2800", 476]];
  return word("FILTER A", 360, 20, 20, { font: "Wide", color: AMBER }) + arrow(448, 20, AMBER) + word(cw ? "500" : "2.6k", 520, 20, 20, { anchor: "end" })
    + `<polygon points="${shape}" fill="${PINK}"/>` + box(360, 100, 160, 1.5, GREY)
    + word(low[0], low[1], 113, 20, { anchor: "middle" }) + word(high[0], high[1], 113, 20, { anchor: "middle" });
}

function gains() {
  const row = (name, y, end) => word(name, 546, y, 22, { color: GREY }) + box(578, y - 3, 203, 6, OFF) + box(578, y - 3, end - 578, 6, GREEN) + box(end - 1, y - 11, 6, 22, WHITE);
  return row("AF", 68, 668) + row("RF", 109, 779);
}

const clock = () => new Date().toISOString().slice(11, 19);

function functions() {
  const cw = state.mode.startsWith("CW");
  const names = [[cw ? "BK-IN" : "VOX"], ["XVTR"], ["AT", true], [cw ? "CARR" : "PROC"], ["PRE"], ["ATT"], ["NOTCH", true, 18], ["NR", true], ["NB", true]];
  return names.map(([name, opens, size = 20], i) => {
    const on = state.on.has(name), x = FUNCTION_CELLS[i], text = on && (name === "NR" || name === "NB") ? `${name}1` : name;
    return key(name, name, on, [x, 128, 78, 40], keyWord(text, x + 39, 147, size, on ? AMBER : DIM, opens) + box(x, 163, 78, 5, on ? AMBER : OFF));
  }).join("");
}

const digits = (hertz) => String(hertz).replace(/\B(?=(\d{3})+$)/g, ".");

/** The frequency in digits that all have the same width; the halves of a digit tune up and down */
function frequency() {
  const text = digits(state.a), right = 641.4, size = 114;
  let out = word(text, right, 234, size, { font: "Bold", anchor: "end" }), x = right, step = 1;
  for (const c of [...text].reverse()) {
    const width = textWidth(c, size, "Bold");
    x -= width;
    if (c === ".") continue;
    out += `<rect class="digit" data-step="${step}" x="${x}" y="180" width="${width}" height="53"/><rect class="digit" data-step="${-step}" x="${x}" y="233" width="${width}" height="53"/>`;
    step *= 10;
  }
  out = `<g data-key="frequency" role="spinbutton" tabindex="0" aria-label="Frequency" aria-valuenow="${state.a}" aria-valuetext="${text}">${out}</g>`;
  out += box(659, 204, 56, 56, BLUE) + word("A", 687, 232, 40, { anchor: "middle" });
  if (state.split) out += word(digits(state.b), right, 325, 62, { font: "Bold", color: GREY, anchor: "end" }) + frame(665, 302, 44, 44, 3, RED) + word("B", 687, 324, 28, { anchor: "middle" });
  return out;
}

const signed = (kilohertz, places) => (kilohertz < 0 ? "−" : "+") + Math.abs(kilohertz).toFixed(places);

function choices() {
  const band = currentBand();
  const offset = (state.b - state.a) / 1000;
  const list = (name, value, x, w, color = AMBER) => key(name, `${name} ${value}`, null, [x, 372, w, 68],
    keyWord(name, x + w / 2, 390, 20, color, color === AMBER) + word(value, x + w / 2, 420, 26, { font: "Wide", anchor: "middle", spacing: 1 }));
  const lamp = (name, on, value, x) => key(name, name, on, [x, 368, 78, 72],
    (name === "DATA" && state.mode.startsWith("CW") ? "" : box(x, 368, 78, 5, on ? AMBER : OFF)) + word(name, x + 39, 390, 20, { font: "Wide", color: on ? AMBER : DIM, anchor: "middle" })
    + word(on ? value : "OFF", x + 39, 420, 26, { font: "Wide", color: on ? WHITE : DIM, anchor: "middle", spacing: 1 }));
  return list("MODE", state.mode, 18, 78) + lamp("DATA", state.data, "ON", 100) + list("BAND", band ? band[0] : "—", 181, 78)
    + list("AGC", AGC[state.agc], 272, 78) + list("ANT", ANTENNAS[state.antenna], 353, 170, GREY)
    + lamp("SPLIT", state.split, signed(offset, Math.abs(offset) < 100 ? 1 : 0), 537) + lamp("RIT", state.rit, "+0.12", 622) + lamp("XIT", state.xit, "+0.05", 706);
}

function macros() {
  const names = ["20M FT8", "10M FT8", "30M CW", "CQ CALL", "TNX 73", "F6"];
  return box(0, 442, 800, 1, "#2f363d") + names.map((name, i) => word(name, 77.5 + i * 131, 461.5, 18, { font: "Wide", color: i === 5 ? DIM : WHITE, anchor: "middle" })
    + (i ? box(12 + i * 131, 451, 1, 20, "#2f363d") : "")).join("");
}

const currentBand = () => BANDS.find(([, low, high]) => state.a >= low * 1e6 && state.a <= high * 1e6);

/** The keys to choose a band or a mode. They lie over the bottom of the screen */
function strip() {
  const bands = state.strip === "BAND", columns = bands ? 6 : 4, width = (536 - 6 * (columns - 1)) / columns;
  const names = bands ? BANDS.map(([name]) => name.replace(" m", "")) : MODES;
  const chosen = bands ? BANDS.indexOf(currentBand()) : MODES.indexOf(state.mode);
  const face = (x, y, w, h, text, size, on, font) => box(x, y, w, h, on ? AMBER : KEY) + word(text, x + w / 2, y + h / 2, size, { font, color: on ? "#000" : WHITE, anchor: "middle" });
  const keys = names.map((name, i) => {
    const x = 16 + (i % columns) * (width + 6), y = 378 + Math.floor(i / columns) * 52;
    return key(`choose ${i}`, bands ? BANDS[i][0] : name, i === chosen, [x, y, width, 46], face(x, y, width, 46, name, 32, i === chosen, "Keys"));
  });
  const data = bands ? "" : box(561, 382, 1, 88, LINE) + key("strip data", "DATA", state.data, [570, 378, 104, 98], face(570, 378, 104, 98, "DATA", 24, state.data, "Wide"));
  return box(0, 368, 800, 112, PANEL) + box(0, 368, 800, 3, AMBER) + keys.join("") + data + box(687, 382, 1, 88, LINE)
    + key("close", "Close", null, [688, 371, 112, 109], word(state.strip, 740, 404, 18, { font: "Wide", color: AMBER, anchor: "middle" }) + word("CLOSE", 740, 444, 20, { font: "Wide", anchor: "middle" }));
}

const radio = element("radio");

function draw() {
  const focused = document.activeElement?.closest?.("[data-key]")?.dataset.key;
  radio.innerHTML = box(0, 0, 800, 168, PANEL) + box(0, 368, 800, 112, PANEL) + box(16, 126, 768, 1, "#2f363d")
    + meters() + filter() + gains() + frame(546, 5, 44, 30, 2, GREEN) + word("RX", 568, 20, 20, { color: GREEN, anchor: "middle" })
    + `<g id="clock">${word(clock(), 598, 20, 40, { font: "Bold" })}</g>` + word("\ue010", 770, 20, 28, { color: GREY, anchor: "middle" })
    + functions() + frequency() + (state.strip ? strip() : choices() + macros());
  if (focused) (radio.querySelector(`[data-key="${focused}"]`) ?? radio.querySelector(`[data-key="${state.strip ? "close" : opener}"]`))?.focus();
}

function tuneBy(hertz) {
  state.a = Math.min(LIMITS[1], Math.max(LIMITS[0], state.a + hertz));
  draw();
}

/** An open row of keys takes the place of the key that opened it */
let opener = "BAND";
function openStrip(name) {
  opener = name;
  state.strip = name;
}

function choose(i) {
  if (state.strip === "MODE") state.mode = MODES[i];
  else {
    state.a = BANDS[i][3];
    state.b = state.a + 7300;
  }
  state.strip = null;
}

const next = (value, list) => (value + 1) % list.length;
const press = {
  MODE: () => openStrip("MODE"),
  BAND: () => openStrip("BAND"),
  close: () => { state.strip = null; },
  "strip data": () => { state.data = !state.data; },
  AGC: () => { state.agc = next(state.agc, AGC); },
  ANT: () => { state.antenna = next(state.antenna, ANTENNAS); },
  DATA: () => { state.data = !state.data; },
  SPLIT: () => { state.split = !state.split; if (state.split) state.b = state.a + 7300; },
  RIT: () => { state.rit = !state.rit; },
  XIT: () => { state.xit = !state.xit; },
};

function pressKey(name) {
  if (name === "frequency") return;
  if (name.startsWith("choose ")) choose(Number(name.slice(7)));
  else if (press[name]) press[name]();
  else if (!state.on.delete(name)) state.on.add(name);
  markScene(-1);
  draw();
}

radio.onclick = ({ target }) => {
  if (target.dataset.step) return tuneBy(Number(target.dataset.step));
  const pressed = target.closest("[data-key]");
  if (pressed) pressKey(pressed.dataset.key);
};
radio.onkeydown = (event) => {
  const name = event.target.closest("[data-key]")?.dataset.key;
  const steps = { ArrowUp: 10, ArrowDown: -10, PageUp: 1000, PageDown: -1000 };
  if (name === "frequency" && steps[event.key]) tuneBy(steps[event.key]);
  else if (name && (event.key === "Enter" || event.key === " ")) pressKey(name);
  else return;
  event.preventDefault();
};

const markScene = choice(element("scenes"), Object.keys(SCENES), (i) => showScene(Object.values(SCENES)[i]));
showScene(SCENES["Receive"]);
let tuning = 0;
toggle(element("tune"), (on) => {
  clearInterval(tuning);
  if (on) tuning = setInterval(() => tuneBy(10), 40);
});
toggle(element("pixels"), (on) => radio.classList.toggle("pixels", on));
setInterval(() => { radio.querySelector("#clock text").textContent = clock(); }, 1000);
