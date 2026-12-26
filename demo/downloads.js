// The files, as they are in this page
const files = [...CUTS.map((c) => [c.file, c.use, bytes(c.base64), "font/otf"]), ...DATA.texts.map(([name, use, text]) => [name, use, text, "text/plain"])];
for (const [name, use, content, type] of files) {
  const row = document.createElement("li"), button = document.createElement("button"), text = document.createElement("span");
  button.textContent = name;
  text.textContent = use;
  button.onclick = () => {
    const link = document.createElement("a");
    link.href = URL.createObjectURL(new Blob([content], { type }));
    link.download = name;
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 10000);
  };
  row.append(button, text);
  element("files").append(row);
}
