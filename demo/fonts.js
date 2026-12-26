// The fonts of the page, from the finished files
const DATA = JSON.parse(document.getElementById("data").textContent);
const CUTS = DATA.cuts;  // name, file, use, base64, glyphs: [advance, outline] by character

const element = (id) => document.getElementById(id);
const bytes = (base64) => Uint8Array.from(atob(base64), (c) => c.charCodeAt(0));

for (const cut of CUTS) {
  const face = new FontFace(cut.name, bytes(cut.base64), { weight: "100 900" });
  document.fonts.add(await face.load());
}

/** A row of buttons of which one is on */
function choice(parent, names, pick, chosen = 0) {
  const buttons = names.map((name, i) => {
    const button = document.createElement("button");
    button.textContent = name;
    button.onclick = () => { show(i); pick(i); };
    return button;
  });
  const show = (i) => buttons.forEach((b, j) => b.setAttribute("aria-pressed", i === j));
  parent.append(...buttons);
  show(chosen);
  return show;
}

/** A button that is on or off */
function toggle(button, change) {
  button.onclick = () => {
    const on = button.getAttribute("aria-pressed") !== "true";
    button.setAttribute("aria-pressed", on);
    change(on);
  };
}
