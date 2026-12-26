// Your own text, in all cuts
const EXAMPLES = [
  ["Frequency", "14.205.040", 110],
  ["Labels", "NOTCH  SPLIT  Main screen  CAT & transverter", 34],
  ["Keys", "160  80  40  20  USB  CW-R  FSK", 48],
  ["Small text", "Wake on transmit, brightness 80%, SWR 1.5, Blåbærøya loop", 18],
  ["Look-alikes", "Il1  O0Q  5S  8B  2Z  69", 72],
  ["Accents", "Ærø Åre Málaga Zürich Besançon Žižkov", 60],
];

const sample = element("sample"), size = element("size");
const lines = CUTS.map((cut) => {
  const line = document.createElement("div"), title = document.createElement("h3"), use = document.createElement("span"), text = document.createElement("p");
  line.className = "line";
  title.textContent = cut.name;
  use.textContent = cut.use;
  title.append(use);
  text.style.fontFamily = `"${cut.name}"`;
  line.append(title, text);
  element("lines").append(line);
  return text;
});

function showSample() {
  element("size-value").textContent = `${size.value} px`;
  for (const line of lines) {
    line.textContent = sample.value;
    line.style.fontSize = `${size.value}px`;
  }
}

function useExample(i) {
  const [, text, pixels] = EXAMPLES[i];
  sample.value = text;
  size.value = Math.min(pixels, innerWidth / 6);  // A frequency stays on one line on a phone
  showSample();
}

const markExample = choice(element("examples"), EXAMPLES.map(([name]) => name), useExample);
sample.oninput = () => { markExample(-1); showSample(); };
size.oninput = showSample;
useExample(0);
