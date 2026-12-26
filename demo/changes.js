// The changes to the kinds of text: checking, undo, named versions, and the text to copy and paste
const STORAGE_KEY = "vernier-screen-design";
const LIMITS = { size: [8, 260], spacing: [-4, 12], thickness: [-50, 60] };  // Wider than the sliders, for pasted changes
const MOST_VERSIONS = 40;

const sameChanges = (a, b) => JSON.stringify(cleaned(a)) === JSON.stringify(cleaned(b));

/** Only what is known, possible, and not the same as the firmware has. Takes anything, also what somebody pasted */
function cleaned(raw) {
  const number = (value, [low, high]) => typeof value === "number" && value >= low && value <= high ? value : undefined, result = {};
  for (const [id, role] of ROLES) {
    const from = raw?.[id], own = {};
    if (typeof from !== "object" || !from) continue;
    if (CUT_BY_NAME.has(from.cut) && from.cut !== role.cut) own.cut = from.cut;
    if (hasOwnSizes(role)) {
      const sizes = Object.keys(DISPLAYS).map((d) => [d, number(from.sizes?.[d], LIMITS.size)]);
      const changed = sizes.filter(([d, size]) => size !== undefined && inPixels(size, d) !== inPixels(role.size[d], d));
      if (changed.length) own.sizes = Object.fromEntries(changed);
    } else if (number(from.size, LIMITS.size) !== undefined && from.size !== role.size) own.size = from.size;
    if (number(from.spacing, LIMITS.spacing)) own.spacing = from.spacing;
    if (number(from.thickness, LIMITS.thickness)) own.thickness = from.thickness;
    if (/^#[0-9a-f]{6}$/.test(from.color)) own.color = from.color;
    if (Object.keys(own).length) result[id] = own;
  }
  return result;
}

const design = { changes: {}, versions: [], past: [], future: [], moving: null };

/** One step for undo. All moves of one slider are one step, until it is let go */
function setChanges(changes, slider = null) {
  const next = cleaned(changes);
  if (slider === null || design.moving !== slider) {
    if (sameChanges(next, design.changes)) return;
    design.past.push(design.changes);
    design.future = [];
  }
  design.moving = slider;
  design.changes = next;
}

function changeRole(id, change, slider = null) {
  setChanges({ ...design.changes, [id]: { ...design.changes[id], ...change } }, slider);
}

function moveInHistory(from, to) {
  if (!from.length) return;
  to.push(design.changes);
  design.changes = from.pop();
  design.moving = null;
}
const undo = () => moveInHistory(design.past, design.future), redo = () => moveInHistory(design.future, design.past);

/** The cut or size of all kinds of text at once */
const withCutEverywhere = (changes, cut) => Object.fromEntries([...ROLES.keys()].map((id) => [id, { ...changes[id], cut }]));

function withSizesMoved(changes, direction) {
  const ladder = [10, 12, 14, ...DATA.roles.sizes, 36, 44, 48, 56].sort((a, b) => a - b);
  const moved = (size) => (direction > 0 ? ladder.find((s) => s > size) : ladder.findLast((s) => s < size)) ?? size;
  return Object.fromEntries([...ROLES].map(([id, role]) => {
    const change = changes[id] ?? {};
    if (!hasOwnSizes(role)) return [id, { ...change, size: moved(change.size ?? role.size) }];
    const larger = (d) => { const size = change.sizes?.[d] ?? role.size[d]; return size + direction * role.size[d] / 20; };
    return [id, { ...change, sizes: Object.fromEntries(Object.keys(DISPLAYS).map((d) => [d, larger(d)])) }];
  }));
}

const round = (value) => Math.round(value * 100) / 100, signed = (value) => `${value > 0 ? "+" : ""}${round(value)}`;

/** The changes in words, with the place in the firmware, and the same as JSON for "Paste changes" */
function changesAsText(changes) {
  const lines = Object.entries(changes).map(([id, change]) => {
    const role = ROLES.get(id), parts = [];
    if (change.cut) parts.push(`cut ${role.cut} → ${change.cut}`);
    if (change.size) parts.push(`size ${role.size} → ${round(change.size)}`);
    for (const [d, size] of Object.entries(change.sizes ?? {})) parts.push(`size on ${d} ${inPixels(role.size[d], d)} → ${inPixels(size, d)} px`);
    if (change.spacing) parts.push(`letter spacing 0 → ${signed(change.spacing)} px`);
    if (change.thickness) parts.push(`thickness 0 → ${signed(change.thickness)} % (needs a new cut of the font)`);
    if (change.color) parts.push(`colour → ${change.color}`);
    return `${role.name}: ${parts.join(", ")} [${role.in}]`;
  });
  return [`Changes to the texts on the display (${DATA.roles.firmware}, Vernier ${DATA.version})`, ...lines, "", JSON.stringify({ vernierChanges: 1, changes })].join("\n");
}

/** Finds the JSON in a pasted text, also with other words around it. Returns null if there is none */
function changesFromText(text) {
  const start = text.indexOf('{"vernierChanges"'), end = text.lastIndexOf("}");
  try {
    const { changes } = JSON.parse(text.slice(start, end + 1));
    return typeof changes === "object" && changes ? cleaned(changes) : null;
  } catch {
    return null;
  }
}

/** What the browser keeps between visits. Some browsers don't allow it for a local file */
const storage = {
  works: true,
  read() {
    try {
      const kept = JSON.parse(localStorage.getItem(STORAGE_KEY)) ?? {};
      const versions = Array.isArray(kept.versions) ? kept.versions : [];
      design.changes = cleaned(kept.changes);
      design.versions = versions.filter((v) => typeof v?.name === "string").slice(0, MOST_VERSIONS).map((v) => ({ name: v.name.slice(0, 40), changes: cleaned(v.changes) }));
      return kept;
    } catch {
      this.works = this.write({});
      return {};
    }
  },
  write(more) {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify({ changes: design.changes, versions: design.versions, ...more }));
      return true;
    } catch {
      return false;
    }
  },
};
