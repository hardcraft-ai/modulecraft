// ModuleCraft: copy buttons, the catalogue's search and filters, the prompt of the make page.
document.querySelectorAll(".kopioi").forEach((b) => {
  b.addEventListener("click", async () => {
    const t = b.parentElement.querySelector("code").innerText;
    try { await navigator.clipboard.writeText(t); b.textContent = "Copied"; }
    catch { b.textContent = "Select and copy"; }
    setTimeout(() => (b.textContent = "Copy"), 1800);
  });
});

const kortit = [...document.querySelectorAll(".mkortti")];
if (kortit.length) {
  const hae = document.getElementById("hae");
  const sirut = [...document.querySelectorAll(".siru")];
  const p = new URLSearchParams(location.search);
  if (p.get("q")) hae.value = p.get("q");
  for (const s of sirut) if ((p.get(s.dataset.f) || "").split(",").includes(s.dataset.v)) s.setAttribute("aria-pressed", "true");
  const suodata = () => {
    const sanat = hae.value.toLowerCase().split(/\s+/).filter(Boolean);
    const valitut = {};
    for (const s of sirut) if (s.getAttribute("aria-pressed") === "true") (valitut[s.dataset.f] ||= []).push(s.dataset.v);
    let n = 0;
    for (const k of kortit) {
      const d = k.dataset;
      let ok = sanat.every((w) => d.q.includes(w));
      if (ok && valitut.cat) ok = valitut.cat.includes(d.cat);
      if (ok && valitut.bus) ok = valitut.bus.some((b) => d.bus.split(" ").includes(b));
      if (ok && valitut.v) ok = valitut.v.every((v) => d.lo !== "" && +d.lo <= +v && +v <= +d.hi);
      if (ok && valitut.sheet) ok = d.sheet === "1";
      if (ok && valitut.plug) ok = d.plug !== "";
      k.hidden = !ok; n += ok;
    }
    document.getElementById("nakyy").textContent = n;
    document.getElementById("tyhja").hidden = n > 0;
    const q = new URLSearchParams();
    if (hae.value) q.set("q", hae.value);
    for (const [f, v] of Object.entries(valitut)) q.set(f, v.join(","));
    history.replaceState(null, "", (q.toString() ? "?" + q : location.pathname) + location.hash);
  };
  hae.addEventListener("input", suodata);
  for (const s of sirut) s.addEventListener("click", () => {
    s.setAttribute("aria-pressed", s.getAttribute("aria-pressed") === "true" ? "false" : "true"); suodata();
  });
  suodata();
}

const lomake = document.getElementById("tee");
if (lomake) {
  const koodi = document.querySelector("#kehote code");
  const host = "modulecraft.hardcraft.ai";
  const kirjoita = () => {
    const f = Object.fromEntries(new FormData(lomake));
    const mika = f.part ? ` of the ${f.part}` : "";
    let t = `Read https://${host}/llms.txt, https://${host}/make/ and the ModuleCraft format (FORMAT.md in ` +
      `github.com/hardcraft-ai/modulecraft). Make a ModuleCraft module${mika}` +
      (f.url ? ` from its page ${f.url}` : "") + `, category ${f.cat}.\n\n` +
      `- Read the maker's documents and the datasheet of the main chip. Write the facts in your own words; copy no pictures, drawings or text, and name every source with how sure it is. Mark estimates "# est".\n` +
      `- Use modulecraft new, fill in module.toml (pins in the board's printed order, supply, logic level, addresses, size, the circuit as parts and nets with KiCad symbols and LCSC numbers where you can), then run modulecraft check until it is clean.\n` +
      `- Draw its KiCad sheet with modulecraft sheet (PCBCraft) and show me the result.\n`;
    t += f.hand === "yes"
      ? `- I have one in hand: ask me to read its pin names aloud, compare them with what you wrote, and only then set verified = "module".\n`
      : `- I do not have one yet: leave verified = "maker" only if the maker publishes the pin order, otherwise "no".\n`;
    t += f.where === "public"
      ? `- When I agree, open a pull request to github.com/hardcraft-ai/modulecraft with the module's folder.`
      : `- Keep it in my own registry (the folder in MODULECRAFT_PATH); do not publish it.`;
    if (f.more && f.more.trim()) t += `\n\nWhat I know: ${f.more.trim()}`;
    koodi.textContent = t;
  };
  lomake.addEventListener("input", kirjoita);
  kirjoita();
}
