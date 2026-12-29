// The page designer: the app's own designer runs in the engine (web_design.py); here its page and its settings are drawn, and what is clicked, dragged
// or typed goes back to it.
"use strict";
const DE = { s: null, k: 1, drag: null, guides: [], shot: null, turn: Promise.resolve(), two: false, face: "", caret: null, seen: -1 };
const DESIGN_NAMES = { title: "Design the title page...", contents: "Design the contents page..." };

// ------------------------------------------------------------------ on the steps: Automatic / Designed
const designWords = {
  title: ["Designed: printed as you laid it out in the designer. The settings for this page don't apply to it.", "Automatic. Your design is kept: choose Designed to print it.", "Automatic: made from the settings. Designed: lay the page out yourself - text, pictures and lines anywhere, or one picture over the whole page."],
  chapter: ["Designed: the page each chapter starts on is printed with its design from the page designer, with that chapter's words.", "Automatic. Your design is kept: choose Designed to print it.", "Automatic: the chapter headings come from Chapter styling and Title alignment & position. Designed: lay out the page each chapter starts on in the page designer."],
  page_odd: ["Designed: every odd and every even page is printed with its design from the page designer.", "Automatic. Your designs are kept: choose Designed to print them.", "Automatic: the page numbers and running headers come from Page numbers & headers. Designed: lay out the odd and even pages yourself in the page designer."],
};
designWords.contents = ["Designed: printed as you laid it out in the designer. Edit contents and the contents title case still change its entries.", ...designWords.title.slice(1)];
const isDesigned = (k) => !!BOOK && BOOK.designs.includes(k);
OWN.design = (c) => {
  const off = !BOOK || !!BOOK.fixed, open = (k) => (["title", "contents"].includes(k) ? openDesigner(k) : openDesigner("pages", k === "chapter" ? "chapter" : k === "page_even" ? "even" : "odd"));
  const row = (k, name) => {
    const on_ = isDesigned(k), kept_ = !!BOOK && BOOK.design_made.includes(k), w = designWords[k], cont = k === "chapter" && on_ && S.chapter_start === "Continuous";
    const pickIt = async (want) => { if (want && !kept_) { draw(); return open(k); } if (want !== on_) await change("design_use", k, want); };
    const radio = (want, text) => h("label.c", {}, h("input", { type: "radio", name: "ds_" + k, checked: on_ === want, disabled: off, onchange: () => pickIt(want) }), h("span", {}, T(text)));
    return h("div.dsrow", { "data-design": k }, name && h("div.sub", {}, T(name)), h("div.row", {}, radio(false, "Automatic"), radio(true, "Designed"), h("button", { disabled: off, onclick: () => open(k) }, "✎ " + T(DESIGN_NAMES[k] || "Open the page designer..."))),
      h("p.lead", {}, T(cont ? "Designed, but chapters run on in Continuous mode, so they have no title page of their own: their headings are automatic (Chapter styling → Each chapter starts on)." : w[on_ ? 0 : kept_ ? 1 : 2])));
  };
  if (c.own === "design:title,contents") return h("div", {}, row("title", "Title page"), row("contents", "Contents page"));
  return h("div", {}, row("chapter", "Chapter title pages:"), row("page_odd", "Odd and even pages:"),
    h("div.row", {}, h("button", { disabled: off, id: "flowbtn", onclick: () => flowBox() }, T("Book flow...")), h("button", { disabled: off, onclick: () => openDesigner("pages", "single") }, T("Go through the pages..."))));
};

// ------------------------------------------------------------------ the designer
/** One thing done in the designer; the calls go one after the other. */
function de(what, a, answer) {
  return (DE.turn = DE.turn.then(async () => {
    try {
      const r = await eng("design", what, JSON.stringify(a ?? null), ...(answer === undefined ? [] : [answer]));
      if (r.ask) { const yes = await askOver(r.ask); if (!yes) return DE.s; const r2 = await eng("design", what, JSON.stringify(a ?? null), true); return await deIn(r2, what); }
      return await deIn(r, what);
    } catch (e) { $("dmsg") && ($("dmsg").textContent = e.message); console.warn(e); return null; }
  }));
}
/** What the engine says the designer is now. */
async function deIn(r, what) {
  if (r.settings && Object.keys(r.settings).length) setMany(r.settings);
  if (r.closed) { DE.s = null; if (what === "done") { unsaved = true; bookIn(r.book); changed(); } $("box").close_(true); return r; }
  DE.s = r; drawDesigner(); shoot();
  if (r.said?.length) $("dmsg").textContent = r.said.map((x) => T(x)).join(" ");
  if (r.want) setTimeout(() => deWant(r.want), 0); return r;
}
/** A small question over the designer (its own window stays open under it). */
function overBox(title, body, buttons) {
  return new Promise((ok) => {
    const end = (v) => { o.remove(); ok(v); }, o = h("div.over", { role: "dialog", "aria-modal": "true", "aria-label": T(title), onkeydown: (e) => { if (e.key === "Escape") { e.preventDefault(); e.stopPropagation(); end(null); } } }, h("div.overin", {}, h("h2", {}, T(title)), h("div", {}, body), h("div.row.end", {}, buttons.map(([t, v, main]) => h("button" + (main ? ".main" : ""), { onclick: () => end(typeof v === "function" ? v() : v) }, T(t))))));
    $("designer").append(o); (o.querySelector("input,select") || o.querySelector(".main"))?.focus();
  });
}
const askOver = ([title, text]) => overBox(title, h("p", {}, T(text)), [["No", false], ["Yes", true, true]]);
async function deWant(what) {
  if (what === "picture") { const [f] = await pick("image/*"); if (f) await dePut("replace", f); }
  if (what === "copy") { const i = h("input", { type: "number", min: 1, max: DE.s.single.n, value: DE.s.single.page }); const v = await overBox("Copy this page's changes", h("label.f", {}, T("Copy this page's changes to page:"), i), [["Cancel", null], ["OK", () => +i.value, true]]); if (v) de("sp_copy_to", v); }
  if (what === "paragraphs") { const r = await de("paragraphs"), l = r?.got || []; let n = 0; const v = await overBox("Start a new page before a paragraph", [h("p.lead", {}, T("The paragraphs that start on page {0}. Choose one: the print PDF starts a new page before it (the Book Editor shows it too). Choose it again to undo.", DE.s.single.page)), h("div.pars", {}, l.map((x, i) => h("label.c", {}, h("input", { type: "radio", name: "par", checked: !i, onchange: () => { n = i; } }), h("span", {}, (x[2] ? "✓ " : "¶ ") + x[1] + "…"))))], [["Cancel", null], ["Start a new page here", () => n, true]]); if (v !== null && v !== undefined) { await de("page_before", v); unsaved = true; } }
  if (what === "preview") { $("dmsg").textContent = T("Making the preview..."); await preview(); await de("seen"); }
}
const dePut = (kind, f, margins) => (DE.turn = DE.turn.then(async () => { try { await deIn(await ask("design_put", kind, f.name, await f.arrayBuffer(), !!margins), "put"); } catch (e) { $("dmsg").textContent = T(kind === "design" ? "That file can't be used: {0}." : "That picture can't be used: {0}.", e.message); } }));

async function openDesigner(key, tab, page) {
  if (!BOOK || BOOK.fixed) return; await flushEditor(); if (tab === "single" && (stale || !made)) await preview();
  let r; try { r = await eng("design", "open", JSON.stringify({ key, tab, page })); } catch (e) { return say(e.message, true); }
  DE.s = null; DE.seen = -1; DE.two = false; DE.guides = []; DE.turn = Promise.resolve(); if (DE.shot) URL.revokeObjectURL(DE.shot); DE.shot = null;
  const b = (id, text, f, cls) => h("button" + (cls || ""), { id, onclick: f }, T(text)), adds = [];
  if (key === "pages") adds.push(b("da_number", "Add page number", () => de("add_number")));
  adds.push(b("da_text", "Add text", () => de("add_text")), b("da_pic", "Add picture...", async () => { const [f] = await pick("image/*"); if (f) await dePut("add", f); }), b("da_line", "Add line", () => de("add_line")), b("da_box", "Add box", () => de("add_box")));
  if (key === "contents") adds.push(b("da_list", "Add contents list", () => de("add_list")), b("da_entry", "Add one entry...", entryBox));
  const cv = h("div.dcv", { id: "dcv", tabIndex: 0, onpointerdown: down, onpointermove: move, onpointerup: up, onpointercancel: up, ondblclick: () => $("dprops").querySelector("textarea")?.focus(), onkeydown: keysOn });
  const box = h("div", { id: "designer", onkeydown: (e) => { if ((e.ctrlKey || e.metaKey) && !/INPUT|TEXTAREA/.test(document.activeElement.tagName) && "zyd".includes(e.key.toLowerCase())) { e.preventDefault(); const k = e.key.toLowerCase(); de(k === "d" ? "duplicate" : k === "y" || e.shiftKey ? "redo" : "undo"); } } },
    h("p.lead", { id: "dlead" }), key === "pages" && h("div.tabs", { id: "dtabs", role: "tablist" }), h("div.row", { id: "dtools" }, adds, h("span.gap"), b("d_undo", "Undo", () => de("undo")), b("d_redo", "Redo", () => de("redo"))),
    h("div.dmain", {}, h("div.dleft", {}, cv, h("div.row", { id: "dpager" }), h("div.strip", { id: "dstrip" })), h("div.dright", { id: "dprops" })), h("p.warm", { id: "dmsg", role: "status" }),
    h("div.row.dend", {}, h("label.c", {}, h("input", { type: "checkbox", id: "d_use", onchange: (e) => de("use", e.target.checked) }), h("span", { id: "d_uset" })), key === "pages" && b("d_save", "Save design...", async () => { save((S.title || BOOK.title || "My book").replace(/[\\/:*?"<>|]+/g, " ").trim() + ".bfdesign", await ask("design_file")); }),
      key === "pages" && b("d_take", "Use a saved design...", async () => { const [f] = await pick(".bfdesign"); if (!f) return; const m = await askOver(["Use a saved design", "Use the margins saved with the design too? (No: the designs keep this book's margins.)"]); if (m !== null) await dePut("design", f, m); }), h("span.sp"), b("d_cancel", "Cancel", () => de("cancel")), b("d_done", "Done", () => de("done"), ".main")));
  const p = dialog(r.title, box, null, "full"), d = $("box"); d.querySelector(".dhead button").onclick = () => de("cancel"); d.oncancel = (e) => { e.preventDefault(); if (!$("designer")?.querySelector(".over")) { if (DE.s?.sel) de("select", null); else de("cancel"); } };
  await deIn(r); cv.focus({ preventScroll: true }); new ResizeObserver(() => { if (DE.s) { layDesigner(); shoot(); } }).observe(cv); await p; d.oncancel = () => {}; DE.s = null; if (DE.shot) URL.revokeObjectURL(DE.shot); if (step !== "edit") draw(); look();
}
async function entryBox() {
  const l = DE.s.entries; if (!l.length) return askOver(["Add one entry", "The contents has no entries."]); const s = h("select", { size: Math.min(12, Math.max(3, l.length)) }, l.map(([u, lv, t], i) => new Option("\u2003".repeat(lv) + t, u, !i, !i)));
  const v = await overBox("Add one entry", s, [["Cancel", null], ["OK", () => s.value, true]]); if (v) de("add_entry", v);
}

// ------------------------------------------------------------------ drawing it
function drawDesigner() {
  const s = DE.s; if (!s || !$("designer")) return; $("dlead").textContent = s.lead; $("dmsg").textContent = s.msg || ""; $("d_undo").disabled = !s.undo; $("d_redo").disabled = !s.redo; $("d_use").checked = s.use; $("d_uset").textContent = s.use_text;
  if (s.tabs) $("dtabs").replaceChildren(...s.tabs.map(([k, n]) => h("button", { role: "tab", "aria-selected": String(k === s.tab), id: "dt_" + k, onclick: async () => { if (k === "single" && (stale || !made)) await preview().then(() => de("seen")); de("set_tab", k); } }, n)));
  const pg = $("dpager"), g = s.single;
  if (g) {
    pg.replaceChildren(h("button", { "aria-label": T("Previous page"), onclick: () => de("sp_step", -1) }, "‹"), h("input", { type: "number", min: 1, max: g.n || 1, value: g.page, "aria-label": T("Page"), id: "d_page", onchange: (e) => de("sp_go", +e.target.value || 1) }), h("span", {}, g.n ? T("of {0}", g.n) : ""), h("button", { "aria-label": T("Next page"), onclick: () => de("sp_step", 1) }, "›"),
      h("label.c", {}, h("input", { type: "checkbox", checked: DE.two, onchange: (e) => { DE.two = e.target.checked; layDesigner(); shoot(); } }), h("span", {}, T("Two facing pages"))), h("select", { id: "d_filter", "aria-label": T("Show only"), onchange: (e) => de("filter", e.target.value) }, g.filters.map(([v, n]) => new Option(n, v, false, v === g.filter))), h("button", { id: "d_update", onclick: () => de("sp_update") }, T(g.has ? "Update the pages" : "Preview book")));
    $("dstrip").replaceChildren(...g.strip.map((x, i) => h("button.sp_" + (x.b ? ".b" : "") + (x.f ? ".f" : "") + (x.c ? ".ch" : "") + (i + 1 === g.page ? ".on" : "") + (i % 2 ? ".l" : ""), { title: T("Page {0}", i + 1), "aria-label": T("Page {0}", i + 1), onclick: () => de("sp_go", i + 1) }, h("i", {}, x.w ? "▲" : ""), h("b", {}, x.m ? "✎" : ""), h("u", {}, x.c || "")))); $("dstrip").querySelector(".on")?.scrollIntoView({ block: "nearest", inline: "nearest" });
  } else { $("dstrip").replaceChildren(); pg.replaceChildren(...(s.pages > 1 ? [h("button", { disabled: !s.page_i, onclick: () => de("go_page", -1) }, "‹"), h("span", {}, T("Page {0} of {1}", s.page_i + 1, s.pages)), h("button", { disabled: s.page_i >= s.pages - 1, onclick: () => de("go_page", 1) }, "›")] : [])); }
  if (s.panel !== DE.seen) { const e = $("dprops"), top = DE.sel === s.sel && DE.tab === s.tab ? e.scrollTop : 0; DE.seen = s.panel; DE.sel = s.sel; DE.tab = s.tab; e.replaceChildren(...s.props.map(partOf).filter(Boolean)); e.scrollTop = top; } else sameParts(s.props); layDesigner();
}
/** The settings changed by something else than their own box (a drag, a margin): the boxes not being typed in follow. */
function sameParts(l) { for (const x of l) { if (x.v !== undefined) { const e = $("dprops").querySelector(`[data-part="${x.id}"]`); if (e && e !== document.activeElement) { if (e.type === "checkbox") e.checked = x.v; else if (e.type === "color") e.value = x.v || "#000000"; else if (e.type !== "radio" && e.value !== String(x.v)) e.value = x.v; if (e.nextElementSibling?.className === "hexbox") e.nextElementSibling.value = x.v; } } if (x.in) sameParts(x.in); } }
function partOf(x) {
  const send = (v, more) => de("part", { id: x.id, v, ...more }), id = { "data-part": x.id }; let t; const soon = (v, more) => { clearTimeout(t); t = setTimeout(() => send(v, more), 250); };
  switch (x.k) {
    case "head": return h("h2", {}, T(x.t)); case "head2": return h("h2.gap2", {}, T(x.t)); case "hint": return h("p.lead", {}, T(x.t)); case "label": return h("span.lab", {}, T(x.t));
    case "row": { const kids = (x.in || []).map(partOf).filter(Boolean); if (!kids.length) return null; const cells = x.in.some((y) => y.cell && y.cell[1]); return h("div.drow", { role: x.t ? "group" : null, "aria-label": x.t ? T(x.t) : null }, x.t && h("span.lab", {}, T(x.t)), h("div" + (cells ? ".cells" : ".row"), {}, kids)); }
    case "frame": return h("div.row", {}, (x.in || []).map(partOf));
    case "button": return h("button", { ...id, disabled: !!x.off, onmousedown: (e) => { if (/^\{/.test(x.t)) e.preventDefault(); }, onclick: () => { const w = $("dprops").querySelector("textarea"); send(undefined, /^\{/.test(x.t) && w ? { caret: w.selectionStart } : {}).then(() => { const n = $("dprops").querySelector("textarea"); if (/^\{/.test(x.t) && n) n.focus(); }); } }, T(x.t));
    case "checkbutton": return h("label.c", {}, h("input", { ...id, type: "checkbox", checked: !!x.v, onchange: (e) => send(e.target.checked) }), h("span", {}, T(x.t)));
    case "radiobutton": return h("label.c", {}, h("input", { ...id, type: "radio", name: "dr" + x.t.length + x.is, checked: x.v === x.is, onchange: () => send(x.is) }), h("span", {}, T(x.t)));
    case "combobox": return h("select", { ...id, onchange: (e) => send(e.target.value) }, x.list.map((v) => new Option(v, v, false, v === x.v)));
    case "spinbox": return h("input", { ...id, type: "number", value: x.v, min: x.min, max: x.max, step: "any", "data-step": x.step, oninput: (e) => { if (e.target.value !== "") soon(e.target.value); }, onkeydown: (e) => { if (e.key === "ArrowUp" || e.key === "ArrowDown") { e.preventDefault(); const v = Math.min(x.max, Math.max(x.min, (+e.target.value || 0) + (e.key === "ArrowUp" ? 1 : -1) * x.step)); e.target.value = +v.toFixed(4); soon(e.target.value); } } });
    case "entry": return h("input.short", { ...id, type: "text", value: x.v, oninput: (e) => soon(e.target.value) });
    case "words": return h("textarea", { ...id, rows: 3, oninput: (e) => soon(e.target.value, { caret: e.target.selectionStart }) }, x.v);
    case "colour": { const hexed = h("input.hexbox", { type: "text", value: x.v, placeholder: x.list?.length ? T("None") : "#000000", maxLength: 7, "aria-label": T("Colour"), oninput: (e) => { e.target.parentNode.classList.toggle("nocol", !e.target.value); if (/^#?[0-9a-f]{6}$/i.test(e.target.value) || (x.list?.length && !e.target.value)) { if (e.target.value) c.value = "#" + e.target.value.replace("#", ""); soon(e.target.value); } } }), c = h("input", { ...id, type: "color", value: x.v || "#000000", oninput: (e) => { hexed.value = e.target.value.toUpperCase(); e.target.parentNode.classList.remove("nocol"); soon(e.target.value); } }); return h("div.row" + (x.v ? "" : ".nocol"), {}, c, hexed, x.list?.length > 0 && h("button", { onclick: () => { hexed.value = ""; c.parentNode.classList.add("nocol"); send(""); } }, T("None"))); }
  }
  return null;
}
/** Where the page, its boxes, handles and lines are. */
function layDesigner() {
  const s = DE.s, cv = $("dcv"); if (!s || !cv) return; const pad = 20, n = DE.two && s.single?.facing ? 2 : 1, room = [cv.clientWidth - 2 * pad - (n - 1) * 10, cv.clientHeight - 2 * pad]; DE.k = Math.max(.1, Math.min(room[0] / n / s.w, room[1] / s.h)); const w = s.w * DE.k, hh = s.h * DE.k, all = n * w + (n - 1) * 10;
  DE.w = w; DE.h = hh; DE.x = (cv.clientWidth - all) / 2 + (n === 2 && s.single.page % 2 ? w + 10 : 0); DE.y = Math.max(pad, (cv.clientHeight - hh) / 2); const at_ = (e, x, y, a, b) => Object.assign(e.style, { left: x + "px", top: y + "px", width: a + "px", height: b + "px" });
  let page = cv.querySelector(".dpage"); if (!page) { cv.replaceChildren(h("img.dface", { alt: "" }), page = h("img.dpage", { alt: T("The page as it prints") }), h("div.dover", { id: "dover" })); } at_(page, DE.x, DE.y, w, hh); const f = cv.querySelector(".dface"); f.hidden = n === 1; if (n === 2) at_(f, DE.x + (s.single.page % 2 ? -(w + 10) : w + 10), DE.y, w, hh); at_($("dover"), DE.x, DE.y, w, hh); drawOver();
}
const HANDLES = { nw: [0, 0], n: [.5, 0], ne: [1, 0], e: [1, .5], se: [1, 1], s: [.5, 1], sw: [0, 1], w: [0, .5] };
function drawOver() {
  const s = DE.s, w = DE.w, hh = DE.h, NS = "http://www.w3.org/2000/svg"; if (!s) return; const px = (x) => x * w, py = (y) => y * hh; let o = ""; const [a, b, c, d] = s.area, blue = s.key === "pages" ? "#4F7FA8" : "#8FA3B8";
  o += `<rect x="${px(a)}" y="${py(b)}" width="${px(c - a)}" height="${py(d - b)}" fill="none" stroke="${blue}" stroke-dasharray="${s.key === "pages" ? "4 3" : "1 4"}"/>`; const sq = (x, y, col, r = 4) => `<rect x="${x - r}" y="${y - r}" width="${2 * r}" height="${2 * r}" fill="#fff" stroke="${col}"/>`;
  const ed = { left: [a, (b + d) / 2], right: [c, (b + d) / 2], top: [(a + c) / 2, b], bottom: [(a + c) / 2, d] }; for (const e of s.edges) o += sq(px(ed[e][0]), py(ed[e][1]), blue, 3.5); if (s.starts) o += `<text x="${px(a) + 4}" y="${py(b) - 4}" fill="${blue}" font-size="11">${esc(T("Text starts here"))}</text>`;
  for (const i of s.items) { if (i.id === s.sel) continue; o += i.kind === "line" ? `<path d="M${px(i.x)} ${py(i.y)}L${px(i.x + i.w)} ${py(i.y + i.h)}" stroke="#5FB0C8" stroke-dasharray="3 3"/>` : `<rect x="${px(Math.min(i.x, i.x + i.w))}" y="${py(Math.min(i.y, i.y + i.h))}" width="${px(Math.abs(i.w))}" height="${py(Math.abs(i.h))}" fill="none" stroke="#5FB0C8" stroke-dasharray="3 3"/>`; }
  const i = s.items.find((x) => x.id === s.sel); if (i && i.kind === "line") o += `<path d="M${px(i.x)} ${py(i.y)}L${px(i.x + i.w)} ${py(i.y + i.h)}" stroke="#087F75" stroke-width="2"/>` + sq(px(i.x), py(i.y), "#087F75") + sq(px(i.x + i.w), py(i.y + i.h), "#087F75");
  else if (i) { const l = px(Math.min(i.x, i.x + i.w)), t = py(Math.min(i.y, i.y + i.h)), W = px(Math.abs(i.w)), H = py(Math.abs(i.h)); o += `<rect x="${l}" y="${t}" width="${W}" height="${H}" fill="none" stroke="#fff" stroke-width="3"/><rect x="${l}" y="${t}" width="${W}" height="${H}" fill="none" stroke="#087F75" stroke-width="2"/>` + Object.values(HANDLES).map(([x, y]) => sq(l + W * x, t + H * y, "#087F75")).join(""); }
  const done = new Set(); for (const [ax, g, name] of DE.guides) { const k = ax + g.toFixed(4); if (done.has(k)) continue; done.add(k); const words = esc(T(name)), tw = T(name).length * 6.2 + 8; if (ax === "x") { const X = px(g), tx = X > w * .7 ? X - tw - 3 : X + 3; o += `<path d="M${X} -8V${hh + 8}" stroke="#E0337A" stroke-width="1.5" stroke-dasharray="6 3"/><rect x="${tx}" y="3" width="${tw}" height="15" fill="#E0337A"/><text x="${tx + 4}" y="14" fill="#fff" font-size="11">${words}</text>`; } else { const Y = py(g), ty = Y < hh * .15 ? Y + 3 : Y - 18; o += `<path d="M-8 ${Y}H${w + 8}" stroke="#E0337A" stroke-width="1.5" stroke-dasharray="6 3"/><rect x="4" y="${ty}" width="${tw}" height="15" fill="#E0337A"/><text x="8" y="${ty + 11}" fill="#fff" font-size="11">${words}</text>`; } }
  const v = document.createElementNS(NS, "svg"); v.setAttribute("width", w); v.setAttribute("height", hh); v.innerHTML = o; $("dover").replaceChildren(v);
}
/** The page's picture, made by the engine as it prints (the newest one only). */
let shooting = false, shootMore = false;
async function shoot() {
  if (shooting) { shootMore = true; return; } shooting = true;
  try {
    do { shootMore = false; await DE.turn; if (!DE.s || !$("dcv")) break; const px = Math.round(DE.h * Math.min(2, devicePixelRatio || 1)), b = await ask("design_image", px), u = URL.createObjectURL(new Blob([b], { type: "image/png" })), im = $("dcv")?.querySelector(".dpage"); if (!im) { URL.revokeObjectURL(u); break; } im.src = u; if (DE.shot) URL.revokeObjectURL(DE.shot); DE.shot = u;
      if (DE.two && DE.s.single?.facing) { const f = await ask("design_image", px, true), v = URL.createObjectURL(new Blob([f], { type: "image/png" })), fi = $("dcv")?.querySelector(".dface"); if (fi) { fi.src = v; if (DE.face) URL.revokeObjectURL(DE.face); DE.face = v; } } } while (shootMore);
  } catch (e) { if (DE.s && $("dmsg")) $("dmsg").textContent = T("The page couldn't be drawn ({0}).", e.message); } finally { shooting = false; DE.drawn = (DE.drawn || 0) + 1; }
}

// ------------------------------------------------------------------ the mouse (or a finger)
const where = (e) => { const r = $("dcv").getBoundingClientRect(); return [(e.clientX - r.left - DE.x) / DE.w, (e.clientY - r.top - DE.y) / DE.h]; };
const nearSeg = (x, y, a, b, c, d) => { const u = c - a, v = d - b, n = u * u + v * v, t = n ? Math.max(0, Math.min(1, ((x - a) * u + (y - b) * v) / n)) : 0; return Math.hypot(x - a - t * u, y - b - t * v); };
function hit(fx, fy, slack = 7) {
  const s = DE.s, x = fx * DE.w, y = fy * DE.h, it = s.items.find((i) => i.id === s.sel), px = (i) => [i.x * DE.w, i.y * DE.h, (i.x + i.w) * DE.w, (i.y + i.h) * DE.h];
  if (it) { const [a, b, c, d] = px(it), pts = it.kind === "line" ? { start: [a, b], end: [c, d] } : Object.fromEntries(Object.entries(HANDLES).map(([k, [u, v]]) => [k, [Math.min(a, c) + Math.abs(c - a) * u, Math.min(b, d) + Math.abs(d - b) * v]])); for (const [k, [u, v]] of Object.entries(pts)) if (Math.abs(x - u) <= slack && Math.abs(y - v) <= slack) return [it, k]; }
  for (const i of [...s.items].reverse()) { const [a, b, c, d] = px(i); if (i.kind === "line" ? nearSeg(x, y, a, b, c, d) <= slack : x >= Math.min(a, c) - 2 && x <= Math.max(a, c) + 2 && y >= Math.min(b, d) - 2 && y <= Math.max(b, d) + 2) return [i, null]; } return [null, null];
}
function edgeAt(fx, fy, tol = 6) { const s = DE.s, [a, b, c, d] = s.area, x = fx * DE.w, y = fy * DE.h, X = [a * DE.w, c * DE.w], Y = [b * DE.h, d * DE.h]; const inX = x >= X[0] - tol && x <= X[1] + tol, inY = y >= Y[0] - tol && y <= Y[1] + tol; for (const [e, on_] of [["left", inY && Math.abs(x - X[0]) <= tol], ["right", inY && Math.abs(x - X[1]) <= tol], ["top", inX && Math.abs(y - Y[0]) <= tol], ["bottom", inX && Math.abs(y - Y[1]) <= tol]]) if (on_ && s.edges.includes(e)) return e; return null; }
function down(e) {
  if (e.button) return; const s = DE.s; if (!s) return; $("dcv").focus({ preventScroll: true }); const [fx, fy] = where(e), touch = e.pointerType !== "mouse"; if (DE.two && s.single?.facing && (fx < 0 || fx > 1) && fy >= 0 && fy <= 1) return void de("sp_go", s.single.facing);
  const [it, handle] = hit(fx, fy, touch ? 16 : 7); let edge = handle ? null : edgeAt(fx, fy, touch ? 14 : 6); if (edge && it && Math.abs(it.w * it.h) < .25) edge = null; e.preventDefault(); $("dcv").setPointerCapture(e.pointerId);
  if (edge) { DE.drag = { edge, x0: fx, y0: fy, area: [...s.area] }; return; } if ((it?.id ?? null) !== (s.sel ?? null)) { s.sel = it ? it.id : null; drawOver(); de("select", s.sel); } DE.drag = it ? { id: it.id, handle, x0: fx, y0: fy, g: [it.x, it.y, it.w, it.h] } : null;
}
function move(e) {
  const s = DE.s, g = DE.drag; if (!s) return; const [fx, fy] = where(e); if (!g) { const [i, k] = hit(fx, fy), ed = i ? null : edgeAt(fx, fy); $("dcv").style.cursor = k ? { n: "ns-resize", s: "ns-resize", e: "ew-resize", w: "ew-resize", nw: "nwse-resize", se: "nwse-resize", ne: "nesw-resize", sw: "nesw-resize" }[k] || "crosshair" : i ? "move" : ed ? (ed === "left" || ed === "right" ? "ew-resize" : "ns-resize") : ""; return; }
  if (!g.moved && Math.abs((fx - g.x0) * DE.w) + Math.abs((fy - g.y0) * DE.h) < 3) return; g.moved = true;
  if (g.edge) { const i = { left: 0, top: 1, right: 2, bottom: 3 }[g.edge], v = Math.max(0, Math.min(1, i % 2 ? fy : fx)); s.area = [...g.area]; s.area[i] = i < 2 ? Math.min(v, g.area[i + 2] - .1) : Math.max(v, g.area[i - 2] + .1); g.last = [fx, fy]; drawOver(); return; }
  const it = s.items.find((i) => i.id === g.id); if (!it) return; let [x, y, w, hh] = g.g; const dx = fx - g.x0, dy = fy - g.y0, k = g.handle; DE.guides = [];
  if (!k) [x, y] = snapMove(it, x + dx, y + dy, w, hh); else if (k === "start") [x, y, w, hh] = snapEdges(it, x + dx, y + dy, w - dx, hh - dy, "nw"); else if (k === "end") [x, y, w, hh] = snapEdges(it, x, y, w + dx, hh + dy, "se");
  else { if (k.includes("w")) { x += dx; w -= dx; } if (k.includes("e")) w += dx; if (k.includes("n")) { y += dy; hh -= dy; } if (k.includes("s")) hh += dy; [x, y, w, hh] = snapEdges(it, x, y, w, hh, k); const mn = 4 / DE.w; if (w < mn) { if (k.includes("w")) x -= mn - w; w = mn; } if (hh < mn) { if (k.includes("n")) y -= mn - hh; hh = mn; } }
  Object.assign(it, { x, y, w, h: hh }); drawOver();
}
function up() {
  const g = DE.drag; DE.drag = null; DE.guides = []; if (!g || !g.moved || !DE.s) return; if (g.edge) return void de("edge", [g.edge, ...g.last]); const it = DE.s.items.find((i) => i.id === g.id); drawOver(); if (it) de("place", { id: it.id, x: it.x, y: it.y, w: it.w, h: it.h });
}
/** The lines a box snaps to: the page's edges, margins and middle first, then the other boxes. */
function lines(it) {
  const s = DE.s, [mi0, mo0, mt, mb] = s.margins.map((m) => m * 72), [mi, mo] = s.even ? [mo0, mi0] : [mi0, mo0], X = [[0, "Page edge"], [mi / s.w, "Margin"], [.5, "Centre"], [1 - mo / s.w, "Margin"], [1, "Page edge"]], Y = [[0, "Page edge"], [mt / s.h, "Margin"], [.5, "Centre"], [1 - mb / s.h, "Margin"], [1, "Page edge"]];
  for (const o of s.items) if (o.id !== it.id) { for (const v of [o.x, o.x + o.w / 2, o.x + o.w]) X.push([v, "Lined up with another item"]); for (const v of [o.y, o.y + o.h / 2, o.y + o.h]) Y.push([v, "Lined up with another item"]); } return [X, Y];
}
function nearest(pts, l, tol) { let best = null; for (const p of pts) for (const [g, name] of l) { const d = g - p; if (Math.abs(d) <= tol && (!best || Math.abs(d) < Math.abs(best[0]) - 1e-9)) best = [d, g, name]; } return best; }
function snapMove(it, x, y, w, hh) {
  const [X, Y] = lines(it), show_ = (ax, pts, l, px) => { for (const [g, name] of l) if (pts.some((p) => Math.abs(g - p) * px < .6)) DE.guides.push([ax, g, name]); }; let b = nearest([x, x + w / 2, x + w], X, 6 / DE.w); if (b) { x += b[0]; show_("x", [x, x + w / 2, x + w], X, DE.w); } b = nearest([y, y + hh / 2, y + hh], Y, 6 / DE.h); if (b) { y += b[0]; show_("y", [y, y + hh / 2, y + hh], Y, DE.h); } return [x, y];
}
function snapEdges(it, x, y, w, hh, k) {
  const [X, Y] = lines(it), tx = 6 / DE.w, ty = 6 / DE.h; let b; if (k.includes("w")) { if ((b = nearest([x], X, tx))) { x += b[0]; w -= b[0]; DE.guides.push(["x", b[1], b[2]]); } } else if (k.includes("e") && (b = nearest([x + w], X, tx))) { w += b[0]; DE.guides.push(["x", b[1], b[2]]); }
  if (k.includes("n")) { if ((b = nearest([y], Y, ty))) { y += b[0]; hh -= b[0]; DE.guides.push(["y", b[1], b[2]]); } } else if (k.includes("s") && (b = nearest([y + hh], Y, ty))) { hh += b[0]; DE.guides.push(["y", b[1], b[2]]); } return [x, y, w, hh];
}
function keysOn(e) {
  const d = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[e.key]; if (d && DE.s?.sel) { e.preventDefault(); de("nudge", [...d, e.shiftKey ? 10 : 1]); } if ((e.key === "Delete" || e.key === "Backspace") && DE.s?.sel) { e.preventDefault(); de("delete_item"); } if (e.key === "Escape" && DE.s?.sel) { e.preventDefault(); e.stopPropagation(); de("select", null); }
}

// ------------------------------------------------------------------ Book flow: what the last preview found
async function flowBox() {
  if (!BOOK) return; if (stale || !made) await preview(); let prefs = null; try { prefs = localStorage.getItem("bookforge-web-flow"); } catch (e) { /* */ }
  const box = h("div", { id: "flow" }), go_ = (p) => { $("box").close_(null); choose("print"); at = p - 1; show(); document.body.classList.add("seeright"); };
  const draw_ = async (p) => {
    const r = await (p ? ask("flow", p) : ask("flow")); if (!r) return;
    box.replaceChildren(h("p.lead", {}, T("How the book's pages flow, from the last preview: the pages in spreads with the signatures, chapter starts and blank pages, and the checks that point at pages worth a look. Nothing here changes the book.")), h("b", {}, r.numbers || T("Preview the book first: Book flow shows what the last preview found.")), h("p.lead", {}, r.since || T("Preview again after changing a setting: this line says what it did to the pages.")),
      h("div.strip", {}, r.strip.map((x, i) => h("button.sp_" + (x.b ? ".b" : "") + (x.f ? ".f" : "") + (x.c ? ".ch" : "") + (x.e ? ".e" : "") + (i % 2 ? ".l" : ""), { title: T("Page {0}", i + 1), "aria-label": T("Page {0}", i + 1), onclick: () => go_(i + 1) }, h("i", {}, x.w ? "▲" : ""), h("b", {}, ""), h("u", {}, x.c || ""))), Array.from({ length: r.pads || 0 }, () => h("span.sp_.pad", {}))), h("p.lead", {}, T("▮ chapter starts   ░ blank page   ▒ padding the printing sheets add   ▲ a flow check   │ a signature ends")),
      ...(r.checks.length ? r.checks.map((c) => h("div.item" + (c.info ? "" : ".should"), {}, h("i", {}, c.info ? "ⓘ" : "▲"), h("div", {}, h("b", {}, c.name), h("p", {}, c.text)), h("div.btns", {}, c.pages.length > 0 && h("button", { onclick: () => go_(c.pages[0]) }, T("Go to page {0}", c.pages[0])), c.pages.length > 0 && !c.info && isDesigned("page_odd") && h("button", { onclick: () => { $("box").close_(null); openDesigner("pages", "single", c.pages[0]); } }, T("Fix it in Single pages..."))))) : [h("p.lead", {}, T("No flow checks: nothing on the pages needs a look."))]),
      h("details", {}, h("summary", {}, T("Checks and their numbers...")), h("div.checks", {}, r.all.map(([k, n, on_, th, what]) => h("div.row", { "data-check": k }, h("label.c", {}, h("input", { type: "checkbox", checked: on_ }), h("span", {}, n)), th !== null && [h("input.short", { type: "number", min: 1, max: 100, value: th, "aria-label": n }), h("small", {}, what)]))),
        h("button", { onclick: () => { const o = { on: {}, th: {} }; for (const e of box.querySelectorAll("[data-check]")) { o.on[e.dataset.check] = e.querySelector("[type=checkbox]").checked; const n = e.querySelector("[type=number]"); if (n) o.th[e.dataset.check] = Math.max(1, Math.min(100, Math.round(+n.value || 1))); } const j = JSON.stringify(o); try { localStorage.setItem("bookforge-web-flow", j); } catch (e) { /* */ } draw_(j); } }, T("Done"))));
  };
  const p = dialog(T("Book flow"), box, null, "wide"); await draw_(prefs); await p;
}
