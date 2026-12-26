// The buttons around the picture, and the one function that shows the whole state again after a change
const canvas = element("radio"), overlay = element("overlay"), stage = element("stage");
const MOST_MISFITS = 12;
let placed = [], drawing = 0, everywhere = 0;

const changesShown = () => view.holding ? {} : design.changes;
const compared = () => view.compare === "defaults" ? {} : design.versions.find((v) => `v:${v.name}` === view.compare)?.changes;

function update() {
  placed = layOut(view.screen, view.display, changesShown());
  if (!placed[view.text] || placed[view.text].item.role !== view.role) view.text = placed.findIndex((text) => text.item.role === view.role);
  if (view.text < 0) Object.assign(view, { text: 0, role: placed[0].item.role });
  showButtons();
  showPictures();
  showPanel(placed);
  showVersions();
  showList();
  storage.works = storage.write({ view: { screen: view.screen, display: view.display, kind: view.kind, zoom: view.zoom, pxPerMm: view.pxPerMm, role: view.role } });
  element("no-storage").hidden = storage.works;
}

function showPictures() {
  const other = compared(), room = element("pictures").clientWidth - 2, twoBeside = other && room > 1150;
  const width = shownWidth(twoBeside && view.kind === "fit" ? (room - 18) / 2 : room), wrong = misfits(placed, view.screen, view.display);
  const { width: across, height } = DISPLAYS[view.display];
  for (const id of ["stage", "other-stage"]) Object.assign(element(id).style, { width: `${width}px`, aspectRatio: `${across} / ${height}` });
  for (const node of document.querySelectorAll(".view")) node.classList.toggle("zoomed", view.kind === "zoom");
  element("other").hidden = !other;
  const mine = ++drawing, still = () => mine === drawing, now = { ...view };
  pictureOf(now.screen, now.display).then(() => {
    if (!still()) return;
    drawScreen(canvas, placed, now);
    drawOverlay(overlay, placed, wrong);
    if (other) drawScreen(element("other-radio"), layOut(now.screen, now.display, other), now);
  });
  const percent = Math.round(width * devicePixelRatio / across * 100);
  element("picture-note").textContent = view.holding ? "These are the defaults. Let go to see your changes." : `${across} × ${height} pixels, shown at ${percent} %.`;
  element("this-title").hidden = !other;
  element("other-title").textContent = view.compare === "defaults" ? "Defaults" : view.compare.slice(2);
  element("real-size").hidden = view.kind !== "real";
  element("zooms").hidden = view.kind !== "zoom";
  element("card").style.width = `${CARD_WIDTH * view.pxPerMm}px`;
  showMisfits(wrong);
  showLegend();
}

function showLegend() {
  element("legend").hidden = !view.tinted;
  element("legend").replaceChildren(...CUTS.map(({ name }) => {
    const entry = document.createElement("span"), count = placed.filter((text) => text.look.cut === name).length;
    entry.textContent = `${name}: ${count} ${count === 1 ? "text" : "texts"}`;
    entry.style.cssText = `font-family: "${name}"; color: ${TINTS[name]}`;
    return entry;
  }));
}

/** What does not fit: on this screen at once, on the others a moment later */
function showMisfits(wrong) {
  const go = (screen, misfit) => { view.screen = screen; selectRole(misfit.text.item.role, layOut(screen, view.display, design.changes).findIndex((t) => t.item === misfit.text.item)); showChosen(); };
  const entries = (list) => list.map((misfit) => button(misfitWords(misfit), () => go(misfit.screen ?? view.screen, misfit)));
  element("misfits-here").replaceChildren(...entries(wrong));
  element("misfits-title").textContent = wrong.length ? `${wrong.length} ${wrong.length === 1 ? "text does" : "texts do"} not fit on this screen` : "Every text on this screen fits its place";
  element("misfits").classList.toggle("wrong", wrong.length > 0);
  clearTimeout(everywhere);
  everywhere = setTimeout(() => {
    const elsewhere = misfitsEverywhere(view.display, design.changes).filter(({ screens }) => !screens.has(view.screen)), more = elsewhere.length - MOST_MISFITS;
    element("misfits-elsewhere").hidden = !elsewhere.length;
    element("misfits-screens").replaceChildren(...elsewhere.slice(0, MOST_MISFITS).map((misfit) => {
      const node = button(misfitWords(misfit), () => go(misfit.screen, misfit)), where = document.createElement("small");
      where.textContent = screenNames.get(misfit.screen) + (misfit.screens.size > 1 ? ` and ${misfit.screens.size - 1} more` : "");
      node.append(where);
      return node;
    }), more > 0 ? `and ${more} more ${more === 1 ? "text" : "texts"}` : "");
  }, 120);
}

// Which screen, which display, how large
for (const [title, screens] of DATA.roles.screens) {
  const group = document.createElement("optgroup");
  group.label = title;
  group.append(...screens.map(([screen, name]) => new Option(name, screen)));
  element("screens").append(group);
}
element("screens").onchange = () => { view.screen = element("screens").value; update(); };
function moveScreen(by) {
  const names = [...screenNames.keys()];
  view.screen = names[(names.indexOf(view.screen) + by + names.length) % names.length];
  update();
}
element("screen-before").onclick = () => moveScreen(-1);
element("screen-after").onclick = () => moveScreen(1);
/** In the enlarged picture: moves to the chosen text */
function showChosen() {
  const frame = stage.parentElement, { ink } = placed[view.text], unit = stage.clientWidth / DISPLAYS[view.display].width;
  if (view.kind !== "zoom") return;
  frame.scrollTo((ink[0] + ink[2]) / 2 * unit - frame.clientWidth / 2, (ink[1] + ink[3]) / 2 * unit - frame.clientHeight / 2);
}
const markDisplay = choice(element("displays"), Object.values(DISPLAYS).map(({ width, height }) => `${width} × ${height}`), (i) => { view.display = Object.keys(DISPLAYS)[i]; update(); });
const markView = choice(element("views"), VIEWS.map(([, name]) => name), (i) => { view.kind = VIEWS[i][0]; update(); showChosen(); });
const ZOOMS = [2, 3, 4, 6];
const markZoom = choice(element("zooms"), ZOOMS.map((zoom) => `${zoom} ×`), (i) => { view.zoom = ZOOMS[i]; update(); showChosen(); });
element("card-size").oninput = () => { view.pxPerMm = element("card-size").value / CARD_WIDTH; update(); };
toggle(element("tint"), (on) => { view.tinted = on; update(); });

function showButtons() {
  element("screens").value = view.screen;
  markDisplay(Object.keys(DISPLAYS).indexOf(view.display));
  markView(VIEWS.findIndex(([kind]) => kind === view.kind));
  markZoom(ZOOMS.indexOf(view.zoom));
  element("card-size").value = CARD_WIDTH * view.pxPerMm;
  element("undo").disabled = !design.past.length;
  element("redo").disabled = !design.future.length;
  const count = Object.keys(design.changes).length;
  for (const id of ["reset", "copy", "hold"]) element(id).disabled = !count && !view.holding;
  element("change-count").textContent = count ? `${count} ${count === 1 ? "kind of text" : "kinds of text"} changed` : "Nothing changed yet";
}

// Undo, defaults, and changes to everything
element("undo").onclick = () => { undo(); update(); };
element("redo").onclick = () => { redo(); update(); };
element("reset").onclick = () => { setChanges({}); update(); };
const hold = (on) => { if (view.holding !== on) { view.holding = on; update(); } };
const holdButton = element("hold");
holdButton.onpointerdown = (event) => { holdButton.setPointerCapture(event.pointerId); hold(true); };
holdButton.onpointerup = holdButton.onpointercancel = holdButton.onblur = () => hold(false);
holdButton.oncontextmenu = (event) => event.preventDefault();
holdButton.onkeydown = (event) => { if (event.key === " " || event.key === "Enter") { event.preventDefault(); hold(true); } };
holdButton.onkeyup = () => hold(false);
for (const { name } of CUTS) element("all-cuts").append(new Option(name, name));
element("all-cuts").onchange = () => { setChanges(withCutEverywhere(design.changes, element("all-cuts").value || undefined)); element("all-cuts").selectedIndex = 0; update(); };
element("all-smaller").onclick = () => { setChanges(withSizesMoved(design.changes, -1)); update(); };
element("all-larger").onclick = () => { setChanges(withSizesMoved(design.changes, 1)); update(); };

// Choosing a text in the picture
const pointOf = (event) => {
  const box = canvas.getBoundingClientRect(), unit = DISPLAYS[view.display].width / box.width;
  return [(event.clientX - box.left) * unit, (event.clientY - box.top) * unit, (event.pointerType === "touch" ? 22 : 9) * unit];
};
stage.onclick = (event) => {
  const i = textAt(placed, ...pointOf(event));
  if (i >= 0) selectRole(placed[i].item.role, i);
};
stage.onpointermove = (event) => {
  const text = event.pointerType === "mouse" ? placed[textAt(placed, ...pointOf(event))] : undefined;
  stage.style.cursor = text ? "pointer" : "default";
  stage.title = text ? `${ROLES.get(text.item.role).name}: ${text.look.cut} ${sizeWords(ROLES.get(text.item.role), text.look.size, view.display)}` : "";
};
stage.onkeydown = (event) => {
  const by = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[event.key];
  if (by) {
    const order = placed.map((_, i) => i).sort((a, b) => Math.round((placed[a].item.y - placed[b].item.y) / 12) || placed[a].ink[0] - placed[b].ink[0]);
    const next = order[(order.indexOf(view.text) + by + order.length) % order.length];
    selectRole(placed[next].item.role, next);
    showChosen();
  } else if (event.key === "+" || event.key === "-") element(event.key === "+" ? "role-size-more" : "role-size-less").click();
  else return;
  event.preventDefault();
};
document.addEventListener("keydown", (event) => {
  if (!(event.ctrlKey || event.metaKey) || event.target.matches("textarea, input[type=text]")) return;
  const key = event.key.toLowerCase(), action = key === "y" || (key === "z" && event.shiftKey) ? redo : key === "z" ? undo : null;
  if (!action) return;
  event.preventDefault();
  action();
  update();
});
new ResizeObserver(() => showPictures()).observe(element("pictures"));
