// The picture of the screen: drawing, the ways to look at it, and choosing a text in it
const MM_PER_INCH = 25.4, SCREEN_INCHES = 5, CARD_WIDTH = 85.6;  // A bank card, to measure the monitor
const TINTS = { "Vernier": "#ffc04d", "Vernier Text": "#5fc4ff", "Vernier Wide": "#ff86cd", "Vernier Keys": "#8be28b" };
const VIEWS = [["fit", "Fit"], ["pixels", "1 : 1"], ["real", "Real size"], ["zoom", "Enlarged"]];
const view = { screen: Object.keys(DATA.screens)[0], display: "800x480", kind: "fit", zoom: 3, pxPerMm: 96 / MM_PER_INCH, role: null, text: 0, tinted: false, holding: false, compare: "" };

const SVG = "http://www.w3.org/2000/svg";
function svg(name, attributes, text = "") {
  const node = document.createElementNS(SVG, name);
  for (const [key, value] of Object.entries(attributes)) node.setAttribute(key, value);
  node.textContent = text;
  return node;
}

/** Draws a whole screen at its own resolution */
async function drawScreen(canvas, placed, { screen, display, tinted }) {
  const { width, height } = DISPLAYS[display], picture = await pictureOf(screen, display);
  if (canvas.width !== width || canvas.height !== height) Object.assign(canvas, { width, height });
  const pen = canvas.getContext("2d", { willReadFrequently: true });  // The processor smooths edges evenly
  pen.drawImage(picture, 0, 0);
  if (tinted) {
    pen.fillStyle = "#000000b0";
    pen.fillRect(0, 0, width, height);
  }
  for (const text of placed) drawText(pen, text, display, tinted ? TINTS[text.look.cut] : undefined);
}

/** How wide the picture is on the page, in CSS pixels */
function shownWidth(room) {
  const { width, height } = DISPLAYS[view.display];
  if (view.kind === "pixels") return width / devicePixelRatio;
  if (view.kind === "zoom") return width * view.zoom / devicePixelRatio;
  if (view.kind === "real") return SCREEN_INCHES * MM_PER_INCH * width / Math.hypot(width, height) * view.pxPerMm;
  const tallest = innerWidth > 1000 ? Math.max(320, innerHeight - 190) : Infinity;  // The buttons above it stay in view
  return Math.min(room, tallest * width / height);
}

/** The text at a point of the picture, or the nearest one that a finger may have meant */
function textAt(placed, x, y, reach) {
  let best = -1, distance = reach;
  placed.forEach(({ ink }, i) => {
    const away = Math.hypot(Math.max(ink[0] - x, 0, x - ink[2]), Math.max(ink[1] - y, 0, y - ink[3]));
    if (away < distance) [best, distance] = [i, away];
  });
  return best;
}

/** Outlines around the chosen kind of text, and a sign at every text that does not fit */
function drawOverlay(layer, placed, wrong) {
  const { width, height } = DISPLAYS[view.display], unit = width / layer.clientWidth || 1;  // One CSS pixel
  layer.setAttribute("viewBox", `0 0 ${width} ${height}`);
  const outline = ({ ink }, room, attributes) => svg("rect", { x: ink[0] - room, y: ink[1] - room, width: ink[2] - ink[0] + 2 * room, height: ink[3] - ink[1] + 2 * room, fill: "none", ...attributes });
  const marks = [];
  placed.forEach((text, i) => {
    if (text.item.role !== view.role) return;
    marks.push(outline(text, 3 * unit, { stroke: "#000", "stroke-width": 4 * unit }), outline(text, 3 * unit, { stroke: "#7cc0ff", "stroke-width": (i === view.text ? 2.5 : 1.5) * unit }));
  });
  for (const { text, pixels } of wrong) {
    const label = `+${pixels} px`, w = (label.length * 7.4 + 10) * unit, h = 18 * unit;
    const x = Math.max(0, Math.min(text.ink[2] - w / 2, width - w)), above = text.ink[1] - h - 2 * unit, y = above > 0 ? above : Math.min(text.ink[3] + 2 * unit, height - h);
    marks.push(outline(text, unit, { stroke: "#ff5a4a", "stroke-width": 2 * unit, "stroke-dasharray": `${5 * unit} ${3 * unit}` }),
      svg("rect", { x, y, width: w, height: h, rx: 3 * unit, fill: "#d92c1c" }),
      svg("text", { x: x + w / 2, y: y + 13.5 * unit, "text-anchor": "middle", "font-size": 13 * unit, "font-family": "system-ui", "font-weight": 600, fill: "#fff" }, label));
  }
  layer.replaceChildren(...marks);
}
