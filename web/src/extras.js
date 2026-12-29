// The chapter list, Edit contents, Forgemaster, what is kept in this browser, the languages.
"use strict";

// ------------------------------------------------------------------ Chapters & Contents
let picked = new Set(), lastPick = 0;
OWN.chapters = () => {
  if (!BOOK) return h("p.lead", {}, T("No chapters yet - pick a source on the Import Book step.")); if (BOOK.fixed) return h("p.lead", {}, T("This PDF's pages are printed as they are, so BookForge adds nothing to them."));
  picked = new Set([...picked].filter((i) => i < BOOK.chapters.length)); if (!picked.size && BOOK.chapters.length) picked.add(0);
  const list = h("div.chlist", { role: "listbox", "aria-multiselectable": "true", id: "chs" }), info = h("div.chinfo", {}), one = () => picked.size === 1 ? [...picked][0] : -1, parts = BOOK.chapters.some((c) => c.level === 0);
  const paint = () => {
    list.replaceChildren(...BOOK.chapters.map((c, i) => { const r = h("div.ch" + (picked.has(i) ? ".on" : "") + (c.include ? "" : ".off") + (c.level === 0 ? ".part" : parts ? ".in" : ""), { role: "option", "aria-selected": String(picked.has(i)), draggable: true, tabIndex: picked.has(i) ? 0 : -1,
      onclick: (e) => { if (e.target.type === "checkbox") return; if (e.shiftKey) { for (let k = Math.min(i, lastPick); k <= Math.max(i, lastPick); k++) picked.add(k); } else if (e.ctrlKey || e.metaKey) { picked.has(i) ? picked.delete(i) : picked.add(i); lastPick = i; } else { picked = new Set([i]); lastPick = i; } paint(); list.querySelectorAll(".ch")[i].focus(); },
      ondblclick: () => rename(i), onkeydown: (e) => keys(e, i), ondragstart: (e) => { e.dataTransfer.setData("text/bf", i); }, ondragover: (e) => { if ([...e.dataTransfer.types].includes("text/bf")) { e.preventDefault(); r.classList.add("over"); } }, ondragleave: () => r.classList.remove("over"), ondrop: (e) => { e.preventDefault(); const from = +e.dataTransfer.getData("text/bf"); if (from !== i) move(from, i); } },
      h("input", { type: "checkbox", checked: c.include, "aria-label": T("Print this chapter"), onchange: (e) => act("include", { list: picked.has(i) ? [...picked] : [i], on: e.target.checked }) }), h("span", {}, c.name || T("(no title)")), c.level === 0 && h("em", {}, T("Part")), h("i", {}, c.words.toLocaleString())); return r; }));
    const i = one(); info.replaceChildren(h("h3", {}, T("Selected chapter"))); if (i >= 0) { const c = BOOK.chapters[i], p = h("p", {}, "..."); info.append(h("b", {}, c.name || T("(no title)")), p); eng("chapters", "start", { i }).then((x) => { p.textContent = x || T("(no text)"); }).catch(() => {}); } else info.append(h("p", {}, T("{0} chapters chosen", picked.size)));
    for (const b of tools.children) if (b.dataset.one) b.disabled = one() < 0 || (b.dataset.one === "m" && one() === 0);
  };
  const act = (what, a) => change("chapters", what, a), move = (i, to) => { if (to < 0 || to >= BOOK.chapters.length) return; picked = new Set([to]); lastPick = to; act("move", { i, to }); };
  const rename = async (i) => { const c = BOOK.chapters[i], a = h("input", { type: "text", value: c.title, id: "newname" }), b = h("input", { type: "text", value: c.label }); setTimeout(() => { a.focus(); a.select(); }, 50); a.onkeydown = (e) => { if (e.key === "Enter") $("box").close_(true); }; if (await dialog(T("Rename"), [h("label.f", {}, T("Chapter title"), a), h("label.f", {}, T("Line above the title (for example “Chapter 1”)"), b)], [[T("Cancel"), false], ["OK", true, true]])) act("rename", { i, title: a.value, label: b.value }); };
  const keys = (e, i) => { const k = e.key; if (k === " ") act("include", { list: [...picked], on: !BOOK.chapters[i].include }); else if (k === "F2" || k === "Enter") rename(i); else if (e.altKey && k === "ArrowUp") move(i, i - 1); else if (e.altKey && k === "ArrowDown") move(i, i + 1); else if (k === "ArrowDown" || k === "ArrowUp") { const n = Math.min(BOOK.chapters.length - 1, Math.max(0, i + (k === "ArrowDown" ? 1 : -1))); picked = new Set([n]); lastPick = n; paint(); list.children[n].focus(); } else return; e.preventDefault(); };
  const b = (text, f, o) => h("button", { onclick: f, "data-one": o }, T(text));
  const tools = h("div.row", {}, b("Rename", () => rename(one()), "1"), b("Skip / include", () => act("include", { list: [...picked], on: !BOOK.chapters[[...picked][0]].include })), b("Move up", () => move(one(), one() - 1), "1"), b("Move down", () => move(one(), one() + 1), "1"), b("Merge into previous", () => { const i = one(); picked = new Set([i - 1]); act("merge", { i }); }, "m"), b("Part / chapter", () => act("level", { i: one(), part: BOOK.chapters[one()].level !== 0 }), "1"), b("Edit the text", () => { ED.cur = { i: one() }; go("edit"); }, "1"));
  paint(); return h("div", {}, h("p.lead", {}, T("Click the tick to leave a chapter out. Double-click a title to rename it. Drag a chapter to move it.")), list, tools, info, h("p.lead", {}, T("Wrong split? Select the chapter that shouldn't exist and click “Merge into previous”. Missing chapters? Change “How chapters are marked in your text” under Chapter detection.")));
};

async function editContents() {
  await flushEditor(); let r; try { r = await eng("contents"); } catch (e) { return say(e.message, true); } let rows = r.rows, sel = 0; const list = h("div.toc", { id: "tocrows" });
  const paint = () => list.replaceChildren(h("div.tr.th", {}, h("span", {}, T("Show")), h("span", {}, T("Entry on the contents page")), h("span", {}, T("Page"))), ...rows.map((x, i) => h("div.tr" + (i === sel ? ".on" : "") + (x.show ? "" : ".off") + (x.level >= 1 ? ".in" : ""), { onclick: () => { if (sel !== i) { sel = i; list.querySelectorAll(".tr:not(.th)").forEach((e, k) => e.classList.toggle("on", k === i)); } } }, h("input", { type: "checkbox", checked: x.show, "aria-label": T("Show"), onchange: (e) => { x.show = e.target.checked; paint(); } }),
    h("input", { type: "text", value: x.title || x.auto || "", "aria-label": T("Entry"), onchange: (e) => { const v = e.target.value.replace(/\s+/g, " ").trim(); x.title = x.custom ? v || x.title : v && v !== x.auto ? v : null; x.markup = null; paint(); } }), h("input", { type: "text", value: x.page, placeholder: x.now || T("auto"), "aria-label": T("Page number"), onchange: (e) => { x.page = e.target.value.trim(); } }))));
  const move = (d) => { const to = sel + d; if (to < 0 || to >= rows.length) return; [rows[sel], rows[to]] = [rows[to], rows[sel]]; sel = to; paint(); }; paint();
  const v = await dialog(T("Edit contents"), [h("p.lead", {}, T("Type an entry's words or its own page number. An empty page number is worked out from the finished layout each time the book is made.")), h("div.row", {}, h("button", { onclick: () => { rows.splice(sel + 1, 0, { custom: true, uid: null, auto: "", title: T("new entry"), page: "", show: true, level: rows[sel]?.level || 0, auto_level: 0, markup: null, space: 0 }); sel++; paint(); } }, T("Add entry...")), h("button", { onclick: () => move(-1) }, T("Move up")), h("button", { onclick: () => move(1) }, T("Move down")), h("button", { onclick: () => { rows[sel].level = rows[sel].level >= 1 ? 0 : 1; paint(); } }, T("Indent / outdent")), h("button", { onclick: () => { const x = rows[sel]; if (x.custom) rows.splice(sel, 1); else x.show = false; sel = Math.max(0, Math.min(sel, rows.length - 1)); paint(); } }, T("Remove entry"))), list], [[T("Undo all changes"), "auto"], [T("Cancel"), false], ["OK", true, true]], "wide");
  if (v === "auto") await change("contents", "[]"); else if (v) await change("contents", rows.map((x) => { const y = { ...x }; delete y.now; return y; }));
}

// ------------------------------------------------------------------ Forgemaster
let forgeOpen = false;
const LEVELS = { must: ["●", "Must fix"], should: ["▲", "Should fix"], could: ["◆", "Could improve"], note: ["ⓘ", "Note"] };
async function openForge() {
  await flushEditor(); if (!BOOK) return; let seen = false; try { seen = !!localStorage.getItem("bookforge-web-forge"); } catch (e) { /* */ }
  if (!seen) { const ok = await dialog(T("Before you use Forgemaster"), ["Forgemaster checks your whole book against BookForge's own rules: the source, the book's details and structure, the chapters, the page design, the pictures, and the printing and binding setup. It lists what it finds, from things that would print wrong to small polish, and says why each matters.",
    "It never changes the words of your book, or anything you made yourself: your page designs and single-page changes, Edit contents, and the changes made in the Book Editor.", "Settings you change yourself are locked: Forgemaster leaves them as you set them and only gives advice about them.", "Its fixes follow general rules, so they can change your book in ways you didn't expect. Look at the preview before you print. Every change is listed in its report, and Undo puts the settings back as they were."].map((x) => h("p", {}, T(x))), [[T("Cancel"), false], [T("Open Forgemaster..."), true, true]]); if (!ok) return; try { localStorage.setItem("bookforge-web-forge", "1"); } catch (e) { /* */ } }
  if (stale || !made) await preview(); const box = h("div", { id: "forge" }, h("p", {}, T("Check now..."))); forgeOpen = true; const p = dialog(T("Forgemaster"), box, null, "wide"); drawForge(await forgeAsk()); await p; forgeOpen = false;
}
const forgeAsk = async (what, a) => { try { const r = await eng("forge", [...YOURS], what || "", JSON.stringify(a ?? null)); if (r.book) BOOK = r.book; if (r.settings && Object.keys(r.settings).length) setMany(r.settings); return r; } catch (e) { say(e.message, true); return null; } };
async function forgeChanged() { if (forgeOpen && !forgeRun) drawForge(await forgeAsk()); }
let forgeRun = false;
function drawForge(r, report) {
  const box = $("forge"); if (!box || !r) return; const n = r.items.filter((x) => x.level !== "note" && x.fixable).length;
  const act = async (what, a) => { forgeRun = true; const q = await forgeAsk(what, a); if (q?.reread) await readAgain(); if (q && (what === "fix" || what === "undo")) { unsaved = true; await preview(); } forgeRun = false; drawForge(await forgeAsk(), q?.made); look(); };
  const go_ = (x) => { $("box").close_(null); const k = x.keys[0]; if (x.pages.length) { choose("print"); at = Math.max(0, x.pages[0] - 1); show(); document.body.classList.add("seeright"); } if (k) { const st = STEPS.find((s) => s.cards.some((c) => (c.f || []).some((f) => f[0] === k))); if (st) { const n_ = st.cards.findIndex((c) => (c.f || []).some((f) => f[0] === k)); opened[st.id + n_] = true; go(st.id); setTimeout(() => { const e = document.querySelector(`[data-key="${k}"]`); e?.scrollIntoView({ block: "center" }); e?.classList.add("flash"); }, 60); } } else if (!x.pages.length) go(x.step); };
  box.replaceChildren(h("p.lead", {}, T("Checks the whole book with BookForge's own rules and fixes what it finds. It changes settings only; the words of your book are never changed.")),
    h("div.row", {}, h("button.main", { id: "forgerun", disabled: !n, onclick: runForge }, T("Run Forgemaster")), r.can_undo && h("button", { onclick: () => act("undo") }, T("Undo the last run")), h("button", { id: "forgefinish", onclick: finishBox }, T("Finish my book...")), h("button", { id: "forgefit", onclick: fitBox }, T("Make it fit...")), h("button", { onclick: listBox }, T("Print checklist...")), r.ignored > 0 && h("button", { onclick: () => act("unignore") }, T("Check the {0} left as they are again", r.ignored)), h("span.lead", {}, r.items.length ? T("{0} thing(s) found, {1} it can fix.", r.items.length, n) : T("Nothing found: the book looks ready."))),
    ...(report && report.length ? [h("div.report", {}, h("b", {}, T("{0} change(s) made.", report.length)), h("ul", {}, report.map(([a, b, c]) => h("li", {}, T(a) + (b || c ? ": " + (b ? T(b) + " → " : "") + T(c) : ""))))) ] : []),
    ...STEPS.flatMap((s) => { const l = r.items.filter((x) => x.step === s.id); return l.length ? [h("h3", {}, T(s.name)), ...l.map((x) => h("div.item." + x.level, {}, h("i", {}, LEVELS[x.level][0]), h("div", {}, h("b", {}, T(LEVELS[x.level][1]) + ": " + T(x.what)), h("p", {}, T(x.why) + " " + (x.sets ? T("Fix:") + " " + x.sets.map(([a, b, c]) => `${T(a)}: ${T(b)} → ${T(c)}`).join("; ") : x.fix ? T("Fix:") + " " + T(x.fix) : T(x.advice || "")) + (x.risk.length ? " " + T("This fix may also make something else need a look: {0}", x.risk.map((y) => T(y)).join(" ")) : "")), x.locked.length > 0 && h("p.warm", {}, T("Locked: you set {0}.", x.locked.map((y) => T(y)).join(", ")))),
      h("div.btns", {}, x.fixable && h("button.main", { onclick: () => act("fix", [x.id]) }, T("Fix")), !x.fixable && x.locked.length > 0 && h("button", { onclick: () => { for (const k of x.locked_keys) YOURS.delete(k); act("", null).then(() => act("fix", [x.id])); } }, T("Unlock and fix")), x.id === "spelling" ? h("button", { onclick: spellBox }, T("Spelling...")) : (x.keys.length > 0 || x.pages.length > 0) && h("button", { onclick: () => go_(x) }, T("Go there")), h("button", { onclick: () => act("ignore", x.id) }, T("Leave as it is")))))] : []; }));
}
const backTo = () => h("button", { onclick: async () => drawForge(await forgeAsk()) }, "← " + T("Back"));
/** Finish my book: four questions, then the recommended settings and a run. */
async function finishBox() {
  const box = $("forge"); let a = null; const draw_ = async () => {
    const r = await eng("forge_finish", [...YOURS], JSON.stringify(a)); a = r.answers; const q = (k, text) => h("label.f", {}, T(text), h("select", { "data-q": k, onchange: (e) => { a[k] = e.target.value; draw_(); } }, r[k].map(([v, n]) => new Option(T(n), v, false, v === a[k]))));
    box.replaceChildren(backTo(), h("p.lead", {}, T("Four questions: Forgemaster sets the recommended settings for the answers (not the ones you set yourself), then runs.")), q("kind", "What kind of book is it?"), q("bind", "How will you bind it?"), q("printer", "How will you print it?"), q("paper", "What paper will you print on?"),
      h("div.report", {}, h("b", {}, T("Forgemaster will change:")), r.changes.length ? h("ul", {}, r.changes.map((c) => h("li", {}, `${c[0]}: ${c[1]} → ${c[2]}`))) : h("p", {}, T("Nothing: the settings are already the recommended ones.")), r.locked.length > 0 && [h("b", {}, T("Kept as you set them:")), h("p", {}, r.locked.join(", "))], h("p", {}, T("Then it runs: it fixes what it finds, previews the book and checks it again."))),
      h("div.row", {}, h("button.main", { id: "forgego", onclick: async () => { forgeRun = true; const g = await forgeAsk("finish", a); if (g?.reread) await readAgain(); unsaved = true; await preview(); await runForge(true, g?.made || []); } }, T("Finish my book"))));
  }; await draw_();
}
/** Make it fit: the least change that reaches a number of pages, no blank pages... */
async function fitBox() {
  const box = $("forge"), GOALS = [["pages_max", "{n} pages or fewer"], ["no_blanks", "No blank pages on the last sheet"], ["sigs_max", "At most {n} signatures"], ["spine_min", "Spine at least {n} in"]], g = h("select", { id: "fitgoal" }, GOALS.map(([k, n]) => new Option(T(n).replace("{n}", "N"), k))), n = h("input.short", { type: "number", id: "fitn", min: 0, max: 5000, step: "any", value: Math.max(1, (made?.count.print || 100) - 8), "aria-label": "N" }), out = h("div.report", { id: "fitout" }, h("p", {}, T("Choose a goal and click Find the settings."))); let got = null;
  const use = h("button.main", { id: "fituse", disabled: true, onclick: async () => { forgeRun = true; const r = await forgeAsk("fit", got.changes); unsaved = true; await preview(); forgeRun = false; drawForge(await forgeAsk(), r?.made); } }, T("Use these settings")), find = h("button", { id: "fitfind", onclick: () => work(T("Making a preview of the book as it is now..."), async () => { find.disabled = use.disabled = true; try { got = await eng("forge_fit", [...YOURS], g.value, +n.value || 0); out.replaceChildren(...got.lines.map((x) => h("p", {}, x))); use.disabled = !Object.keys(got.changes).length; say(""); } finally { find.disabled = false; } }) }, T("Find the settings"));
  box.replaceChildren(backTo(), h("p.lead", {}, T("Forgemaster tries small changes (at most 8, each a real preview of a copy of the book) and keeps the least change that reaches the goal. The book isn't changed until you click Use these settings.")), h("div.row", {}, g, h("span", {}, "N ="), n, find, use), out);
}
async function listBox() { const l = await eng("checklist"), box = $("forge"); box.replaceChildren(backTo(), h("p.lead", {}, T("How to print, fold and bind this book, from its own settings.")), ...l.map((x) => h("label.c", {}, h("input", { type: "checkbox" }), h("span", {}, x))), h("div.row", {}, h("button", { onclick: () => save("Print checklist.txt", l.map((x) => "☐  " + x).join("\n") + "\n", "text/plain") }, T("Save as text...")))); }
/** The bookbinding terms, explained. */
async function helpBox() {
  if (!OPT) return; const l = await ask("terms"), q = h("input", { type: "search", id: "helpq", placeholder: T("Search help"), oninput: () => draw_() }), out = h("div.terms", {}), draw_ = () => { const w = q.value.toLowerCase(); out.replaceChildren(...l.filter((x) => x.join(" ").toLowerCase().includes(w)).map((x) => h("details", { open: !!w && w.length > 2 }, h("summary", {}, h("b", {}, x[0]), " ", h("span", {}, x[1])), h("p", {}, x[2]), h("p.lead", {}, x[3])))); if (!out.children.length) out.append(h("p.lead", {}, T("No help found."))); }; draw_(); await dialog(T("Bookbinding terms"), [q, out], null, "wide");
}
async function runForge(asked, before) {
  if (asked !== true && !await sure($("forge"), T("Fix everything Forgemaster can fix, preview the book and check it again (up to three times)? Settings you set yourself are left as they are."))) return drawForge(await forgeAsk());
  forgeRun = true; const applied = {}, all = [...(before || [])]; let r = null; for (let k = 0; k < 3; k++) { $("forge")?.replaceChildren(h("p", {}, T("Round {0}: fixing...", k + 1))); r = await forgeAsk("round", { first: k === 0 && asked !== true, applied }); if (!r || !r.changed) break; Object.assign(applied, r.settings); all.push(...r.made); if (r.reread) await readAgain(); unsaved = true; await preview(); }
  forgeRun = false; if (!forgeOpen) return; drawForge(await forgeAsk(), all); look();
}
const sure = (box, text) => new Promise((ok) => box.replaceChildren(h("p", {}, text), h("div.row", {}, h("button", { onclick: () => ok(false) }, T("Cancel")), h("button.main", { id: "forgeyes", onclick: () => ok(true) }, T("Run Forgemaster")))));
async function spellBox() {
  const box = $("forge"), r = await eng("spelling"); const back = h("button", { onclick: async () => drawForge(await forgeAsk()) }, "← " + T("Back")); if (r.no) return box.replaceChildren(back, h("p", {}, T("The spelling check knows English books only.")));
  box.replaceChildren(back, h("p.lead", {}, T("Words that aren't in the word list. Names and invented words are fine: press “It's right” and the word isn't listed again. Nothing is changed by itself.")), ...r.words.map((w) => h("div.item", {}, h("i", {}, w.count), h("div", {}, h("b", {}, w.word), h("p", {}, w.where.map((x) => x[2]).slice(0, 2).join("  /  "))), h("div.btns", {}, h("button", { onclick: async (e) => { e.target.closest(".item").remove(); await forgeAsk("words", [w.word]); } }, T("It's right")), h("button", { onclick: async () => { $("box").close_(null); await openWord(w); } }, T("Go there"))))));
}
async function openWord(w) { const i = Math.max(0, w.where[0][0] - 1); ED.cur = { i }; if (step !== "edit") go("edit"); else { drawList(); } await editorReload(); const p = [...$("text").children].find((e) => new RegExp(`(^|\\W)${w.word.replace(/[^\w']/g, ".")}(\\W|$)`).test(e.textContent)); p?.scrollIntoView({ block: "center" }); p?.classList.add("flash"); }

// ------------------------------------------------------------------ kept in this browser: the last book, your fonts
const DB = () => new Promise((ok, no) => { const r = indexedDB.open("bookforge", 1); r.onupgradeneeded = () => { r.result.createObjectStore("last"); r.result.createObjectStore("fonts"); }; r.onsuccess = () => ok(r.result); r.onerror = () => no(r.error); });
const db = async (store, f, mode = "readonly") => { const d = await DB(); try { return await new Promise((ok, no) => { const t = d.transaction(store, mode), q = f(t.objectStore(store)); t.oncomplete = () => ok(q && q.result); t.onerror = () => no(t.error); }); } finally { d.close(); } };
let LAST = null;
async function offerLast() { try { LAST = await db("last", (s) => s.get("book")); } catch (e) { LAST = null; } if (LAST && !BOOK && step === "src") { $("again_")?.replaceChildren(); $("drop")?.after(h("div.last", { id: "golast" }, h("div", {}, h("b", {}, T("Go on with “{0}”", LAST.name)), h("small", {}, T("Kept in this browser {0}", new Date(LAST.when).toLocaleString()))), h("button.main", { onclick: () => openProject(new File([LAST.data], LAST.name + ".bookforge"), true) }, T("Open")), h("button", { onclick: async (e) => { e.target.closest(".last").remove(); LAST = null; try { await db("last", (s) => s.clear(), "readwrite"); } catch (x) { /* */ } } }, T("Forget it")))); } }
/** The open book is kept in this browser a moment after a change, so closing the tab by mistake loses nothing. */
function keepLater() { clearTimeout(keepLater.t); keepLater.t = setTimeout(async () => { if (!BOOK || BOOK.fixed) return; if (busy) return keepLater(); try { const data = await eng("project_save", [...YOURS]); if (data.byteLength < 150e6) await db("last", (s) => s.put({ name: S.title || BOOK.title || "My book", when: Date.now(), data }, "book"), "readwrite"); } catch (e) { /* (private window, or no room) */ } }, 6000); }
function keepFont(name, data) { db("fonts", (s) => s.put(data, name), "readwrite").catch(() => {}); }
async function keptFonts() { try { const names = await db("fonts", (s) => s.getAllKeys()); for (const n of names || []) { const d = await db("fonts", (s) => s.get(n)); if (d) OPT.fonts = await ask("put", "font", n, d); } } catch (e) { /* (none kept) */ } }

// ------------------------------------------------------------------ languages
async function setLanguage(code, quiet) {
  try { LANG = code; const file = code === "en" || HAVE.has(code) ? "" : await loadWords(code); TR = await ask("language", code, file); HAVE.add(code); try { localStorage.setItem("bookforge-web-lang", code); } catch (e) { /* */ } document.documentElement.lang = code; document.documentElement.dir = OPT.languages.find((x) => x[0] === code)?.[2] ? "rtl" : "ltr"; frameWords(); } catch (e) { LANG = "en"; TR = {}; if (!quiet) say(e.message, true); }
  if (!quiet) { await flushEditor(); toolbar(); draw(); if (step === "edit") enterEditor(); if (made) { show(); const f = await ask("flow"); if (f.numbers) say(f.numbers); } else if (!BOOK) empty(T("Choose your book file"), T("Its pages show here, exactly as they will print.")); }
}
const loadWords = async (code) => { const r = await fetch(`more/lang-${code}.json`, { cache: "no-cache" }); if (!r.ok) throw new Error("That language couldn't be loaded."); return await r.text(); }, HAVE = new Set();
function languageBox() { const l = OPT.languages || [["en", "English"]]; return h("select", { id: "lang", "aria-label": T("Language:"), title: T("Language:"), onchange: (e) => setLanguage(e.target.value) }, l.map(([c, n]) => new Option(n, c, false, c === LANG))); }
async function firstLanguage() {
  let c = null; try { c = localStorage.getItem("bookforge-web-lang"); } catch (e) { /* */ }
  if (!c) { const all = (OPT.languages || []).map((x) => x[0]); for (const n of navigator.languages || []) { c = all.find((x) => x.toLowerCase() === n.toLowerCase()) || all.find((x) => x.split("-")[0] === n.toLowerCase().split("-")[0]); if (c) break; } } if (c && c !== "en") await setLanguage(c, true);
}
/** The words of the page's frame (index.html). */
function frameWords() {
  const w = (id, text, title) => { const e = $(id); if (text) e.textContent = text; if (title) { e.title = title; } }, a = (id, text) => $(id).setAttribute("aria-label", text);
  w("t_print", T("Book pages")); w("t_sheets", T("Printing sheets")); w("t_cover", T("Cover")); w("update", T("Update preview")); w("showright", T("Preview")); w("d_print", T("Print PDF")); w("d_sheets", T("Sheets PDF")); w("d_cover", T("Cover PDF"));
  a("closeright", T("Close")); a("prev", T("Previous page")); a("next", T("Next page")); a("at", T("Page"));
}
/** Letters the built-in fonts don't have (Arabic, Chinese...): a font for them is loaded when the book needs one. */
let MORE = null;
async function fontsFor() {
  try {
    for (let n = 0; n < 4; n++) {
      const l = await eng("scripts"); if (!l.length) return; MORE ??= await (await fetch("more/fonts.json", { cache: "no-cache" })).json(); say(T("Loading a font for this book's letters..."));
      for (const g of l) for (const f of MORE[g] || []) { const r = await fetch("more/" + f); if (!r.ok) throw new Error(f); await ask("script_font", g, f, await r.arrayBuffer()); }
    }
  } catch (e) { console.warn(e); }
}
