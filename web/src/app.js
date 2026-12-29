// BookForge Web: the page. The book is in the worker (web_engine.py); here are the settings, the steps and the preview.
"use strict";
const $ = (id) => document.getElementById(id);
let worker, next = 1, OPT = null, S = {}, YOURS = new Set(), BOOK = null, SRC = null, TR = {}, LANG = "en";
let step = "src", busy = 0, made = null, tab = "print", at = 0, stale = false, wantRead = false, unsaved = false, lastTook = 0, filesMade = null, opened = {};
const waiting = new Map(), pics = new Map(), TABS = ["print", "sheets", "cover"], OWN = {};

const T = (s, ...a) => { let r = TR[s] || s; a.forEach((x, i) => { r = r.replaceAll(`{${i}}`, x); }); return r; };
/** An element: h("div.card", {onclick}, child, "text", [more]) */
function h(what, props, ...kids) {
  const [tag, ...cls] = what.split("."), e = document.createElement(tag || "div"); if (cls.length) e.className = cls.join(" ");
  for (const [k, v] of Object.entries(props || {})) {
    if (v === undefined || v === null || v === false) continue;
    if (k.startsWith("on")) e.addEventListener(k.slice(2), v); else if (k === "style" && typeof v === "object") Object.assign(e.style, v); else if (k in e && !["list", "form", "type"].includes(k)) e[k] = v; else e.setAttribute(k, v === true ? "" : v);
  }
  e.append(...kids.flat(3).filter((x) => x !== null && x !== undefined && x !== false)); return e;
}
function ask(fn, ...args) {
  return new Promise((ok, no) => { const id = next++; waiting.set(id, [ok, no]); worker.postMessage({ id, fn, args }, args.filter((a) => a instanceof ArrayBuffer)); });
}
const eng = (fn, ...a) => ask(fn, JSON.stringify(S), ...a.map((x) => x instanceof ArrayBuffer || typeof x !== "object" ? x : JSON.stringify(x)));
function heard(m) {
  const d = m.data;
  if (d.say !== undefined) { if (busy) say(T(d.say)); return; }
  const w = waiting.get(d.id); waiting.delete(d.id);
  if (d.error !== undefined) { console.warn(d.more); w[1](new Error(d.error)); } else w[0](d.r);
}
function say(text, bad) { $("say").textContent = text; $("say").classList.toggle("bad", !!bad); }
function setBusy(on, text) { busy = Math.max(0, busy + (on ? 1 : -1)); $("prog").classList.toggle("on", busy > 0); document.body.classList.toggle("busy", busy > 0); if (text) say(text); look(); }
/** Run something that takes a while: one at a time, errors in words. */
let line = Promise.resolve();
function work(text, f, fail) {
  const go = async () => { setBusy(true, text); try { return await f(); } catch (e) { say(!fail ? e.message : fail.includes("{0}") ? fail.replace("{0}", e.message.replace(/\.$/, "")) : fail.replace(/:?$/, ": ") + e.message, true); return undefined; } finally { setBusy(false); } };
  return (line = line.then(go, go));
}

// ------------------------------------------------------------------ dialogs
function dialog(title, body, buttons, wide) {
  const d = $("box"); d.className = wide || "";
  return new Promise((done) => {
    const close = (v) => { d.close(); d.onclose = null; d.replaceChildren(); done(v); };
    d.replaceChildren(h("div.dhead", {}, h("h2", {}, title), h("button.icon", { onclick: () => close(null), "aria-label": T("Close") }, "✕")), h("div.dbody", {}, body),
      buttons ? h("div.dfoot", {}, buttons.map(([text, value, main]) => h("button" + (main ? ".main" : ""), { onclick: () => { const v = typeof value === "function" ? value() : value; if (v !== undefined) close(v); } }, text))) : "");
    d.onclose = () => close(null); d.oncancel = () => {}; if (!d.open) d.showModal(); d.close_ = close;
  });
}
const confirmBox = (title, text, yes, no) => dialog(title, h("p", {}, text), [[no || T("Cancel"), false], [yes || "OK", true, true]]);
function pick(accept, many) {
  return new Promise((ok) => { const p = $("pick"); p.accept = accept; p.multiple = !!many; p.value = ""; p.onchange = () => ok([...p.files]); p.oncancel = () => ok([]); p.click(); });
}
function save(name, data, type) { const a = h("a", { download: name, href: URL.createObjectURL(new Blob([data], { type: type || "application/octet-stream" })) }); a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 60000); }

// ------------------------------------------------------------------ settings
const KEPT = "bookforge-web-2";
function keepSettings() {
  try { const o = {}; for (const [k, v] of Object.entries(S)) if (v !== START_S[k] && !OPT.book_keys.includes(k) && !["pn_digits_dir", "pn_glyphs_dir", "source_path"].includes(k)) o[k] = v; localStorage.setItem(KEPT, JSON.stringify(o)); } catch (e) { /* (private window) */ }
}
let START_S = {};
function firstSettings() {
  START_S = { ...OPT.standard, ...OPT.start, dedication: "", note_text: "", blurb: "", hyph_words: "" }; S = { ...START_S };
  try {
    const old = JSON.parse(localStorage.getItem("bookforge-web-settings") || "null"), mine = JSON.parse(localStorage.getItem(KEPT) || "null");
    if (!mine && old) { delete old.margins; for (const k of Object.keys(old)) if (k in S) S[k] = old[k]; }        // (the first web version's)
    for (const [k, v] of Object.entries(mine || {})) if (k in S && typeof v === typeof S[k]) S[k] = v;
  } catch (e) { /* (private window) */ }
}
function setKey(k, v) {
  if (S[k] === v) return;
  S[k] = v; YOURS.add(k); unsaved = true;
  if (k === "pn_custom_wrap" || k === "pn_custom_over_text") YOURS.add("pn_custom_wrap");
  keepSettings(); refresh();
  if (OPT.parse.includes(k)) parseChanged(); else changed();
}
/** Settings that the engine changed (a project, an edited page, Forgemaster): shown, not counted as yours. */
function setMany(d) { Object.assign(S, d); keepSettings(); showSettings(); }
function parseChanged() {
  if (!BOOK || !BOOK.can_reread) return;
  if (!BOOK.undo) { clearTimeout(parseChanged.t); parseChanged.t = setTimeout(readAgain, 500); return; }
  wantRead = true; say(T("The source settings changed. Press “Find chapters again” to use them (your changes to the chapters are lost then).")); draw();
}

// ------------------------------------------------------------------ the form: every field of steps.js
let live = [];                       // what is on the page now: [{key, show(), node, if}]
function field(f) {
  const [key, label, kind, o = {}] = f;
  if (key === "-") return h("p.sub", {}, T(label));
  const id = "f_" + key, hint = o.h && h("small", {}, T(o.h)), box = { key, if: o.if };
  let node, e;
  const lab = label && h("label", { htmlFor: id }, T(label));
  if (kind === "check") {
    e = h("input", { type: "checkbox", id, onchange: () => setKey(key, e.checked) }); node = h("div.fc", {}, h("label.c", {}, e, h("span", {}, T(label))), hint); box.show = () => { e.checked = !!S[key]; };
  } else if (kind === "num") {
    e = h("input", { type: "number", id, min: o.min, max: o.max, step: o.step, inputMode: "decimal", onchange: () => { let v = parseFloat(e.value.replace(",", ".")); if (!(v === v)) v = START_S[key]; v = Math.min(o.max, Math.max(o.min, v)); e.value = v; setKey(key, v); } });
    node = h("div.f", {}, lab, h("div.in", {}, e, o.u && h("span.u", {}, T(o.u))), hint); box.show = () => { e.value = +(+S[key]).toFixed(4); };
  } else if (kind === "text") {
    e = h("input", { type: "text", id, spellcheck: false, placeholder: "", oninput: () => { clearTimeout(e.t); e.t = setTimeout(() => setKey(key, e.value), 350); }, onchange: () => { clearTimeout(e.t); setKey(key, e.value); } });
    node = h("div.f.wide", {}, lab, e, hint); box.show = () => { if (document.activeElement !== e) e.value = S[key] ?? ""; if (o.ph) e.placeholder = BOOK && BOOK[o.ph] ? BOOK[o.ph] : ""; };
  } else if (kind === "area") {
    e = h("textarea", { id, "aria-label": T(label || "Text"), oninput: () => { clearTimeout(e.t); e.t = setTimeout(() => setKey(key, e.value), 500); }, onchange: () => { clearTimeout(e.t); setKey(key, e.value); } });
    const sec = { dedication: "dedication", note_text: "note", blurb: "blurb" }[key], note = h("small.warm", { hidden: true }, T("Formatted in Book Editor, so it is changed there (Back to automatic there lets you type it here again)."));
    node = h("div.f.wide", {}, lab, e, note, hint); box.show = () => { if (document.activeElement !== e) e.value = S[key] ?? ""; const ed = sec && BOOK && BOOK.sections.find((x) => x.key === sec)?.edited; e.disabled = !!ed; note.hidden = !ed; };
  } else if (kind === "sel" || kind === "font") {
    e = h("select", { id, onchange: () => setKey(key, e.value) }); fill(e, key, kind, o); node = h("div.f", {}, lab, e, hint); box.show = () => { if (kind === "font") fill(e, key, kind, o); if (![...e.options].some((x) => x.value === S[key])) e.append(new Option(S[key], S[key])); e.value = S[key]; };
  } else if (kind === "radio") {
    const set = (v) => { YOURS.add("pn_custom_wrap"); S.pn_custom_wrap = v === "around"; if (v !== "around") S.pn_custom_over_text = v === "over"; unsaved = true; keepSettings(); refresh(); changed(); };
    const rs = o.o.map(([v, t]) => h("input", { type: "radio", name: id, value: v, onchange: () => set(v) }));
    node = h("div.f.wide", {}, h("span.lab", {}, T(label)), o.o.map(([, t], i) => h("label.c", {}, rs[i], h("span", {}, T(t))))); box.show = () => { const v = S.pn_custom_wrap ? "around" : S.pn_custom_over_text ? "over" : "margin"; for (const r of rs) r.checked = r.value === v; };
  } else if (kind === "art") {
    const im = h("img", { alt: "", hidden: true }), clear = h("button", { type: "button", onclick: () => { setKey(key, ""); } }, T("Clear"));
    const choose = async () => { const [f] = await pick("image/*"); if (!f) return; const d = await f.arrayBuffer(); await work(T("Reading the source..."), async () => { const p = await ask("put", o.kind, f.name, d); S[key] = ""; setKey(key, p); say(f.name); }, T("That picture can't be used: {0}.")); };
    node = h("div.f.wide", {}, h("span.lab", {}, T(label)), h("div.artrow", {}, im, h("button", { type: "button", id, onclick: choose }, T("Browse...")), clear)); let was = null;
    box.show = async () => { clear.hidden = !S[key]; if (was === S[key] + (BOOK?.rev || 0)) return; was = S[key] + (BOOK?.rev || 0); if (!S[key]) { im.hidden = true; return; } try { const d = await eng("art", o.kind, 200); im.hidden = !d.byteLength; if (d.byteLength) im.src = URL.createObjectURL(new Blob([d], { type: "image/png" })); } catch (x) { im.hidden = true; } };
  } else if (kind === "pics") {
    const list = h("small", {});
    const choose = async () => { const fs = await pick("image/*", true); if (!fs.length) return; await work(T("Reading the source..."), async () => { let r; for (const f of fs) r = await ask("put", o.kind, f.name, await f.arrayBuffer()); S[key] = ""; setKey(key, r.dir); list.textContent = r.files.join(", "); }); };
    node = h("div.f.wide", {}, h("span.lab", {}, T(label)), h("div.artrow", {}, h("button", { type: "button", id, onclick: choose }, T("Choose...")), h("button", { type: "button", onclick: async () => { await ask("clear_folder", o.kind); list.textContent = ""; setKey(key, ""); } }, T("Clear"))), list, hint); box.show = () => {};
  }
  box.node = node; node.dataset.key = key; live.push(box); return node;
}
function choices(key, o) {
  if (o.o === "split") return SPLITS;
  const l = Array.isArray(o.o) ? o.o : OPT.lists[key] || []; return [...l, ...(o.more || [])].map((x) => Array.isArray(x) ? x : [x, x]);
}
function fill(e, key, kind, o) {
  if (kind === "font") {
    const F = OPT.fonts, g = (name, l) => l.length ? [h("optgroup", { label: T(name) }, l.map((x) => new Option(x, x)))] : [];
    e.replaceChildren(...(o.o || []).map((x) => new Option(T(x), x)), ...g("My fonts", F.mine), ...g("Book fonts", F.book), ...g("Display fonts", F.display), ...g("Built-in", F.builtin)); return;
  }
  e.replaceChildren(...choices(key, o).map(([v, t]) => new Option(T(t), v)));
}
function refresh() { for (const b of live) if (b.if && b.node) b.node.hidden = !b.if(S); for (const c of cardsNow) if (c.if) c.node.hidden = !c.if(S); for (const b of live) b.after?.(); }
function showSettings() { for (const b of live) b.show?.(); refresh(); }

// ------------------------------------------------------------------ the steps
let cardsNow = [];
function draw(keepScroll) {
  const st = STEPS.find((x) => x.id === step), w = $("work"), y = w.scrollTop; live = []; cardsNow = [];
  document.body.dataset.step = step; w.classList.toggle("wide", !!st.wide);
  $("steps").replaceChildren(...STEPS.map((x, i) => h("button.step" + (x.id === step ? ".on" : ""), { onclick: () => go(x.id), "aria-current": x.id === step ? "step" : null }, h("i", {}, i + 1), h("span", {}, T(x.name)))),
    h("div.sidefoot", {}, h("button.forge", { id: "forgebtn", onclick: () => openForge(), disabled: !BOOK || !!BOOK.fixed }, "⚒ ", T("Forgemaster")), h("p", {}, T("Your book stays on this device: nothing is uploaded."))));
  const i = STEPS.indexOf(st), nextStep = STEPS[i + 1];
  const cards = st.cards.map((c, n) => {
    if (!c.t) return OWN[c.own](c);
    const id = st.id + n, body = h("div.body" + (c.two ? ".two" : ""), {}, (c.f || []).map(field), c.own && own(c)); const shut = c.shut && !opened[id];
    const head = c.shut ? h("button.chead", { "aria-expanded": String(!shut), onclick: () => { opened[id] = !opened[id]; node.classList.toggle("shut", !opened[id]); head.setAttribute("aria-expanded", String(!!opened[id])); } }, h("h2", {}, T(c.t)), h("i", {}, "⌄")) : h("div.chead", {}, h("h2", {}, T(c.t)));
    const node = h("section" + (shut ? ".shut" : ""), {}, head, c.s && h("p.lead", {}, T(c.s)), body); if (c.if) cardsNow.push({ if: c.if, node }); return node;
  });
  w.replaceChildren(h("div.title", {}, h("div", {}, h("h1", {}, T(st.head)), h("p", {}, T(st.lead))), nextStep && h("button.main", { onclick: () => go(nextStep.id) }, T("Next: {0}", T(nextStep.name)))), h("div.cards", {}, cards));
  showSettings(); w.scrollTop = keepScroll ? y : 0; look();
}
function own(c) {
  const [what, arg] = c.own.split(":"); if (what === "edit") return h("button.link", { onclick: () => editSection(arg), disabled: !BOOK || !!BOOK.fixed }, T(c.own_t));
  return OWN[what](c, arg);
}
function go(id) { if (step === "edit" && id !== "edit") leaveEditor(); step = id; draw(); $("work").focus({ preventScroll: true }); if (id === "edit") enterEditor(); }

OWN.source = () => {
  const drop = h("button.drop", { id: "drop", type: "button", onclick: () => $("file").click() }, h("b", { id: "dropname" }, SRC ? SRC.name : T("Choose a file, or drop it here")), h("span", {}, T("EPUB, Word (.docx), PDF, text, Markdown or web page. Also a .bookforge project.")));
  const text = h("textarea", { id: "paste", "aria-label": T("The book's text"), placeholder: "Chapter 1\n\nIt was a dark night..." }), box = h("div", { hidden: true, id: "pastebox" }, text, h("button", { id: "pastego", onclick: () => text.value.trim() ? take(null, text.value) : say(T("Paste the book's text into the box first."), true) }, T("Use this text")));
  return [drop, h("div.row", {}, h("button.link", { id: "pastebtn", onclick: () => { box.hidden = !box.hidden; if (!box.hidden) text.focus(); } }, T("Paste text instead")), h("button.link", { id: "samplebtn", onclick: sample }, T("Try a sample book")), h("span", { id: "again_" })), box];
};
OWN.found = () => {
  if (!BOOK) return h("p.lead", {}, T("Nothing chosen yet")); const c = BOOK.chapters, n = c.reduce((a, x) => a + x.words, 0), row = (a, b) => h("div.kv", {}, h("span", {}, T(a)), h("b", {}, b));
  return BOOK.fixed ? [row("Book", BOOK.title), h("p.lead", {}, T("This PDF's {0} pages are kept as they are. Choose “Rebuild as an editable book” below to set its text anew.", BOOK.fixed))]
    : [row("Book", BOOK.title || T("Untitled book")), row("Detected chapters", c.filter((x) => x.level !== 0 || !c.some((y) => y.level !== 0)).length.toLocaleString()), row("Pictures", BOOK.pictures.toLocaleString()), row("Words", n.toLocaleString())];
};
OWN.again = () => h("div.row", {}, h("button" + (wantRead ? ".main" : ""), { id: "again", disabled: !BOOK || !BOOK.can_reread, onclick: async () => { if (BOOK.undo && !await confirmBox(T("Find chapters again"), T("Find the chapters again from the source? Your changes to the chapters and their text will be lost (your own pages, like the title page, stay)."), T("Find chapters again"))) return; readAgain(); } }, T("Find chapters again")), BOOK && !BOOK.can_reread && h("small", {}, T("This book came from a project, so there is no source file to read again.")));
OWN.langwords = () => h("button.link", { onclick: async () => { const [a, b] = await eng("chapter_words"); S.chapter_words = a; setKey("part_words", b); S.chapter_words = a; showSettings(); parseChanged(); } }, T("Copy the language's words here"));
OWN.contents = (c) => h("button", { onclick: () => editContents(), disabled: !BOOK || !!BOOK.fixed }, T(c.own_t));
OWN.sections = () => h("div.chips", {}, (BOOK ? BOOK.sections : []).filter((x) => x.key !== "blurb").map((x) => h("button", { onclick: () => editSection(x.key), disabled: !!BOOK.fixed }, T(x.name), x.edited && h("em", {}, " · " + T("changed")))), !BOOK && h("p.lead", {}, T("Read a source first (Import Book step).")));
OWN.pagesize = () => { const e = h("p.lead", {}); live.push({ show() {}, after() { const [w, x] = S.page_size === "Custom" ? [S.custom_w, S.custom_h] : OPT.page_sizes[S.page_size] || [0, 0], f = (n) => +n.toFixed(2); e.textContent = T("Final trimmed size: {0} × {1} in ({2} × {3} mm)", f(w), f(x), f(w * 25.4), f(x * 25.4)) + ". " + T("Text area inside the margins: {0} × {1} in.", f(w - S.margin_inner - S.margin_outer), f(x - S.margin_top - S.margin_bottom)); } }); return e; };
OWN.fonts = () => h("div.row", {}, h("button", { id: "myfonts", onclick: addFonts }, T("Add my own fonts...")), h("small", {}, OPT.fonts.mine.length ? OPT.fonts.mine.join(", ") : T("Any font files (.ttf, .otf, .woff), for example Regular, Italic and Bold together.")));
/** A file of settings: all of them (never the book's own words, pictures or language), or only how the text looks. */
const presetFile = (keys, more) => { const d = { ...more }; for (const k of keys) d[k] = S[k]; return JSON.stringify(d, null, 1); };
async function presetIn(keys, looks) {
  const [f] = await pick(".json"); if (!f) return; let d; try { d = JSON.parse(await f.text()); } catch (e) { d = {}; } const l = keys.filter((k) => k in d && typeof d[k] === typeof S[k]), n = f.name.replace(/\.json$/i, ""), new_ = l.filter((k) => d[k] !== S[k]);
  if (!l.length) return say(T(looks ? "That file has no typography settings in it." : "That file can't be used: {0}.", f.name), true);
  if (looks && !new_.length) return say(T("That preset's typography settings are the ones you already have: nothing to change."));
  if (looks && !await confirmBox(T("Apply typography preset"), T("Apply “{0}”? It replaces {1} of your typography settings (fonts, sizes, spacing, drop caps, headings) with the preset's. Nothing else changes.", n, new_.length), T("Apply typography preset"))) return;
  for (const k of new_) { S[k] = d[k]; YOURS.add(k); } keepSettings(); showSettings(); changed(); if (looks) say(T("Typography preset applied: {0} settings from {1}. Nothing else was changed.", l.length, n));
}
const PLAIN = () => Object.keys(START_S).filter((k) => !OPT.book_keys.includes(k) && !OPT.app_only.includes(k));
OWN.presets = () => h("div.row", {}, h("button", { onclick: () => save("BookForge preset.json", presetFile(PLAIN()), "application/json") }, T("Save settings as preset...")), h("button", { onclick: () => presetIn(PLAIN()) }, T("Load preset...")), h("button", { onclick: () => save("BookForge typography.json", presetFile(OPT.typography, { [OPT.typography_mark]: 1 }), "application/json") }, T("Save typography preset...")), h("button", { onclick: () => presetIn(OPT.typography, true) }, T("Apply typography preset...")),
  h("button", { onclick: async () => { if (!await confirmBox(T("Reset"), T("Put every setting back to its default?"))) return; for (const k of Object.keys(START_S)) if (!OPT.book_keys.includes(k) && k !== "source_mode" && k !== "source_path") S[k] = START_S[k]; YOURS.clear(); keepSettings(); showSettings(); changed(); } }, T("Reset all settings to defaults")));
OWN.layouthelp = () => { const e = h("p.lead", {}); live.push({ show() {}, after() { clearTimeout(e.t); e.t = setTimeout(async () => { if (!worker || !OPT) return; try { const r = await eng("summary"); e.textContent = r.problem ? r.problem : T(r.layout_help || LAYOUT_WORDS[S.imp_layout] || ""); e.classList.toggle("bad", !!r.problem); const p = $("paperline"); if (p) p.textContent = r.paper || ""; } catch (x) { /* said elsewhere */ } }, 200); } }); return e; };
const LAYOUT_WORDS = { "Folio - 2 pages per side": "Folio: 2 book pages on each side of a sheet, folded once.", "Quarto - 4 pages per side": "Quarto: 4 book pages on each side of a sheet, folded twice, then the folds are cut open.", "Octavo - 8 pages per side": "Octavo: 8 book pages on each side of a sheet, folded three times, then the folds are cut open.", "Sextodecimo - 16 pages per side": "Sextodecimo: 16 book pages on each side of a sheet, folded four times, then the folds are cut open." };
OWN.flip = () => [h("p.lead", { id: "paperline" }), h("p.lead", {}, T("Print at Actual size / 100%. If your printer only offers the other flip, tick Rotate back sides 180°. Print one test sheet first."))];
OWN.make = () => {
  const list = h("div", { id: "files" }); const show = () => list.replaceChildren(...(filesMade && !filesMade.old ? [h("h3", {}, T("Your files")), ...filesMade.files.map((f) => h("div.filerow", {}, h("span", {}, h("b", {}, T(f.what || f.name)), h("small", {}, f.name + " · " + size(f.size))), h("button", { onclick: () => download(f) }, T("Download")))),
    h("div.row", {}, h("button.main", { id: "zip", onclick: async () => save((filesMade.folder || "Book") + ".zip", await ask("all_files"), "application/zip") }, T("Download everything (.zip)")), h("button", { onclick: () => showNotes() }, T("How to print and fold it")))] : filesMade ? [h("p.lead.warm", {}, T("Something changed since these files were made. Make them again to get the new ones."))] : []));
  show(); OWN.make.show = show;
  return h("div", {}, h("div.row", {}, h("button.main.big", { id: "generate", disabled: !BOOK || busy > 0, onclick: generate }, T("Generate printing files"))), list);
};
const size = (n) => n > 1e6 ? (n / 1e6).toFixed(1) + " MB" : Math.max(1, Math.round(n / 1000)) + " KB";
async function download(f) { save(f.name.split("/").pop(), await ask("file", f.name), f.name.endsWith(".pdf") ? "application/pdf" : f.name.endsWith(".epub") ? "application/epub+zip" : "application/octet-stream"); say(T("Saved to your downloads: {0}.", f.name)); }
const showNotes = () => dialog(T("How to print and fold it"), h("pre", { id: "notes" }, filesMade.notes), [[T("Close"), true, true]], "wide");
async function generate(only) {
  if (!BOOK) return null; await flushEditor(); const was = only instanceof Event ? null : only;
  return work(T("Making your files..."), async () => {
    const s = was ? { ...S, fmt_pdf: false, fmt_impose: was === "fmt_cover" && S.fmt_impose, fmt_cover: false, fmt_epub: false, fmt_docx: false, fmt_html: false, fmt_txt: false, [was]: true } : S;
    const r = await ask("make", JSON.stringify(s), !was); if (!was) { filesMade = r; OWN.make.show?.(); } say(T("Made {0} file(s) in {1} s.", r.files.length, r.seconds)); return r;
  }, T("The files couldn't be made: {0}."));
}
async function addFonts() {
  const fs = await pick(".ttf,.otf,.ttc,.woff,.woff2", true); if (!fs.length) return;
  await work(T("Looking for fonts..."), async () => { const before = new Set(OPT.fonts.mine); for (const f of fs) { const d = await f.arrayBuffer(); keepFont(f.name, d.slice(0)); OPT.fonts = await ask("put", "font", f.name, d); } draw(true); const got = OPT.fonts.mine.filter((x) => !before.has(x)); say(got.length ? T("Added: {0}. It is in every font list now.", got.join(", ")) : T("Added.")); if (made) changed(); });
}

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
  if (box) for (const k of await box.keys()) if (!keep.has(k.url) && !k.url.includes("/more/")) box.delete(k);          // (an older version's parts)
  for (const x of list) if (x.name.endsWith(".whl")) wheels.push(x.name);                   // (in the order they need each other)
  return { files, wheels, src: await (await fetch("worker.js", { cache: "no-cache" })).text() };
}
async function start() {
  theme(); setBusy(true, "Loading BookForge...");
  try {
    const p = await parts();
    worker = new Worker(URL.createObjectURL(new Blob([p.src], { type: "text/javascript" })));
    worker.onmessage = heard; worker.onerror = (e) => { say("BookForge couldn't start in this browser: " + (e.message || "unknown reason"), true); };
    OPT = await ask("start", p.files, p.wheels); firstSettings(); await keptFonts(); await firstLanguage(); toolbar(); draw();
    $("file").disabled = false; empty(T("Choose your book file"), T("Its pages show here, exactly as they will print.")); offerLast();
    setBusy(false); say(T("Ready. This page runs the engine of BookForge {0}.", OPT.version));
  } catch (e) { setBusy(false); empty("BookForge couldn't start", "It needs an up-to-date Chrome, Edge, Firefox or Safari and about 1 GB of free memory. You can also get the full app (above)."); say("BookForge couldn't start: " + String(e.message || e), true); console.error(e); }
}
function empty(a, b) { $("empty").hidden = false; $("spread").hidden = true; $("empty").querySelector("b").textContent = a; $("emptytext").textContent = b; }
function theme(next) {
  let v = "auto"; try { v = localStorage.getItem("bookforge-web-look") || "auto"; } catch (e) { /* */ }
  if (next) { v = document.documentElement.dataset.look === "dark" ? "light" : "dark"; try { localStorage.setItem("bookforge-web-look", v); } catch (e) { /* */ } }
  if (v === "auto") delete document.documentElement.dataset.look; else document.documentElement.dataset.look = v;
  const dark = v === "dark", b = $("look"); if (b) { b.replaceChildren(h("i", {}, dark ? "☀" : "☾"), h("span", {}, T(dark ? "Light mode" : "Dark mode"))); b.title = T(dark ? "Light mode" : "Dark mode"); }
}
function toolbar() {
  const b = (id, icon, text, f, title) => h("button.tool", { id, onclick: f, title: T(title || text) }, h("i", {}, icon), h("span", {}, T(text)));
  $("tools").replaceChildren(b("openbtn", "📂", "Open", () => $("file").click(), "Open a book or a project"), b("savebtn", "💾", "Save project", saveProject, "Save the book with all your changes, to go on later here or in the app"), b("undobtn", "↶", "Undo", () => undo(true)), b("redobtn", "↷", "Redo", () => undo(false)));
  $("links").replaceChildren(h("button.tool", { id: "look", onclick: () => theme(true) }), languageBox(), h("a", { href: "https://github.com/chunksbabyruth/BookForge/releases/latest", target: "_blank", rel: "noopener" }, T("Get the full app")), h("a", { href: "https://github.com/chunksbabyruth/BookForge/issues", target: "_blank", rel: "noopener" }, T("Report a problem")), h("button.link", { id: "helpbtn", onclick: () => helpBox() }, T("Help")), h("a", { href: "licences.html", target: "_blank", rel: "noopener" }, T("About"))); theme();
  for (const [id, t] of [["t_print", "Book pages"], ["t_sheets", "Printing sheets"], ["t_cover", "Cover"], ["update", "Update preview"], ["d_print", "Print PDF"], ["d_sheets", "Sheets PDF"], ["d_cover", "Cover PDF"], ["showright", "Preview"]]) $(id).textContent = T(t);
  look();
}
function look() {
  const ok = BOOK && !busy; if ($("undobtn")) { const in_ = step === "edit" && $("text"); $("undobtn").disabled = !(BOOK && (BOOK.undo || (in_ && ED.back.length))); $("redobtn").disabled = !(BOOK && (BOOK.redo || (in_ && ED.fwd.length))); $("savebtn").disabled = !BOOK || !!BOOK.fixed; }
  $("update").disabled = !ok; $("update").classList.toggle("main", !!(stale && ok)); if ($("generate")) $("generate").disabled = !ok; if ($("forgebtn")) $("forgebtn").disabled = !BOOK || !!BOOK.fixed;
  for (const t of TABS) $("d_" + t).disabled = !ok || !made; $("d_cover").hidden = !S.fmt_cover;
  const n = count(); $("prev").disabled = !made || at <= 0; $("next").disabled = !made || at + stepBy() >= n; $("at").disabled = !made;
}

// ------------------------------------------------------------------ the book
async function sample() { try { const r = await fetch("sample.epub"); take(new File([await r.blob()], "Alice in Wonderland (sample).epub")); } catch (e) { say(T("The sample couldn't be loaded: {0}", e.message), true); } }
async function leaveBook() { await flushEditor(); return !unsaved || !BOOK || !(BOOK.undo) || await confirmBox(T("Start another book"), T("Open another project? Unsaved edits to the current book will be lost."), T("Open")); }
async function take(file, paste) {
  if (!await leaveBook()) return;
  if (file && /\.bookforge$/i.test(file.name)) return openProject(file);
  const ok = await work(T("Reading the source..."), async () => {
    for (const k of OPT.book_keys) S[k] = START_S[k] ?? ""; S.chapter_words ??= ""; YOURS = new Set([...YOURS].filter((k) => !OPT.book_keys.includes(k)));
    const r = file ? await ask("read", file.name, "", JSON.stringify(S), false, await file.arrayBuffer()) : await ask("read", "", paste, JSON.stringify(S), false);
    SRC = { name: file ? file.name : T("Pasted text") }; bookIn(r.book, true); return true;
  }, T("The source couldn't be read"));
  if (ok) { unsaved = false; await preview(true); }
}
async function readAgain() {
  wantRead = false; const ok = await work(T("Reading the source..."), async () => { const r = await eng("reread"); bookIn(r.book); return true; }, T("The source couldn't be read")); if (ok) await preview();
}
/** The book as the engine has it now. */
function bookIn(b, fresh) {
  if (b) BOOK = b; if (fresh) { made = null; at = 0; filesMade = null; for (const u of pics.values()) URL.revokeObjectURL(u); pics.clear(); }
  if (filesMade) { filesMade.old = true; OWN.make.show?.(); }
  if (step === "edit") editorBook(fresh); else draw(!fresh); look();
}
/** A change of the book itself (chapters, text...): the engine does it and tells how the book is now. */
async function change(fn, ...a) {
  try { const r = await eng(fn, ...a); if (r.settings) setMany(r.settings); unsaved = true; bookIn(r.book); changed(); return r; } catch (e) { say(e.message, true); return null; }
}
async function undo(back) { if (step === "edit" && $("text") && !ED.loading && editUndo(back)) return; await flushEditor(); const r = await change("undo", back); if (r) { if (step === "edit") editorReload(); say(T(back ? "Undone." : "Done again.")); } }
async function saveProject() {
  if (!BOOK) return; await flushEditor();
  await work(T("Saving the project..."), async () => { const d = await eng("project_save", [...YOURS]); const n = (S.title || BOOK.title || "My book").replace(/[\\/:*?"<>|]+/g, " ").trim() || "My book"; save(n + ".bookforge", d); unsaved = false; say(T("Project saved: {0}. It opens here and in the app.", n + ".bookforge")); }, T("The project couldn't be saved: {0}."));
}
async function openProject(file, quiet) {
  const ok = await work(T("Reading the source..."), async () => {
    const r = await ask("project_open", await file.arrayBuffer()); S = { ...S, ...r.settings }; YOURS = new Set(r.yours); SRC = { name: file.name }; keepSettings(); wantRead = false; bookIn(r.book, true);
    if (r.missing.length) say(T("This project uses fonts that aren't here: {0}. Add them on Page Design (Add my own fonts), or choose others.", r.missing.join(", ")), true); return true;
  }, T("That project can't be opened: {0}."));
  if (ok) { unsaved = !!quiet; await preview(true); }
}

// ------------------------------------------------------------------ the preview
function changed() { stale = true; if (filesMade) { filesMade.old = true; OWN.make.show?.(); } look(); keepLater(); if (!BOOK) return; clearTimeout(changed.t); if (lastTook < 9) changed.t = setTimeout(() => preview(), 900); else say(T("Changed: press Update preview to see it.")); }
let making = false, more = false;
async function preview(first) {
  if (!BOOK) return; if (making) { more = true; return; }
  making = true; await flushEditor(); clearTimeout(changed.t);
  await work(T("Making the preview..."), async () => {
    await fontsFor(); const t = performance.now(), r = await eng("preview"); lastTook = (performance.now() - t) / 1000;
    for (const u of pics.values()) URL.revokeObjectURL(u); pics.clear(); made = r; stale = false; if (first) at = 0;
    if (!r.count[tab]) choose("print"); say(r.numbers); const warn = r.log.filter((x) => /^WARNING|(was|were) left out/.test(x[0])); $("warned").hidden = !warn.length; $("warned").textContent = "⚠ " + warn.length; $("warned").onclick = () => dialog(T("Log"), warn.map((x) => h("p", {}, x[1].replace(/^WARNING: /, ""))), [["OK", true, true]]); await show(); forgeChanged(); if (first) keepLater();
  }, T("The preview couldn't be made: {0}"));
  making = false; look(); if (more) { more = false; preview(); }
}
const count = () => made ? made.count[tab] : 0;
const stepBy = () => tab === "print" && $("desk").clientWidth > 560 ? 2 : 1;
async function picture(i, which = tab, w) {
  const k = which + i + "/" + (w || ""); if (pics.has(k)) return pics.get(k);
  const u = URL.createObjectURL(new Blob([await ask("picture", which, i, w || (which === "print" ? 900 : 1500))], { type: "image/png" })); pics.set(k, u); return u;
}
let showing = 0;
async function show() {
  if (!made) return;
  const me = ++showing, n = count(), two = stepBy() === 2; at = Math.max(0, Math.min(at, n - 1));
  if (!n) { empty(tab === "cover" ? T("The cover PDF isn't ticked") : T("Nothing to show yet."), tab === "cover" ? T("Tick it under Output formats (Print & Export) to make the cover.") : ""); look(); return; }
  let list = [at];
  if (two) { const l = at % 2 ? at : at - 1; at = Math.max(0, l); list = [l, l + 1]; }        // (page 1 is a right-hand page)
  $("at").value = at + 1; $("at").max = n; $("of").textContent = tab === "print" ? T("of {0} pages", n) : tab === "sheets" ? T("of {0} sides", n) : ""; look();
  let urls; try { urls = await Promise.all(list.map((i) => i >= 0 && i < n ? picture(i) : null)); } catch (e) { return; } if (me !== showing) return;
  $("empty").hidden = true; $("spread").hidden = false;
  const seen = urls.find((u) => u);
  $("spread").replaceChildren(...urls.map((u, k) => h("img" + (u ? "" : ".none"), { src: u || seen, alt: u ? `${tab === "print" ? T("Page") : T("Side")} ${list[k] + 1}` : "", style: { maxHeight: "100%", maxWidth: two ? "50%" : "100%" } })));
}
function turn(by) { if (!made) return; const n = count(); let a = at + by; if (stepBy() === 2 && at === 0 && by > 0) a = 1; at = Math.max(0, Math.min(a, n - 1)); show(); }
function choose(t) { tab = t; at = 0; for (const x of TABS) $("t_" + x).setAttribute("aria-selected", x === t); }
async function quick(t) {
  const fmt = { print: "fmt_pdf", sheets: "fmt_impose", cover: "fmt_cover" }[t], r = await generate(fmt); if (!r) return; const l = r.files.filter((f) => f.kind === fmt);
  for (const f of l) { save(f.name.split("/").pop(), await ask("file", f.name), "application/pdf"); await new Promise((ok) => setTimeout(ok, 500)); }
  say(T("Saved to your downloads: {0}.", l.map((f) => f.name).join(", ")));
}
for (const t of TABS) { $("d_" + t).onclick = () => quick(t); $("t_" + t).onclick = async () => { if (tab === t) return; choose(t); if (made) show(); }; }
$("update").onclick = () => preview(); $("prev").onclick = () => turn(-stepBy()); $("next").onclick = () => turn(stepBy());
$("at").onchange = () => { at = Math.max(0, (+$("at").value || 1) - 1); show(); };
$("showright").onclick = () => document.body.classList.add("seeright"); $("closeright").onclick = () => document.body.classList.remove("seeright");
$("file").onclick = (e) => { e.target.value = ""; };          // (so the same file can be chosen again)
$("file").onchange = (e) => { const f = e.target.files[0]; if (f) take(f); };
for (const t of ["dragover", "dragenter"]) addEventListener(t, (e) => { if (![...e.dataTransfer.types].includes("Files")) return; e.preventDefault(); $("drop")?.classList.add("over"); });
for (const t of ["dragleave", "drop"]) addEventListener(t, (e) => { $("drop")?.classList.remove("over"); if (t === "drop" && e.dataTransfer.files[0] && OPT && !e.defaultPrevented) { e.preventDefault(); take(e.dataTransfer.files[0]); } });
addEventListener("keydown", (e) => {
  const a = document.activeElement, typing = /INPUT|SELECT|TEXTAREA/.test(a.tagName) || a.isContentEditable; if ($("box").open) return;
  if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "s") { e.preventDefault(); saveProject(); return; }
  if (typing) return; if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "z") { e.preventDefault(); if (BOOK) undo(!e.shiftKey); } if (e.key === "ArrowRight") turn(stepBy()); if (e.key === "ArrowLeft") turn(-stepBy());
});
addEventListener("resize", () => { clearTimeout(show.t); show.t = setTimeout(() => { if (made) show(); }, 200); });
addEventListener("beforeunload", (e) => { if (unsaved && BOOK && BOOK.undo) e.preventDefault(); });
