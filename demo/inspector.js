// All characters, with the outline and the numbers of the chosen one
let cut = CUTS[0], character = "å", withPoints = false;
const cells = new Map();

for (const [title, characters] of DATA.groups) {
  const heading = document.createElement("h3"), row = document.createElement("div");
  heading.textContent = title;
  row.className = "cells";
  for (const c of characters) {
    const cell = document.createElement("button");
    cell.textContent = c;
    cell.title = DATA.names[c];
    cell.setAttribute("aria-label", DATA.names[c]);
    cell.onclick = () => { character = c; showGlyph(); };
    cells.set(c, cell);
    row.append(cell);
  }
  element("grid").append(heading, row);
}

/** Corners and curve ends as squares, handles as rings */
function pointMarks(outline) {
  let marks = "", last = [0, 0];
  for (const [, command, numbers] of outline.matchAll(/([MLC])([^MLCZ]*)/g)) {
    const n = numbers.trim().split(" ").map(Number);
    const end = n.slice(-2);
    if (command === "C") {
      const [a, b, c, d] = n;
      marks += `<path d="M${last} L${a},${b} M${end} L${c},${d}" stroke="#6fb7ff" stroke-width="2"/>`;
      marks += [[a, b], [c, d]].map(([x, y]) => `<circle cx="${x}" cy="${y}" r="6" fill="#000" stroke="#6fb7ff" stroke-width="3"/>`).join("");
    }
    marks += `<rect x="${end[0] - 7}" y="${end[1] - 7}" width="14" height="14" fill="#efaa39"/>`;
    last = end;
  }
  return marks;
}

function showGlyph() {
  const [advance, outline] = cut.glyphs[character];
  const code = character.codePointAt(0).toString(16).toUpperCase().padStart(4, "0");
  const left = Math.min(-120, (advance - 1100) / 2), width = Math.max(1100, advance + 240);
  const level = (y, name) => `<path d="M${left} ${y}H${left + width}" stroke="#3a434c" stroke-width="3"/>`
    + `<text x="${left + 14}" y="${-y - 10}" transform="scale(1 -1)" font-size="34" font-family="system-ui" fill="#a3adb5">${name}</text>`;
  const side = (x) => `<path d="M${x} -270V990" stroke="#efaa39" stroke-width="3" stroke-dasharray="12 10"/>`;
  const view = element("glyph");
  view.setAttribute("viewBox", `${left} -1000 ${width} 1280`);
  view.setAttribute("aria-label", DATA.names[character]);
  view.innerHTML = `<g transform="scale(1 -1)">${level(0, "0")}${level(cut.xHeight, cut.xHeight)}${level(cut.capitals, cut.capitals)}${side(0)}${side(advance)}`
    + `<path d="${outline}" fill="${withPoints ? "#ffffff40" : "#fff"}" ${withPoints ? 'stroke="#fff" stroke-width="3"' : ""}/>${withPoints ? pointMarks(outline) : ""}</g>`;

  const facts = { Code: `U+${code}`, Width: `${advance} of 1000 units`, "At 24 px": `${(advance * 0.024).toFixed(1)} px wide`, Points: (outline.match(/[MLC]/g) ?? []).length };
  element("glyph-name").textContent = DATA.names[character];
  element("glyph-facts").replaceChildren(...Object.entries(facts).flatMap(([name, value]) => {
    const dt = document.createElement("dt"), dd = document.createElement("dd");
    dt.textContent = name;
    dd.textContent = value;
    return [dt, dd];
  }));
  cells.forEach((cell, c) => cell.setAttribute("aria-pressed", c === character));
}

function useCut(i) {
  cut = CUTS[i];
  element("grid").style.fontFamily = `"${cut.name}"`;
  showGlyph();
}

choice(element("cuts"), CUTS.map((c) => c.name), useCut);
toggle(element("points"), (on) => { withPoints = on; showGlyph(); });
element("add").onclick = () => { sample.value += character; markExample(-1); showSample(); element("text").scrollIntoView(); };
useCut(0);
