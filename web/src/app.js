"use strict";
const $ = (id) => document.getElementById(id);
const KEYS = ["page_size", "font_family", "body_size", "line_spacing", "margins", "chapter_start", "title_page", "toc", "running_heads", "drop_cap",
  "sheet_size", "printer_type", "imp_layout", "sig_format", "sig_sheets", "fold_marks", "sig_marks", "fmt_cover", "pdf_mode"];
const TABS = ["print", "sheets", "cover"];
let worker, next = 1, busy = false, book = null, made = null, tab = "print", at = 0, stale = false, last = null;
const waiting = new Map(), pics = new Map();

function say(text, bad) { $("say").textContent = text; $("say").classList.toggle("bad", !!bad); }
function setBusy(on, text) {
  busy = on; $("prog").classList.toggle("on", on); if (text) say(text);
  $("file").disabled = $("pastego").disabled = $("samplebtn").disabled = on; look();
}
function look() {
  $("update").disabled = busy || !book; $("update").classList.toggle("main", stale && !busy);
  for (const t of TABS) $("d_" + t).disabled = busy || !made || stale || !made.count[t];
  $("t_cover").hidden = $("d_cover").hidden = !(made && made.count.cover); $("how").hidden = !made;
  const n = count(); $("prev").disabled = !made || at <= 0; $("next").disabled = !made || at + step() >= n; $("at").disabled = !made;
}
function ask(what, a, give) {
  return new Promise((ok, no) => { const id = next++; waiting.set(id, [ok, no]); worker.postMessage({ id, what, a }, give || []); });
}
function heard(m) {
  const d = m.data;
  if (d.say !== undefined) { if (busy || !book) say(d.say); return; }
  const w = waiting.get(d.id); waiting.delete(d.id);
  if (d.error !== undefined) { console.error(d.more); w[1](new Error(d.error)); } else w[0](d.r);
}
function settings() {
  const s = {};
  for (const k of KEYS) { const e = $(k); s[k] = e.type === "checkbox" ? e.checked : e.type === "number" ? Math.min(+e.max, Math.max(+e.min, +e.value || +e.min)) : e.value; }
  return s;
}
function fill(id, list, v) { $(id).replaceChildren(...list.map((x) => new Option(x, x))); $(id).value = v; }

// ------------------------------------------------------------------ the parts: Python for the browser, the libraries, BookForge's engine
async function parts() {
  const files = {}, wheels = [], list = await (await fetch("parts/list.json", { cache: "no-cache" })).json(), all = list.reduce((a, x) => a + x.size, 0);
  let done = 0, box = null;
  try { box = await caches.open("bookforge-parts"); } catch (e) { /* (no store in this browser window: loaded each time) */ }
  const keep = new Set();
  await Promise.all(list.map(async (x) => {
    const url = new URL(`parts/${x.name}?v=${x.id}`, location.href).href; keep.add(url);
    let r = box && await box.match(url).catch(() => null);
    if (!r) {
      r = await fetch(url); if (!r.ok) throw new Error("a part of the page is missing (" + x.name + ")");
      if (box) await box.put(url, r.clone()).catch(() => {});
    }
    files[x.name] = await r.arrayBuffer(); done += x.size; say(`Loading BookForge: ${Math.round(100 * done / all)} % of ${Math.round(all / 1e6)} MB (only the first time)`);
  }));
  if (box) for (const k of await box.keys()) if (!keep.has(k.url)) box.delete(k);          // (an older version's parts)
  for (const x of list) if (x.name.endsWith(".whl")) wheels.push(x.name);                   // (in the order they need each other)
  return { files, wheels, src: await (await fetch("worker.js", { cache: "no-cache" })).text() };
}

const KEPT = "bookforge-web-settings";
function kept() { try { return JSON.parse(localStorage.getItem(KEPT)) || {}; } catch (e) { return {}; } }
function keepSettings() { try { const s = settings(); delete s.pdf_mode; localStorage.setItem(KEPT, JSON.stringify(s)); } catch (e) { /* (private window) */ } }

async function start() {
  setBusy(true, "Loading BookForge...");
  try {
    const p = await parts();
    worker = new Worker(URL.createObjectURL(new Blob([p.src], { type: "text/javascript" })));
    worker.onmessage = heard; worker.onerror = (e) => { say("BookForge couldn't start in this browser: " + (e.message || "unknown reason"), true); };
    const o = await ask("start", { files: p.files, wheels: p.wheels }, Object.values(p.files));
    const mine = kept();
    for (const k of KEYS) { const e = $(k), v = k in mine ? mine[k] : o.start[k]; if (e.tagName === "SELECT") { fill(k, o[k], v); if (e.selectedIndex < 0) e.value = o.start[k]; } else if (e.type === "checkbox") e.checked = v; else e.value = v; }
    $("sigrow").hidden = $("sig_format").value !== "Standard signatures";
    $("empty").querySelector("b").textContent = "Choose your book to begin"; $("emptytext").textContent = "Its pages show here, exactly as they will print.";
    setBusy(false, `Ready. This page runs the engine of BookForge ${o.version}.`);
  } catch (e) { setBusy(false); $("file").disabled = true; $("empty").querySelector("b").textContent = "BookForge couldn't start"; $("emptytext").textContent = "It needs an up-to-date Chrome, Edge, Firefox or Safari and about 1 GB of free memory. You can also get the full app (above)."; say("BookForge couldn't start: " + String(e.message || e), true); }
}

// ------------------------------------------------------------------ the book
async function read(src) {
  if (busy) return;
  last = src; setBusy(true, "Reading the book...");
  try {
    const a = { settings: settings() };
    if (src.file) { a.name = src.file.name; src.data ??= await src.file.arrayBuffer(); a.data = src.data.slice(0); } else a.paste = src.paste;
    const r = await ask("read", a, a.data ? [a.data] : []);
    book = r; $("details").hidden = false; $("title").value = r.title; $("author").value = r.author;
    $("dropname").textContent = src.file ? src.file.name : "Choose a file, or drop it here";
    $("chs").hidden = !r.chapters.length;
    $("chs").replaceChildren(...r.chapters.map((c, i) => {
      const l = document.createElement("label"), b = document.createElement("input"), t = document.createElement("span"), w = document.createElement("i");
      b.type = "checkbox"; b.checked = true; b.dataset.i = i; b.onchange = changed; t.textContent = c.title; w.textContent = c.words.toLocaleString() + " words";
      if (c.level === 0) t.style.fontWeight = 600; l.append(b, t, w); return l;
    }));
    $("chhint").textContent = r.fixed ? `This PDF's ${r.fixed} pages are kept as they are. Choose “Rebuild” above to set its text anew.`
      : `${r.chapters.filter((c) => c.level !== 0).length} chapters found. Untick the ones you don't want to print.`;
    setBusy(false); await build(true);
  } catch (e) { setBusy(false); say("This book couldn't be read: " + e.message, true); }
}
async function build(first) {
  if (busy || !book) return;
  setBusy(true, "Making the pages...");
  try {
    const s = settings(); s.title = $("title").value; s.author = $("author").value;
    const inc = [...$("chs").querySelectorAll("input")].map((x) => x.checked);
    const t = performance.now(), r = await ask("build", { settings: s, include: inc });
    for (const u of pics.values()) URL.revokeObjectURL(u);
    pics.clear(); made = r; stale = false; if (first) at = 0;
    const some = (n, a, b) => `${n.toLocaleString()} ${n === 1 ? a : b}`;
    if (!r.count[tab]) choose("print");
    $("notes").textContent = r.notes;
    setBusy(false, some(r.count.print, "page", "pages") + (r.sheets ? `, ${some(r.sheets, "sheet", "sheets")} of paper, spine about ${r.spine} in` : "") + `. Made in ${((performance.now() - t) / 1000).toFixed(1)} s.`);
    show(); if (first && innerWidth <= 860) $("right").scrollIntoView({ behavior: "smooth" });
  } catch (e) { setBusy(false); say(e.message, true); }
}
function changed() { keepSettings(); if (!book || !made) return; stale = true; if (!busy) say("Changed: press Update preview to see it."); look(); }

// ------------------------------------------------------------------ the preview
const count = () => made ? made.count[tab] : 0;
const step = () => tab === "print" && innerWidth > 860 ? 2 : 1;
async function picture(i) {
  const k = tab + i; if (pics.has(k)) return pics.get(k);
  const u = URL.createObjectURL(new Blob([await ask("picture", { which: tab, i, width: tab === "print" ? 900 : 1500 })], { type: "image/png" }));
  pics.set(k, u); return u;
}
let showing = 0;
async function show() {
  if (!made) return;
  const me = ++showing, n = count(), two = step() === 2; at = Math.max(0, Math.min(at, n - 1));
  let list = [at];
  if (two) { const l = at % 2 ? at : at - 1; at = Math.max(0, l); list = [l, l + 1]; }        // (page 1 is a right-hand page)
  $("at").value = at + 1; $("at").max = n; $("of").textContent = tab === "print" ? `of ${n} pages` : tab === "sheets" ? `of ${n} sides` : ""; look();
  const urls = await Promise.all(list.map((i) => i >= 0 && i < n ? picture(i) : null)); if (me !== showing) return;
  $("empty").hidden = true; $("spread").hidden = false;
  const seen = urls.find((u) => u);
  $("spread").replaceChildren(...urls.map((u, k) => { const g = new Image(); g.src = u || seen; g.alt = u ? (tab === "cover" ? "The cover: back, spine and front" : `${tab === "print" ? "Page" : "Side"} ${list[k] + 1}`) : ""; if (!u) g.className = "none";
    g.style.maxHeight = "100%"; g.style.maxWidth = two ? "50%" : "100%"; return g; }));
}
function go(by) { if (!made) return; const n = count(); let a = at + by; if (step() === 2 && at === 0 && by > 0) a = 1; at = Math.max(0, Math.min(a, n - 1)); show(); }
async function download(which) {
  try {
    const names = made.names[which];
    for (const [i, name] of names.entries()) {
      const b = await ask("file", { which, i }), a = document.createElement("a");
      a.href = URL.createObjectURL(new Blob([b], { type: "application/pdf" })); a.download = name; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 60000);
      if (names.length > 1) await new Promise((ok) => setTimeout(ok, 700));
    }
    say(`Saved to your downloads: ${names.join(" and ")}.` + (which === "sheets" ? " “How to print” says how to print and fold them." : ""));
  } catch (e) { say("The file couldn't be saved: " + e.message, true); }
}

for (const k of KEYS) $(k).addEventListener("change", () => { $("sigrow").hidden = $("sig_format").value !== "Standard signatures"; if (k === "pdf_mode" && last) read(last); else changed(); });
for (const k of ["title", "author"]) $(k).addEventListener("input", changed);
$("file").onclick = (e) => { e.target.value = ""; };          // (so the same file can be chosen again)
$("file").onchange = (e) => { const f = e.target.files[0]; if (f) take(f); };
function take(f) { $("pdfrow").hidden = !/\.pdf$/i.test(f.name); read({ file: f }); }
for (const t of ["dragover", "dragenter"]) addEventListener(t, (e) => { e.preventDefault(); $("drop").classList.add("over"); });
for (const t of ["dragleave", "drop"]) addEventListener(t, (e) => { e.preventDefault(); $("drop").classList.remove("over"); if (t === "drop" && e.dataTransfer.files[0]) take(e.dataTransfer.files[0]); });
$("pastebtn").onclick = () => { $("pastebox").hidden = !$("pastebox").hidden; if (!$("pastebox").hidden) $("paste").focus(); };
$("pastego").onclick = () => { if ($("paste").value.trim()) { $("pdfrow").hidden = true; read({ paste: $("paste").value }); } else say("Paste the book's text into the box first.", true); };
$("update").onclick = () => build(false);
function choose(t) { tab = t; at = 0; for (const x of TABS) $("t_" + x).setAttribute("aria-selected", x === t); }
for (const t of TABS) { $("d_" + t).onclick = () => download(t); $("t_" + t).onclick = () => { if (tab === t) return; choose(t); if (made) show(); }; }
$("how").onclick = () => $("howbox").showModal(); $("howclose").onclick = () => $("howbox").close();
$("samplebtn").onclick = async () => { try { const r = await fetch("sample.epub"); $("pdfrow").hidden = true; read({ file: new File([await r.blob()], "Alice in Wonderland (sample).epub") }); } catch (e) { say("The sample couldn't be loaded: " + e.message, true); } };
$("prev").onclick = () => go(-step()); $("next").onclick = () => go(step());
$("at").onchange = () => { at = Math.max(0, (+$("at").value || 1) - 1); show(); };
addEventListener("keydown", (e) => { if (/INPUT|SELECT|TEXTAREA/.test(document.activeElement.tagName)) return; if (e.key === "ArrowRight") go(step()); if (e.key === "ArrowLeft") go(-step()); });
start();
