// Which texts no longer fit their place, and by how many pixels

/** How far a text goes past each limit. Room is measured in the picture of the firmware */
function overflows(text, all, display) {
  const { width, height, scale } = DISPLAYS[display], { item, ink, left, right } = text, role = ROLES.get(item.role);
  const margin = (role.margin ?? 0) * scale, [x0, y0, x1, y1] = item.room, found = [];
  const place = `its ${role.place ?? "place"}`;
  const add = (over, what) => { if (over > 0.05) found.push({ over, what }); };
  if (item.widest) add(right - left - item.widest * scale, place);
  // The firmware counts the whole width of the letters where it takes a smaller size by itself
  const [start, end] = role.margin ? [left, right] : [ink[0], ink[2]];
  const before = item.align === "left" ? 0 : Math.max(0, x0 + margin - start);  // Otherwise the left side is where it was
  const sides = before + Math.max(0, end - (x1 - margin));
  add(sides, place);
  add(Math.max(0, y0 - ink[1]) + Math.max(0, ink[3] - y1), `the height of ${place}`);
  add(Math.max(0, -ink[0]) + Math.max(0, ink[2] - width) + Math.max(0, -ink[1]) + Math.max(0, ink[3] - height), "the edge of the screen");
  for (const other of all) {
    if (other === text || (other.changed && (!text.changed || all.indexOf(other) < all.indexOf(text)))) continue;  // Said once, by a changed text
    const across = Math.min(ink[2], other.ink[2]) - Math.max(ink[0], other.ink[0]) + scale;
    const down = Math.min(ink[3], other.ink[3]) - Math.max(ink[1], other.ink[1]);
    if (across > 0 && down > 0) add(Math.min(across, down), `“${other.item.text}”`);
  }
  return found;
}

const firstOverflows = new Map();  // Of the defaults, which are never marked

/** The worst overflow of every text that is worse than with the defaults */
function misfits(placed, screen, display) {
  const key = `${screen} ${display}`;
  if (!firstOverflows.has(key)) {
    const normal = layOut(screen, display, {});
    firstOverflows.set(key, normal.map((text) => new Map(overflows(text, normal, display).map(({ over, what }) => [what, over]))));
  }
  const before = firstOverflows.get(key);
  return placed.flatMap((text, i) => {
    const worse = overflows(text, placed, display).map(({ over, what }) => ({ over: over - (before[i].get(what) ?? 0), what })).filter(({ over }) => over > 0.05);
    if (!worse.length) return [];
    const worst = worse.reduce((a, b) => b.over > a.over ? b : a);
    return [{ text, pixels: Math.ceil(worst.over - 0.05), what: worst.what }];
  });
}

const misfitWords = ({ text, pixels, what }) => `“${text.item.text}” goes ${pixels} px past ${what}`;

/** Every text that does not fit on some screen, once, with the screen where it is worst. The worst text is first */
function misfitsEverywhere(display, changes) {
  const roles = new Set(Object.keys(changes)), found = new Map();
  for (const screen of Object.keys(DATA.screens)) {
    if (!DATA.screens[screen][display].some((item) => roles.has(item.role))) continue;
    for (const misfit of misfits(layOut(screen, display, changes), screen, display)) {
      const key = `${misfit.text.item.role} ${misfit.text.item.text}`, known = found.get(key);
      if (!known) found.set(key, { ...misfit, screen, screens: new Set([screen]) });
      else {
        known.screens.add(screen);
        if (misfit.pixels > known.pixels) Object.assign(known, misfit, { screen });
      }
    }
  }
  return [...found.values()].sort((a, b) => b.pixels - a.pixels);
}
