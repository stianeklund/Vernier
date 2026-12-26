// Named versions, copy and paste, and the list of all kinds of text
function say(message) {
  element("message").textContent = message;
}

function showVersions() {
  const entry = (name, changes, remove) => {
    const row = document.createElement("li"), show = button(name, () => { setChanges(changes); update(); }, { "aria-pressed": sameChanges(changes, design.changes) });
    row.append(show);
    if (remove) row.append(button("×", remove, { "aria-label": `Delete ${name}`, class: "remove" }));
    return row;
  };
  element("versions").replaceChildren(entry("Defaults", {}), ...design.versions.map((version) => entry(version.name, version.changes, () => {
    design.versions = design.versions.filter((v) => v !== version);
    if (view.compare === `v:${version.name}`) view.compare = "";
    say(`${version.name} is deleted.`);
    update();
  })));
  const names = [["", "nothing"], ["defaults", "the defaults"], ...design.versions.map(({ name }) => [`v:${name}`, name])];
  element("compare").replaceChildren(...names.map(([value, name]) => new Option(name, value)));
  element("compare").value = view.compare;
}
element("compare").onchange = () => { view.compare = element("compare").value; update(); };

element("save").onsubmit = (event) => {
  event.preventDefault();
  let number = 1;
  while (design.versions.some(({ name }) => name === `Version ${number}`)) number++;
  const name = element("version-name").value.trim() || `Version ${number}`, old = design.versions.find((v) => v.name === name);
  if (old) old.changes = design.changes;
  else if (design.versions.length < MOST_VERSIONS) design.versions.push({ name, changes: design.changes });
  else return say(`There is room for ${MOST_VERSIONS} versions. Delete one first.`);
  element("version-name").value = "";
  say(`${name} is ${old ? "saved again" : "saved"}.`);
  update();
};

const box = element("paste-box");
function openBox(title, text) {
  element("paste-title").textContent = title;
  element("paste-error").textContent = "";
  element("paste-text").value = text;
  element("paste-use").hidden = text !== "";
  box.showModal();
  if (text) element("paste-text").select();
}
element("copy").onclick = async () => {
  const text = changesAsText(design.changes);
  try {
    await navigator.clipboard.writeText(text);
    say("Your changes are copied. Paste them anywhere.");
  } catch {
    openBox("Copy this text", text);  // The browser doesn't let the page copy by itself
  }
};
element("paste").onclick = () => openBox("Paste changes", "");
element("paste-close").onclick = () => box.close();
element("paste-use").onclick = () => {
  const changes = changesFromText(element("paste-text").value);
  if (!changes) {
    element("paste-error").textContent = "This text has no changes in it. Paste all of the text from “Copy my changes”, with its last line.";
    return;
  }
  box.close();
  setChanges(changes);
  const count = Object.keys(changes).length;
  say(`The changes are here: ${count} ${count === 1 ? "kind" : "kinds"} of text. Undo takes them away again.`);
  update();
};

// The list of all kinds of text
const listRows = new Map();
for (const { title, roles } of GROUPS) {
  const section = document.createElement("div"), heading = document.createElement("h4");
  heading.textContent = title;
  section.append(heading);
  for (const { id, name } of roles) {
    const row = button("", () => { selectRole(id); showChosen(); element("tool").scrollIntoView({ block: "start" }); }), label = document.createElement("span"), look = document.createElement("small");
    label.textContent = name;
    row.append(label, look);
    listRows.set(id, { row, label, look });
    section.append(row);
  }
  element("list").append(section);
}

function showList() {
  const here = new Set(placed.map(({ item }) => item.role));
  for (const [id, { row, label, look }] of listRows) {
    const role = ROLES.get(id), cutName = design.changes[id]?.cut ?? role.cut;
    label.style.fontFamily = `"${cutName}"`;
    look.textContent = `${cutName} ${hasOwnSizes(role) ? `${inPixels(sizeNow(role, view.display), view.display)} px` : round(sizeNow(role, view.display))}${design.changes[id] ? ", changed" : ""}`;
    row.setAttribute("aria-pressed", id === view.role);
    row.classList.toggle("elsewhere", !here.has(id));
    row.classList.toggle("changed", id in design.changes);
  }
}

// Start where the last visit ended
const kept = storage.read().view ?? {};
if (DATA.screens[kept.screen]) view.screen = kept.screen;
if (DISPLAYS[kept.display]) view.display = kept.display;
if (VIEWS.some(([kind]) => kind === kept.kind)) view.kind = kept.kind;
if (ZOOMS.includes(kept.zoom)) view.zoom = kept.zoom;
if (kept.pxPerMm > 1 && kept.pxPerMm < 20) view.pxPerMm = kept.pxPerMm;
view.role = ROLES.has(kept.role) ? kept.role : "function-words";
update();
