// Book Editor: a chapter's (or a front / back page's) text with its formatting and pictures. The engine keeps the text; here it is shown and changed.
"use strict";
const BRK = "\u21b5"; let ED = { cur: null, dirty: false, first: true, loading: false, sel: null, back: [], fwd: [], was: null, burst: false };
const esc = (s) => s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
const textBox = () => $("text");

// ------------------------------------------------------------------ text <-> page
function runHtml(t, f) {
  let a = "", b = ""; const st = [];
  if (f.font) { st.push(`font-family:${cssFont(f.font)}`); showFont(f.font); } if (f.size) st.push(`font-size:${/%$/.test(f.size) ? parseFloat(f.size) / 100 + "em" : +f.size * 1.35 + "px"}`); if (f.color) st.push(`color:${f.color}`);
  if (st.length) { a = `<span class="r"${f.font ? ` data-font="${esc(f.font)}"` : ""}${f.size ? ` data-size="${esc(String(f.size))}"` : ""}${f.color ? ` data-color="${esc(f.color)}"` : ""} style="${esc(st.join(";"))}">`; b = "</span>"; }
  for (const [k, tag] of [["b", "b"], ["i", "i"], ["u", "u"], ["s", "s"], ["sup", "sup"], ["sub", "sub"]]) if (f[k]) { a += `<${tag}>`; b = `</${tag}>` + b; }
  return a + esc(t).split(BRK).join("<br>") + b;
}
function paraNode(p) {
  if (p.st === "image") {
    const e = h("div.p.pic", { contentEditable: "false", "data-st": "image", "data-k": p.k, tabIndex: 0, onclick: () => pictureBox(e), onkeydown: (x) => { if (x.key === "Enter") { x.preventDefault(); pictureBox(e); } if (x.key === "Delete" || x.key === "Backspace") { x.preventDefault(); e.remove(); typed(); } } });
    e.info = p.pic; drawPic(e); attrs(e, p); return e;
  }
  const e = h("p.p", {}); attrs(e, p); e.dataset.st = p.st;
  if (p.st === "scene") { e.contentEditable = "false"; e.dataset.k = p.k ?? ""; e.dataset.text = p.runs.map((r) => r[0]).join(""); e.textContent = e.dataset.text; e.tabIndex = 0; return e; }
  fillPara(e, p.runs); return e;
}
function attrs(e, p) {
  for (const [k, n] of [["al", "al"], ["in", "in"], ["sp", "sp"], ["lb", "lb"], ["de", "de"], ["note", "note"], ["g", "g"]]) if (p[k]) e.dataset[n] = p[k]; if (p.bu !== undefined) e.dataset.bu = p.bu; if (p.pb) e.dataset.pb = "1"; if (p.g === 0) e.dataset.g = "0"; styleOf(e);
}
function styleOf(e) { e.style.textAlign = { left: "left", center: "center", right: "right", justify: "justify" }[e.dataset.al] || ""; e.style.marginLeft = e.dataset.in ? +e.dataset.in * 24 + "px" : e.dataset.de ? (+e.dataset.de + 1) * 22 + "px" : ""; e.style.marginTop = e.dataset.sp ? +e.dataset.sp * 1.33 + "px" : ""; }
async function drawPic(e) {
  const im = h("img", { alt: e.info.name }); e.replaceChildren(im, h("small", {}, T(OPT.pic.types.find((x) => x[0] === e.info.place)?.[1] || "") + (e.info.width ? ` · ${e.info.width}%` : "") + " · " + T("click to change"))); im.style.maxWidth = (e.info.width || 60) + "%";
  let d = null; try { d = await ask("pic_bytes", +e.dataset.k, 420); } catch (x) { /* a picture that can't be shown keeps its name */ } if (d?.byteLength) im.src = URL.createObjectURL(new Blob([d], { type: "image/png" })); else im.replaceWith(h("span.nopic", {}, e.info.label || e.info.name));
}
function runsOf(node) {
  const out = []; const add = (t, f) => { if (t) out.push([t, f]); };
  const walk = (n, f) => {
    if (n.nodeType === 3) { add(n.nodeValue.replace(/\u200b/g, ""), f); return; } if (n.nodeType !== 1) return; const g = { ...f }, tag = n.tagName, s = n.style || {};
    if (tag === "BR") { add(BRK, f); return; } if (tag === "IMG" || tag === "STYLE" || tag === "SCRIPT") return;
    if (tag === "B" || tag === "STRONG" || +s.fontWeight >= 600 || s.fontWeight === "bold") g.b = true; if (s.fontWeight === "normal" || s.fontWeight === "400") delete g.b; if (tag === "I" || tag === "EM" || s.fontStyle === "italic") g.i = true; if (s.fontStyle === "normal") delete g.i;
    const d = s.textDecorationLine || s.textDecoration || ""; if (tag === "U" || d.includes("underline")) g.u = true; if (tag === "S" || tag === "STRIKE" || tag === "DEL" || d.includes("line-through")) g.s = true;
    if (tag === "SUP" || s.verticalAlign === "super") { g.sup = true; delete g.sub; } if (tag === "SUB" || s.verticalAlign === "sub") { g.sub = true; delete g.sup; }
    if (n.dataset?.font) g.font = n.dataset.font; if (n.dataset?.size) g.size = n.dataset.size; if (n.dataset?.color) g.color = n.dataset.color; if (tag === "FONT" && n.color) g.color = hex(n.color);
    n.childNodes.forEach((c) => walk(c, g));
  };
  node.childNodes.forEach((c) => walk(c, {})); while (out.length && out[out.length - 1][0] === BRK && (out.length === 1 || node.lastChild?.nodeName === "BR")) { out.pop(); break; } return out;
}
const hex = (c) => { if (/^#[0-9a-f]{6}$/i.test(c)) return c; const x = document.createElement("canvas").getContext("2d"); x.fillStyle = c; return x.fillStyle; };
function parasOf(box) {
  const out = []; let noteBefore = "";
  for (const e of box.children) {
    const d = e.dataset, p = { st: d.st || "para", runs: [] };
    if (p.st === "image") { p.k = +d.k; p.runs = [["", {}]]; } else if (p.st === "scene") { p.runs = [[d.text || "* * *", {}]]; if (d.k) p.k = +d.k; } else p.runs = runsOf(e);
    if (d.al) p.al = d.al; if (d.in) p.in = +d.in; if (d.sp) p.sp = +d.sp; if (d.lb) p.lb = d.lb; if (d.bu !== undefined) p.bu = d.bu; if (d.de) p.de = +d.de; if (d.pb) p.pb = true; if (d.g !== undefined && p.st === "verse") p.g = +d.g; else if (p.st === "verse") p.g = -1;
    if (d.note && d.note !== noteBefore) p.note = d.note; noteBefore = d.note || ""; out.push(p);
  }
  return out;
}

// ------------------------------------------------------------------ fonts as they look in the book
const shownFonts = new Set(); const cssFont = (n) => /^Times/.test(n) ? "'Times New Roman',Times,serif" : /^Helvetica/.test(n) ? "Helvetica,Arial,sans-serif" : /^Courier/.test(n) ? "'Courier New',Courier,monospace" : `'bf ${n.replace(/['"\\]/g, "")}',serif`;
async function showFont(n) {
  if (!n || shownFonts.has(n) || /\(built-in\)|^Same as/.test(n)) return; shownFonts.add(n);
  for (const [style, d] of [["R", {}], ["I", { style: "italic" }], ["B", { weight: "700" }]]) { try { const b = await ask("font_file", n, style); if (b && b.byteLength) { const f = new FontFace(`bf ${n.replace(/['"\\]/g, "")}`, b, d); document.fonts.add(await f.load()); } } catch (e) { /* shown in another font */ } }
}

// ------------------------------------------------------------------ the step
OWN.editor = () => {
  if (!BOOK) return h("section", {}, h("div.chead", {}, h("h2", {}, T("Import a book to begin editing"))), h("p.lead", {}, T("Its chapters, and the pages BookForge makes for it (title page, contents, THE END...), are edited here.")), h("div.row", {}, h("button.main", { onclick: () => go("src") }, T("Go to Import Book"))));
  if (BOOK.fixed) return h("section", {}, h("p.lead", {}, T("This PDF's pages are printed as they are, so there is no text to edit here. Choose “Rebuild as an editable book” for PDF files on the Import Book step to edit it.")));
  const tb = (id, text, title, f, cls) => h("button.tb" + (cls || ""), { id, title: T(title), "aria-label": T(title), onmousedown: (e) => e.preventDefault(), onclick: f }, text);
  const sel = (id, title, list, f) => h("select.tb", { id, title: T(title), "aria-label": T(title), onchange: (e) => { restore(); f(e.target.value); } }, list);
  return h("div.edgrid", {}, h("div.edlist", {}, h("input", { type: "search", id: "edfind", placeholder: T("Find a page or chapter"), oninput: drawList }), h("div", { id: "edpages" }), h("div.row.small", {}, h("button", { title: T("Add chapter"), onclick: () => chapterDo("add") }, "+"), h("button", { title: T("Delete chapter"), onclick: () => chapterDo("delete") }, "🗑"), h("button", { title: T("Move up"), onclick: () => chapterDo("up") }, "↑"), h("button", { title: T("Move down"), onclick: () => chapterDo("down") }, "↓"))),
    h("div.edmain", {}, h("div.edbar", { id: "edbar" },
      sel("e_style", "Paragraph style", [], (v) => paraSet((e) => setStyle(e, v))), sel("e_font", "Font", [], (v) => spanSet("font", v)), sel("e_size", "Size (points)", ["", 8, 9, 10, 11, 12, 13, 14, 16, 18, 20, 24, 28, 32, 36, 48].map((x) => new Option(x || T("(default)"), x)), (v) => spanSet("size", v)),
      tb("e_b", h("b", {}, "B"), "Bold", () => cmd("bold")), tb("e_i", h("i", {}, "I"), "Italic", () => cmd("italic")), tb("e_u", h("u", {}, "U"), "Underline", () => cmd("underline")), tb("e_s", h("s", {}, "S"), "Strikethrough", () => cmd("strikeThrough")), tb("e_sup", "x²", "Superscript", () => cmd("superscript")), tb("e_sub", "x₂", "Subscript", () => cmd("subscript")),
      h("label.tb.col", { title: T("Colour") }, "A", h("input", { type: "color", id: "e_color", onchange: (e) => { restore(); spanSet("color", e.target.value.toUpperCase()); } })), tb("e_clear", T("Clear"), "Clear character formatting", clearLook), h("span.gap"),
      ...[["left", "⇤", "Left"], ["center", "↔", "Centre"], ["right", "⇥", "Right"], ["justify", "☰", "Justify"], ["", T("Auto"), "Auto"]].map(([v, t, n]) => tb("e_al" + v, t, n, () => paraSet((e) => { if (v) e.dataset.al = v; else delete e.dataset.al; styleOf(e); }))),
      tb("e_out", "−→", "Indent −", () => paraSet((e) => { const n = Math.max(0, +(e.dataset.in || 0) - 1); if (n) e.dataset.in = n; else delete e.dataset.in; styleOf(e); })), tb("e_in", "+→", "Indent +", () => paraSet((e) => { e.dataset.in = Math.min(8, +(e.dataset.in || 0) + 1); styleOf(e); })),
      sel("e_space", "Space above", [0, 6, 12, 18, 24, 36, 48].map((x) => new Option(x ? x + " pt" : T("Space above"), x)), (v) => paraSet((e) => { if (+v) e.dataset.sp = v; else delete e.dataset.sp; styleOf(e); })), h("span.gap"),
      tb("e_pic", "🖼 " + T("Insert picture..."), "Insert picture...", async () => { remember(); const fs = await pick("image/*", true); for (const f of fs) await addPicture(f); }), tb("e_scene", T("Section break"), "Section break", () => addAfter({ st: "scene", runs: [["* * *", {}]] })), tb("e_pb", T("New page before"), "New page before", () => paraSet((e) => { if (e.dataset.pb) delete e.dataset.pb; else e.dataset.pb = "1"; })),
      tb("e_split", T("New chapter here"), "Start a new chapter at this paragraph", splitHere), tb("e_replace", T("Find & replace"), "Find & replace", findBox)),
      h("div.edtitle", { id: "edtitle" }), h("div.edtext", { id: "text", contentEditable: "true", spellcheck: true, role: "textbox", "aria-multiline": "true", "aria-label": T("The text"), oninput: onInput, onkeydown: editKeys, onbeforeinput: (e) => { if (/^history/.test(e.inputType)) { e.preventDefault(); undo(e.inputType === "historyUndo"); } else if (/^format/.test(e.inputType) && !getSelection().isCollapsed) e.preventDefault(); }, onpaste: onPaste, ondrop: onDropped, onkeyup: marks, onmouseup: marks, onblur: remember }), h("p.lead", { id: "edhint" }, T("Changes are kept as you type. Click a picture to change its size, place and look."))));
};
function editorBook(fresh) { if (step !== "edit") return; if (fresh || !$("text")) { ED.cur = null; ED.dirty = false; draw(); enterEditor(); } else drawList(); }
function enterEditor() { if (!$("text")) return; if (!ED.cur) ED.cur = BOOK.chapters.length ? { i: 0 } : { key: "title" }; if (ED.cur.i >= BOOK.chapters.length) ED.cur = { i: Math.max(0, BOOK.chapters.length - 1) }; drawList(); editorReload(); try { document.execCommand("defaultParagraphSeparator", false, "p"); document.execCommand("styleWithCSS", false, false); } catch (e) { /* */ } }
function leaveEditor() { flushEditor(); }
function drawList() {
  const box = $("edpages"); if (!box) return; const q = ($("edfind").value || "").toLowerCase(), c = ED.cur || {}; const item = (on, name, sub, f, off) => name.toLowerCase().includes(q) && h("button.pg" + (on ? ".on" : "") + (off ? ".off" : ""), { onclick: f }, h("span", {}, name), sub && h("small", {}, sub));
  const sec = (at_) => BOOK.sections.filter((x) => x.at === at_).map((x) => item(c.key === x.key, T(x.name), x.edited ? T("changed") : "", () => openIn({ key: x.key })));
  box.replaceChildren(...[h("h3", {}, T("Front pages")), ...sec("front"), h("h3", {}, T("Chapters")), ...BOOK.chapters.map((x, i) => item(c.i === i, x.name || T("(no title)"), x.words.toLocaleString(), () => openIn({ i }), !x.include)), h("h3", {}, T("Back pages")), ...sec("back")].filter(Boolean));
  box.querySelector(".on")?.scrollIntoView({ block: "nearest" });
}
async function openIn(cur) { if (cur.key === "contents") return editContents(); await flushEditor(); ED.cur = cur; drawList(); await editorReload(); }
function editSection(key) { if (key === "contents") return editContents(); ED.cur = { key }; if (step === "edit") { drawList(); editorReload(); } else go("edit"); }
async function editorReload() {
  if (!$("text") || !ED.cur) return; ED.loading = true; const cur = ED.cur; let d; try { d = await eng("edit_get", cur); } catch (e) { ED.loading = false; return say(e.message, true); } if (cur !== ED.cur || !$("text")) return;
  const box = $("text"); box.replaceChildren(...d.paras.map(paraNode)); keepOne(); ED.dirty = false; ED.first = true; ED.loading = false; box.scrollTop = 0; ED.sel = null; ED.back = []; ED.fwd = [];
  const sec = cur.key && OPT.sections[cur.key], names = Object.fromEntries([...OPT.styles, ...OPT.matter_styles]), keys = sec ? sec.styles : OPT.styles.map((x) => x[0]).filter((x) => x !== "image" && x !== "scene");
  $("e_style").replaceChildren(...keys.filter((k) => k !== "scene" && k !== "image").map((k) => new Option(T(names[k]), k))); $("e_font").replaceChildren(new Option(T("(default font)"), "")); const tmp = h("select"); fill(tmp, "", "font", {}); $("e_font").append(...tmp.children); $("e_font").value = "";
  $("e_pic").disabled = !!(sec && !sec.pictures); $("e_scene").disabled = !!(sec && !sec.styles.includes("scene")); $("e_split").disabled = !!sec;
  const title = (d.title !== null || cur.i !== undefined) && h("input", { type: "text", id: "chtitle", value: d.title || "", placeholder: T(cur.i !== undefined ? "Chapter title" : "Heading"), "aria-label": T("Chapter title"), oninput: typed });
  $("edtitle").replaceChildren(...[title, d.label && h("small", {}, d.label), sec && d.edited && h("button", { onclick: async () => { ED.dirty = false; await change("edit_auto", cur.key); editorReload(); } }, T("Back to automatic"))].filter(Boolean));
  box.style.fontFamily = cssFont(S.font_family); showFont(S.font_family); box.classList.toggle("rtl", /^(ar|he|fa|ur|yi|pa-Arab)/.test(BOOK.language)); settle(); marks(); look();
}
function keepOne() { const b = textBox(); for (const n of [...b.childNodes]) if (n.nodeType === 3 && n.nodeValue.trim()) { const p = h("p.p", { "data-st": "para" }); n.replaceWith(p); p.append(n); } else if (n.nodeType === 3 || n.nodeName === "BR") n.remove(); else if (!n.dataset.st) { const p = h("p.p", { "data-st": "para" }); p.append(...n.childNodes); n.replaceWith(p); } if (!b.children.length) b.append(paraNode({ st: ED.cur?.key ? OPT.sections[ED.cur.key].styles[0] : "para", runs: [] })); }
function typed() { if (ED.loading) return; if (!ED.burst && ED.was) { ED.back.push(ED.was); if (ED.back.length > 200) ED.back.shift(); ED.burst = true; } ED.fwd = []; clearTimeout(ED.s); ED.s = setTimeout(settle, 700); keepSoon(); look(); }
function keepSoon() { ED.dirty = true; unsaved = true; clearTimeout(ED.t); ED.t = setTimeout(flushEditor, 1200); }
function onInput(e) {
  if (e.inputType === "insertParagraph") { const p = paraAt(); if (p) { delete p.dataset.note; delete p.dataset.pb; delete p.dataset.lb; if (["head", "subtitle"].includes(p.dataset.st) && !p.textContent.trim()) p.dataset.st = "para"; } }
  keepOne(); typed();
}
let flushing = Promise.resolve();
function flushEditor() {
  clearTimeout(ED.t); if (!ED.dirty || !$("text") || !ED.cur || !BOOK) return flushing; ED.dirty = false; const d = { paras: parasOf($("text")), title: $("chtitle") ? $("chtitle").value : null }, cur = ED.cur, first = ED.first; ED.first = false;
  return (flushing = (async () => { try { const r = await eng("edit_set", cur, d, first); if (r.settings && Object.keys(r.settings).length) setMany(r.settings); BOOK = r.book; drawList(); look(); changed(); } catch (e) { say(e.message, true); } })());
}
async function chapterDo(what) {
  const i = ED.cur?.i; await flushEditor(); if (what === "add") { await change("chapters", "add", { i: i ?? BOOK.chapters.length - 1 }); ED.cur = { i: (i ?? BOOK.chapters.length - 2) + 1 }; }
  else if (i === undefined) return say(T("Choose a chapter in the list first."));
  else if (what === "delete") { if (!await confirmBox(T("Delete chapter"), T("Delete “{0}” and all its text from this book?\n\n(Your source file is not changed.)", BOOK.chapters[i].name), T("Delete chapter"))) return; await change("chapters", "delete", { list: [i] }); ED.cur = { i: Math.max(0, i - 1) }; }
  else { const to = i + (what === "up" ? -1 : 1); if (to < 0 || to >= BOOK.chapters.length) return; await change("chapters", "move", { i, to }); ED.cur = { i: to }; }
  drawList(); editorReload();
}
async function splitHere() { const p = paraAt(); if (!p || ED.cur?.i === undefined) return say(T("Click the paragraph the new chapter starts with first.")); const n = [...textBox().children].indexOf(p); ED.dirty = true; await flushEditor(); const at_ = blockIndex(n); const i = ED.cur.i; await change("chapters", "split", { i, at: at_ }); ED.cur = { i: i + 1 }; drawList(); editorReload(); }
/** The engine's block number of a paragraph (the lines of one poem are one block, empty paragraphs are none). */
function blockIndex(n) { const l = parasOf(textBox()); let k = -1, g = null; for (let i = 0; i <= n; i++) { const p = l[i], empty = !["image", "scene"].includes(p.st) && !p.runs.map((r) => r[0]).join("").replaceAll(BRK, "").trim(); if (p.st === "verse" && g !== null && p.g === g) continue; g = p.st === "verse" ? p.g : null; if (!empty) k++; } return Math.max(0, k); }

// ------------------------------------------------------------------ formatting
function remember() { const s = getSelection(); if (s.rangeCount && textBox()?.contains(s.anchorNode)) ED.sel = s.getRangeAt(0).cloneRange(); }
function restore() { const b = textBox(); b.focus({ preventScroll: true }); if (ED.sel) { const s = getSelection(); s.removeAllRanges(); s.addRange(ED.sel); } }
function paraAt() { const s = getSelection(); let n = s.rangeCount ? s.getRangeAt(0).startContainer : null; if (n === textBox()) n = textBox().children[s.getRangeAt(0).startOffset] || textBox().lastElementChild; while (n && n.parentNode !== textBox()) n = n.parentNode; return n; }
function parasIn() { const s = getSelection(); if (!s.rangeCount || !textBox().contains(s.anchorNode)) restore(); const r = getSelection().rangeCount ? getSelection().getRangeAt(0) : null; const l = r ? [...textBox().children].filter((e) => r.intersectsNode(e)) : []; return l.length ? l : [paraAt()].filter(Boolean); }
function paraSet(f) { const l = parasIn(); if (!l.length) return say(T("Click in a paragraph first.")); settle(); l.forEach(f); typed(); settle(); marks(); }
let poem = -10; function setStyle(e, v) { if (["image", "scene"].includes(e.dataset.st)) return; e.dataset.st = v; if (v === "item") { e.dataset.bu ??= "\u2022"; } else { delete e.dataset.bu; delete e.dataset.de; } if (v === "verse") { const b = e.previousElementSibling; e.dataset.g = b && b.dataset.st === "verse" && b.dataset.g !== undefined ? b.dataset.g : --poem; } else delete e.dataset.g; if (v !== "anote") delete e.dataset.lb; styleOf(e); }
const TAGS = { bold: "b", italic: "i", underline: "u", strikeThrough: "s", superscript: "sup", subscript: "sub" };
function cmd(name) {
  if (!textBox().contains(getSelection().anchorNode)) restore(); const s = getSelection(), k = TAGS[name]; if (!s.rangeCount) return;
  if (s.isCollapsed) { document.execCommand(name); marks(); return; }          // (nothing selected: what is typed next)
  let all = true, any = false; pieces((f, t) => { if (t.trim()) { any = true; if (!f[k]) all = false; } }); const on = !(any && all);
  format((f) => { if (on) { f[k] = true; if (k === "sup") delete f.sub; if (k === "sub") delete f.sup; } else delete f[k]; });
}
/** A font, size or colour for the selected words (or the whole paragraph when nothing is selected). */
function spanSet(kind, v) { if (kind === "font" && v) showFont(v); format((f) => { if (v) f[kind] = String(v); else delete f[kind]; }); }
function clearLook() { format((f) => { for (const k of Object.keys(f)) delete f[k]; }); }
/** How many letters of a paragraph come before a place in it (a line break counts as one). */
function lettersTo(p, node, off) { const r = document.createRange(); r.setStart(p, 0); r.setEnd(node, off); const w = document.createElement("div"); w.append(r.cloneContents()); let n = 0; const go_ = (x) => { if (x.nodeType === 3) n += x.nodeValue.replace(/\u200b/g, "").length; else if (x.nodeName === "BR") n++; else x.childNodes.forEach(go_); }; go_(w); return n; }
/** The place in a paragraph after so many letters. */
function placeAt(p, n) {
  let hit = null; const go_ = (x) => { for (const c of [...x.childNodes]) { if (hit) return; if (c.nodeType === 3) { if (n <= c.nodeValue.length) { hit = [c, n]; return; } n -= c.nodeValue.length; } else if (c.nodeName === "BR") { if (n === 0) { hit = [x, [...x.childNodes].indexOf(c)]; return; } n--; } else go_(c); } }; go_(p); return hit || [p, p.childNodes.length];
}
/** The selected part of each paragraph: [paragraph, from, to] in letters. */
function chosen() {
  if (!textBox().contains(getSelection().anchorNode)) restore(); const s = getSelection(); if (!s.rangeCount) return []; const r = s.getRangeAt(0), one = s.isCollapsed ? paraAt() : null;
  return (one ? [one] : [...textBox().children].filter((e) => r.intersectsNode(e))).filter((e) => !["image", "scene"].includes(e.dataset.st)).map((e) => { const len = runsOf(e).reduce((n, x) => n + x[0].length, 0); return [e, one || !e.contains(r.startContainer) ? 0 : lettersTo(e, r.startContainer, r.startOffset), one || !e.contains(r.endContainer) ? len : Math.min(len, lettersTo(e, r.endContainer, r.endOffset))]; });
}
function pieces(f) { for (const [e, a, b] of chosen()) { let n = 0; for (const [t, g] of runsOf(e)) { const x = Math.max(0, a - n), y = Math.min(t.length, b - n); if (y > x) f(g, t.slice(x, y)); n += t.length; } } }
/** Change the look of the selected words; the same words stay selected. */
function format(f) {
  const l = chosen(); if (!l.length) return; settle(); const r = getSelection().getRangeAt(0), caret = getSelection().isCollapsed ? lettersTo(l[0][0], r.startContainer, r.startOffset) : null;
  for (const [e, a, b] of l) {
    const out = []; let n = 0; const put = (t, g) => { const k = out[out.length - 1]; if (!t) return; if (k && same(k[1], g)) k[0] += t; else out.push([t, g]); };
    for (const [t, g] of runsOf(e)) { const x = Math.min(t.length, Math.max(0, a - n)), y = Math.max(x, Math.min(t.length, b - n)), h_ = { ...g }; if (y > x) f(h_); put(t.slice(0, x), g); put(t.slice(x, y), h_); put(t.slice(y), g); n += t.length; }
    fillPara(e, out);
  }
  const g = document.createRange(), z = l[l.length - 1]; if (caret !== null) { g.setStart(...placeAt(l[0][0], caret)); g.collapse(true); } else { g.setStart(...placeAt(l[0][0], l[0][1])); g.setEnd(...placeAt(z[0], z[2])); }
  textBox().focus({ preventScroll: true }); const s = getSelection(); s.removeAllRanges(); s.addRange(g); remember(); typed(); settle(); marks();
}
const same = (a, b) => { const k = Object.keys(a), m = Object.keys(b); return k.length === m.length && k.every((x) => a[x] === b[x]); };
function fillPara(e, runs) { e.innerHTML = runs.map(([t, f]) => runHtml(t, f)).join("") || "<br>"; if (/<br>$/.test(e.innerHTML) && runs.length) e.innerHTML += "<br>"; }

// ------------------------------------------------------------------ undo while editing: a burst of typing or one change is one step
function held() { const s = getSelection(), box = textBox(); let at_ = null; const p = s.rangeCount && box.contains(s.anchorNode) ? paraAt() : null; if (p) at_ = [[...box.children].indexOf(p), p.dataset.st === "image" ? 0 : lettersTo(p, s.getRangeAt(0).startContainer, s.getRangeAt(0).startOffset)]; return { paras: parasOf(box).map((x, i) => (x.st === "image" ? { ...x, pic: { ...box.children[i].info } } : x)), title: $("chtitle") ? $("chtitle").value : null, at: at_ }; }
function settle() { clearTimeout(ED.s); if (!textBox() || ED.loading) return; ED.burst = false; ED.was = held(); }
function editUndo(back) {
  const a = back ? ED.back : ED.fwd, b = back ? ED.fwd : ED.back; if (!a.length) return false; b.push(held()); const x = a.pop(), box = textBox(), top = box.scrollTop; box.replaceChildren(...x.paras.map(paraNode)); keepOne(); if ($("chtitle") && x.title !== null) $("chtitle").value = x.title; box.scrollTop = top;
  const p = x.at && box.children[x.at[0]]; if (p && document.activeElement !== $("chtitle")) { box.focus({ preventScroll: true }); if (p.dataset.st !== "image") { const g = document.createRange(); g.setStart(...placeAt(p, x.at[1])); const s = getSelection(); s.removeAllRanges(); s.addRange(g); } }
  settle(); keepSoon(); marks(); look(); return true;
}
function editKeys(e) {
  if (!(e.ctrlKey || e.metaKey) || e.altKey) return; const k = e.key.toLowerCase(); const c = { b: "bold", i: "italic", u: "underline" }[k];
  if (c) { e.preventDefault(); cmd(c); } else if (k === "z" || k === "y") { e.preventDefault(); undo(k === "z" && !e.shiftKey); }
}
function marks() {
  const p = paraAt(); if (!p || !$("e_style")) return; const d = p.dataset; if ([...$("e_style").options].some((x) => x.value === d.st)) $("e_style").value = d.st; $("e_space").value = [0, 6, 12, 18, 24, 36, 48].includes(+(d.sp || 0)) ? d.sp || 0 : 0;
  let n = getSelection().anchorNode; n = n && (n.nodeType === 1 ? n : n.parentElement); const f = (k) => n?.closest(`#text [data-${k}]`)?.dataset[k] || ""; $("e_font").value = f("font"); $("e_size").value = f("size");
  for (const [id, c] of [["e_b", "bold"], ["e_i", "italic"], ["e_u", "underline"], ["e_s", "strikeThrough"], ["e_sup", "superscript"], ["e_sub", "subscript"]]) { let on_ = false; try { on_ = document.queryCommandState(c); } catch (e) { /* */ } $(id).classList.toggle("on", on_); }
  for (const a of ["left", "center", "right", "justify", ""]) $("e_al" + a).classList.toggle("on", (d.al || "") === a); $("e_pb").classList.toggle("on", !!d.pb);
}
function addAfter(p) { if (!textBox().contains(getSelection().anchorNode)) restore(); const at_ = paraAt() || textBox().lastElementChild, e = paraNode(p); at_.after(e); if (!e.nextElementSibling) e.after(paraNode({ st: "para", runs: [] })); typed(); return e; }
async function addPicture(file) { try { const r = await ask("pic_add", file.name, await file.arrayBuffer()); const e = addAfter({ st: "image", k: r.k, pic: r.pic, runs: [] }); e.scrollIntoView({ block: "nearest" }); const s = getSelection(), g = document.createRange(); g.setStart(e.nextElementSibling, 0); s.removeAllRanges(); s.addRange(g); remember(); } catch (e) { say(T("That picture can't be used: {0}.", e.message), true); } }
function onDropped(e) { const fs = [...(e.dataTransfer?.files || [])].filter((f) => /^image\//.test(f.type)); if (!fs.length) return; e.preventDefault(); e.stopPropagation(); const r = document.caretRangeFromPoint?.(e.clientX, e.clientY); if (r) { const s = getSelection(); s.removeAllRanges(); s.addRange(r); remember(); } (async () => { for (const f of fs) await addPicture(f); })(); }
function onPaste(e) {
  const f = [...e.clipboardData.files].filter((x) => /^image\//.test(x.type)); if (f.length && !e.clipboardData.types.includes("text/html")) { e.preventDefault(); (async () => { for (const x of f) await addPicture(x); })(); return; }
  e.preventDefault(); const html = e.clipboardData.getData("text/html"), text = e.clipboardData.getData("text/plain"); let ps = [];
  if (html) { const d = new DOMParser().parseFromString(html, "text/html"); const blocks = [...d.body.querySelectorAll("p,h1,h2,h3,h4,h5,h6,li,blockquote,div,td")].filter((x) => !x.querySelector("p,h1,h2,h3,h4,h5,h6,li,blockquote,div,td") && x.textContent.trim()); if (blocks.length > 1) ps = blocks.map((b) => ({ st: /^H/.test(b.tagName) ? "head" : b.tagName === "LI" ? "item" : b.tagName === "BLOCKQUOTE" ? "quote" : "para", bu: b.tagName === "LI" ? "\u2022" : undefined, runs: squash(runsOf(b)) })); }
  if (!ps.length) { const l = text.replace(/\r/g, "").split(/\n\s*\n|\n/).filter((x) => x.trim()); if (l.length < 2) { document.execCommand("insertText", false, text.replace(/\s*\n\s*/g, " ")); typed(); return; } ps = l.map((x) => ({ st: "para", runs: [[x.trim(), {}]] })); }
  let at_ = paraAt() || textBox().lastElementChild; for (const p of ps) { const n = paraNode(p); at_.after(n); at_ = n; } typed();
}
const squash = (r) => r.map(([t, f]) => [t.replace(/[ \t\n\r]+/g, " "), f]);

// ------------------------------------------------------------------ Find & replace
async function findBox() {
  await flushEditor(); const a = h("input", { type: "text", id: "fr_find" }), b = h("input", { type: "text", id: "fr_new" }), c = h("input", { type: "checkbox" }), w = h("input", { type: "checkbox" }), out = h("div.hits", {});
  const q = (more) => ({ find: a.value, case: c.checked, word: w.checked, ...more });
  const look_ = async () => { if (!a.value) return; const r = await eng("find", q()); out.replaceChildren(h("p", {}, T("Found {0} time(s).", r.n)), ...r.list.map((x) => h("button.hit", { onclick: async () => { $("box").close_(null); await openIn({ i: x.i }); const p = [...textBox().children].find((e) => e.textContent.includes(x.before.slice(-12) + x.hit)); p?.scrollIntoView({ block: "center" }); p?.classList.add("flash"); } }, h("b", {}, BOOK.chapters[x.i].name + ": "), x.before, h("mark", {}, x.hit), x.after))); };
  a.onkeydown = (e) => { if (e.key === "Enter") look_(); };
  const swap = async (only) => { if (!a.value) return; const r = await change("find", q({ replace: b.value, only })); if (r) { out.replaceChildren(h("p", {}, T("Replaced {0} time(s).", r.n))); editorReload(); } };
  dialog(T("Find & replace"), [h("label.f", {}, T("Find"), a), h("label.f", {}, T("Replace with"), b), h("label.c", {}, c, T("Match capitals")), h("label.c", {}, w, T("Whole words only")), h("div.row", {}, h("button.main", { onclick: look_ }, T("Find")), h("button", { onclick: () => swap(ED.cur?.i ?? 0), disabled: ED.cur?.i === undefined }, T("Replace in this chapter")), h("button", { onclick: () => swap(null) }, T("Replace in the whole book"))), out], null, "wide"); a.focus();
}

// ------------------------------------------------------------------ the Picture window
const ABOUT = { "": "Where it stands in the text, on lines of its own.", beside: "The text goes on beside it. On a page without room for it, the text runs on and the picture waits for the next page.", shape: "As beside it, but the words follow the picture's own outline. For a picture with a see-through or white background, or with an oval edge (Edges and looks).", half: "The top or the bottom half of a page, with the text on the other half.", page: "Alone on a page, inside the margins.", full: "Alone on a page, to the edges. The edges may be trimmed; home printers leave a thin white border.",
  spread: "Half on a left-hand page, half on the right-hand page facing it. The text runs on until the next left-hand page.", opening: "Across the top of the chapter's first page, to the edges, with the chapter's title below it.", facing: "On the left-hand page facing the chapter's first page.", tail: "Below the chapter's last line. It gets a little smaller when that keeps it on the page.", ornament: "Small, on a line of its own, like a section break.", frame: "Round the text of every page, behind it. Use a picture that is empty in the middle, or one of BookForge's own frames below.",
  behind: "On the page this place in the text is printed on, under its words. The text doesn't move.", front: "On the page this place in the text is printed on, over its words. The text doesn't move, so make sure the picture covers nothing." };
const STARTS = { opening: { fade: "bottom", fade_len: 45 }, behind: { pale: 70 } }, SIZED = ["", "page", "beside", "shape", "tail", "ornament"], ALIGNED = ["", "page", "half", "tail", "ornament"], AUTOW = { beside: 40, shape: 40, tail: 35, ornament: 20 };
async function pictureBox(e) {
  const P = OPT.pic, info = e.info; let place = info.place, k = +e.dataset.k; const L = { ...P.standard, ...info.look }, sec = !!ED.cur?.key; let width = info.width, align = info.align;
  const sample = h("img.sample", { alt: "" }), about = h("p.lead", {}), form = h("div", {}), size_ = h("small", {}); let t;
  const send = async () => { const r = await ask("pic_set", k, JSON.stringify({ place, width, align, look: L })); k = r.k; e.info = r.pic; e.dataset.k = k; return r; };
  const redraw = () => { clearTimeout(t); t = setTimeout(async () => { try { await send(); sample.src = URL.createObjectURL(new Blob([await eng("pic_sample", k, 420)], { type: "image/png" })); } catch (x) { say(x.message, true); } }, 250); };
  const num = (key, label, unit, st) => { const [lo, hi] = P.limits[key]; return h("label.f", {}, T(label), h("div.in", {}, h("input", { type: "number", min: lo, max: hi, step: st || 1, value: L[key], onchange: (x) => { L[key] = Math.min(hi, Math.max(lo, +x.target.value || 0)); redraw(); } }), h("span.u", {}, T(unit || "")))); };
  const sl = (key, label, list) => h("label.f", {}, T(label), h("select", { onchange: (x) => { L[key] = x.target.value; fields(); redraw(); } }, list.map(([v, n]) => new Option(T(n), v, false, v === L[key])))), ck = (key, label) => h("label.c", {}, h("input", { type: "checkbox", checked: !!L[key], onchange: (x) => { L[key] = x.target.checked; redraw(); } }), h("span", {}, T(label))), col = (key, label) => h("label.f", {}, T(label), h("input", { type: "color", value: L[key], onchange: (x) => { L[key] = x.target.value.toUpperCase(); redraw(); } }));
  const kinds = h("div.kinds", { role: "radiogroup" });
  function fields() {
    about.textContent = T(ABOUT[place]); kinds.replaceChildren(...P.types.filter(([v]) => !sec || P.section_types.includes(v)).map(([v, n]) => h("button.kind" + (v === place ? ".on" : ""), { role: "radio", "aria-checked": String(v === place), onclick: () => { for (const [a, b] of Object.entries(STARTS[place] || {})) if (L[a] === b) L[a] = P.standard[a]; place = v; if (!P.effects.some((x) => L[x])) Object.assign(L, STARTS[v] || {}); fields(); redraw(); } }, drawing(v), h("span", {}, T(n)))));
    const own = { half: [sl("at", "Place it", [["top", "Top of the page"], ["bottom", "Bottom of the page"]]), ck("edge", "Distance from the page's edges")], facing: [ck("edge", "Distance from the page's edges")], beside: [sl("side", "Side", SIDES_), num("gap", "Space to the text", "pt")], shape: [sl("side", "Side", SIDES_), num("gap", "Space to the text", "pt")], spread: [num("fold", "Room at the fold", "in on each page", .05)], opening: [num("height", "Height", "% of the page", 2)], behind: xyw(), front: xyw(), ornament: [ck("every", "Use it for every section break in the book")], frame: [sl("art", "Frame", P.frames), num("inset", "Distance from the page's edges", "in", .05), sl("scope", "Pages", [["book", "The whole book"], ["chapter", "This chapter"]])] }[place] || [];
    const wbox = h("input", { type: "number", min: 5, max: 100, step: 5, value: width || AUTOW[place] || 60, disabled: !width, onchange: (x) => { width = Math.min(100, Math.max(5, +x.target.value || 60)); redraw(); } });
    form.replaceChildren(...own, ...(SIZED.includes(place) ? [h("div.f", {}, h("span.lab", {}, T("Width")), h("label.c", {}, h("input", { type: "checkbox", checked: !width, onchange: (x) => { width = x.target.checked ? 0 : +wbox.value; wbox.disabled = !width; redraw(); } }), h("span", {}, T("Automatic"))), h("div.in", {}, wbox, h("span.u", {}, T("% of the text width"))))] : []), ...(ALIGNED.includes(place) ? [h("label.f", {}, T("Alignment"), h("select", { onchange: (x) => { align = x.target.value; redraw(); } }, P.aligns.map(([v, n]) => new Option(T(n), v, false, v === (align || "center")))))] : []),
      h("h3", {}, T("Edges and looks")), sl("fade", "Fade out", P.fades), ...(L.fade ? [num("fade_len", "Length of the fade", "% of its height", 5)] : []), num("soft", "Soft edges", "%"), num("corner", "Rounded corners", "%"), ck("oval", "Oval"), sl("line", "Line round it", [["", "No line"], ["thin", "Thin line"], ["medium", "Medium line"], ["thick", "Thick line"]]), ...(L.line ? [col("line_color", "Colour of the line")] : []), num("pale", "Paler", "%", 5), ck("bw", "Black and white"), ck("clear", "White becomes paper"),
      ...(P.words_on.includes(place) ? [h("h3", {}, T("Words on the picture")), h("label.f", {}, T("Words"), h("textarea", { value: L.words, oninput: (x) => { L.words = x.target.value; redraw(); } })), sl("words_at", "Place it", [["top", "Top"], ["middle", "Middle"], ["bottom", "Bottom"]]), num("words_size", "Size (pt)", "pt"), col("words_color", "Colour"), sl("words_back", "Behind the words", [["", "Nothing"], ["dark", "A dark band"], ["light", "A light band"]])] : []));
  }
  const SIDES_ = [["left", "Left"], ["right", "Right"], ["outside", "Outside edge"], ["inside", "At the fold"]], xyw = () => [num("x", "From the left", "% of the page"), num("y", "From the top", "% of the page"), num("w", "Width", "% of the page")];
  size_.textContent = `${info.name} · ${info.size[0]} × ${info.size[1]} ${T("pixels")}`; fields(); redraw();
  const was = { k: e.dataset.k, info: e.info };
  const v = await dialog(T("Picture"), h("div.picgrid", {}, h("div", {}, kinds, about, form), h("div.side", {}, sample, size_, h("button", { onclick: async () => { const [f] = await pick("image/*"); if (!f) return; const r = await ask("pic_replace", k, f.name, await f.arrayBuffer()); k = r.k; redraw(); } }, T("Replace picture...")), h("p.lead", {}, T("The exact page is in the preview after OK.")))), [[T("Remove picture"), "gone"], [T("Cancel"), false], ["OK", true, true]], "wide");
  clearTimeout(t); if (v === "gone") { e.remove(); keepOne(); typed(); } else if (v) { await send(); drawPic(e); typed(); } else { e.dataset.k = was.k; e.info = was.info; }
}
/** A small drawing of a way to place a picture (the app's own drawings, as SVG). */
function drawing(kind) {
  const ln = (y0, y1 = .92, a = 0, b = 1, x = 0) => { let s = ""; for (let i = 0; i <= 8; i++) { const y = y0 + .82 * i / 8; if (y > y1 + 1e-6) break; s += `<path d="M${x + 5 + 26 * a} ${1 + 48 * y}h${26 * (b - a)}"/>`; } return s; }, bx = (a, b, c, d, x = 0, w = 36) => `<rect class="i" x="${x + w * a}" y="${1 + 48 * b}" width="${w * (c - a)}" height="${48 * (d - b)}"/>`, two = kind === "spread" || kind === "facing";
  const pg = (x) => `<rect class="g" x="${x}" y="1" width="36" height="48"/>`, ti = (y, x = 0) => `<path class="t" d="M${x + 11} ${1 + 48 * y}h14"/>`;
  const B = { "": ln(.1, .25) + bx(.22, .34, .78, .62) + ln(.7), beside: ln(.1, .25) + ln(.3, .6, 0, .45) + bx(.52, .3, .86, .6) + ln(.7), shape: ln(.1, .25) + [.52, .42, .38, .42, .52].map((b, i) => ln(.3 + .075 * i, .32 + .075 * i, 0, b)).join("") + `<ellipse class="i" cx="24" cy="23" rx="7.5" ry="8.4"/>` + ln(.7), half: bx(.03, .02, .97, .5) + ln(.6), page: bx(.16, .2, .84, .8), full: bx(.03, .02, .97, .98), spread: bx(.02, .02, .98, .98, 0, 72) + `<path class="g" d="M36 1v48"/>`, opening: bx(.02, .01, .98, .42) + ti(.5) + ln(.62), facing: bx(.05, .03, .95, .97) + ti(.18, 36) + ln(.3, .92, 0, 1, 36), tail: ln(.1, .55) + bx(.36, .66, .64, .82), ornament: ln(.1, .4) + bx(.42, .48, .58, .56) + ln(.66), frame: `<rect class="f" x="2.5" y="3.4" width="31" height="43.2"/>` + ln(.2, .84, .08, .92), behind: bx(.18, .28, .82, .72) + ln(.1), front: ln(.1) + bx(.4, .42, .92, .8) }[kind];
  const s = h("span.dr", {}); s.innerHTML = `<svg viewBox="-1 0 ${two ? 74 : 38} 50" aria-hidden="true">${pg(0)}${two ? pg(36) : ""}${B}</svg>`; return s;
}
