// The panel beside the picture: everything about one kind of text
const COLORS = DATA.roles.colors;
const PIXEL_ROLES = { "main-digits": [60, 160], "second-digits": [36, 100] };  // Sliders at 800x480, in pixels
const screenNames = new Map(DATA.roles.screens.flatMap(([, screens]) => screens));

/** The size as the slider shows it. The frequency is counted in pixels of the display, all other texts in units of the firmware */
function sizeRange(role, display) {
  const { scale } = DISPLAYS[display];
  if (!hasOwnSizes(role)) return { low: 10, high: 60, toSlider: (size) => size, fromSlider: (value) => value };
  const [low, high] = PIXEL_ROLES[role.id].map((pixels) => Math.round(pixels * role.size[display] * scale / role.size["800x480"]));
  return { low, high, toSlider: (size) => Math.round(size * scale), fromSlider: (value) => value / scale };
}

const sizeChange = (role, display, size) => hasOwnSizes(role) ? { sizes: { ...design.changes[role.id]?.sizes, [display]: size } } : { size };
const sizeNow = (role, display) => (hasOwnSizes(role) ? design.changes[role.id]?.sizes?.[display] : design.changes[role.id]?.size) ?? defaultSize(role, display);

/** Whether the firmware already has the letters of this cut in this size */
function firmwareHas(role, cutName, size, display) {
  if (hasOwnSizes(role)) return cutName === role.cut && Object.keys(PIXEL_ROLES).some((id) => inPixels(ROLES.get(id).size[display], display) === inPixels(size, display));
  return DATA.roles.files[cutName].includes(size) && !(size === 40 && cutName === "Vernier" && role.id !== "clock");  // Those have only digits
}

function button(text, press, attributes = {}) {
  const node = document.createElement("button");
  node.textContent = text;
  node.onclick = press;
  for (const [key, value] of Object.entries(attributes)) node.setAttribute(key, value);
  return node;
}

/** A slider with minus and plus. All its moves until it is let go are one step for undo */
function slider(id, { step, change }) {
  const input = element(id), move = (value, moving) => { change(Math.min(+input.max, Math.max(+input.min, value)), moving); update(); };
  input.step = step;
  input.oninput = () => move(+input.value, id);
  input.onchange = () => { design.moving = null; };
  element(`${id}-less`).onclick = () => move(+input.value - step, null);
  element(`${id}-more`).onclick = () => move(+input.value + step, null);
}

const chosenRole = () => ROLES.get(view.role);
slider("role-size", { step: 1, change: (value, moving) => changeRole(view.role, sizeChange(chosenRole(), view.display, sizeRange(chosenRole(), view.display).fromSlider(value)), moving) });
slider("role-spacing", { step: 0.25, change: (spacing, moving) => changeRole(view.role, { spacing }, moving) });
slider("role-thickness", { step: 2, change: (thickness, moving) => changeRole(view.role, { thickness }, moving) });

const roleCuts = CUTS.map(({ name }) => {
  const node = button(name, () => { changeRole(view.role, { cut: name }); update(); });
  node.style.fontFamily = `"${name}"`;
  element("role-cuts").append(node);
  return node;
});
const roleSizes = DATA.roles.sizes.map((size) => {
  const node = button(size, () => { changeRole(view.role, { size }); update(); });
  element("role-sizes").append(node);
  return node;
});
const roleColors = [["As now", undefined], ...COLORS].map(([name, color]) => {
  const node = button(color ? "" : name, () => { changeRole(view.role, { color }); update(); }, { title: name, "aria-label": name });
  if (color) node.style.setProperty("--color", color);
  element("role-colors").append(node);
  return node;
});
element("role-reset").onclick = () => { setChanges({ ...design.changes, [view.role]: {} }); update(); };

for (const { title, roles } of GROUPS) {
  const group = document.createElement("optgroup");
  group.label = title;
  group.append(...roles.map((role) => new Option(role.name, role.id)));
  element("role").append(group);
}
element("role").onchange = () => { selectRole(element("role").value); showChosen(); };

const screensWith = (role) => Object.keys(DATA.screens).filter((screen) => DATA.screens[screen][view.display].some((item) => item.role === role));

/** Selects a kind of text. If this screen has none, goes to the first screen that has it */
function selectRole(id, text = -1) {
  view.role = id;
  if (!screensWith(id).includes(view.screen)) view.screen = screensWith(id)[0];
  view.text = text >= 0 ? text : DATA.screens[view.screen][view.display].findIndex((item) => item.role === id);
  update();
}

const sizeWords = (role, size, display) => hasOwnSizes(role) ? `${inPixels(size, display)} px` : `${round(size)}${DISPLAYS[display].scale === 1 ? "" : ` (${inPixels(size, display)} px on this display)`}`;

function showPanel(placed) {
  const role = chosenRole(), change = design.changes[role.id] ?? {}, { display } = view, normal = defaultSize(role, display);
  const cutName = change.cut ?? role.cut, size = sizeNow(role, display), range = sizeRange(role, display), here = placed.filter((text) => text.item.role === role.id);
  element("role").value = role.id;
  element("role-about").textContent = role.about ?? [...new Set(here.map((text) => text.item.text))].slice(0, 5).join(", ");
  roleCuts.forEach((node, i) => node.setAttribute("aria-pressed", CUTS[i].name === cutName));
  Object.assign(element("role-size"), { min: range.low, max: range.high });
  element("role-size").value = range.toSlider(size);
  element("role-size-value").textContent = sizeWords(role, size, display);
  element("role-sizes").hidden = hasOwnSizes(role);
  roleSizes.forEach((node, i) => {
    const known = firmwareHas(role, cutName, DATA.roles.sizes[i], display);
    node.setAttribute("aria-pressed", DATA.roles.sizes[i] === size);
    node.classList.toggle("missing", !known);
    node.title = known ? "" : "The firmware has no font file for this cut and size";
  });
  element("role-file").textContent = firmwareHas(role, cutName, size, display) ? "The firmware has this cut in this size." : "The firmware needs a new font file for this cut and size.";
  element("role-spacing").value = change.spacing ?? 0;
  element("role-spacing-value").textContent = `${signed(change.spacing ?? 0)} px`;
  element("role-thickness").value = change.thickness ?? 0;
  element("role-thickness-value").textContent = `${signed(change.thickness ?? 0)} %`;
  roleColors.forEach((node, i) => node.setAttribute("aria-pressed", i ? COLORS[i - 1][1] === change.color : !change.color));
  element("role-default").textContent = `Default: ${role.cut}, ${sizeWords(role, normal, display)}.`;
  const text = placed[view.text], own = text?.item.role === role.id && !change.cut && !change.size && (text.item.cut || text.item.size);
  element("role-fallback").hidden = !own;
  if (own) element("role-fallback").textContent = `“${text.item.text}” is ${text.look.cut} ${text.look.size} now. The firmware takes that by itself, because this text is too long for the default.`;
  element("role-reset").disabled = !design.changes[role.id];
  const others = screensWith(role.id).filter((screen) => screen !== view.screen);
  element("role-screens-title").textContent = others.length ? `Also on ${others.length} other ${others.length === 1 ? "screen" : "screens"}` : "On no other screen here";
  element("role-screens").replaceChildren(...others.map((screen) => button(screenNames.get(screen), () => { view.screen = screen; selectRole(role.id); })));
}
