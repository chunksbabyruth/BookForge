// Opens the finished site in a real Chrome and makes books with it, as a visitor would.
//   node web/test_site.mjs SITE_FOLDER_OR_ADDRESS [book files...]      (Node 22 or newer; CHROME = the browser's path, SHOTS = a folder for pictures)
import { spawn } from "node:child_process"; import fs from "node:fs"; import http from "node:http"; import os from "node:os"; import path from "node:path";
const [where, ...books] = process.argv.slice(2), tmp = fs.mkdtempSync(path.join(os.tmpdir(), "bfweb-")), down = path.join(tmp, "down"); fs.mkdirSync(down);
const sleep = (t) => new Promise((r) => setTimeout(r, t)); let bad = 0, asked = 0;
const check = (ok, what, got) => { console.log((ok ? "PASS  " : "FAIL  ") + what + (ok ? "" : "   got " + JSON.stringify(got)?.slice(0, 600))); if (!ok) bad++; };
let url = where;
if (!/^https?:/.test(where)) {
  const types = { ".html": "text/html", ".css": "text/css", ".js": "text/javascript", ".mjs": "text/javascript", ".json": "application/json", ".txt": "text/plain", ".png": "image/png", ".wasm": "application/wasm" };
  const server = http.createServer((q, a) => { let f = path.join(where, decodeURIComponent(q.url.split("?")[0])); if (f.endsWith(path.sep)) f += "index.html"; if (q.url.includes("/parts/") && !q.url.includes("list.json")) asked++;
    fs.readFile(f, (e, d) => { if (e) { a.writeHead(404); a.end(); } else { a.writeHead(200, { "Content-Type": types[path.extname(f)] || "application/octet-stream" }); a.end(d); } }); });
  await new Promise((r) => server.listen(0, "127.0.0.1", r)); url = `http://127.0.0.1:${server.address().port}/`;
}
const chrome = process.env.CHROME || "google-chrome", port = 9300 + Math.floor(Math.random() * 600);
const p = spawn(chrome, ["--headless=new", "--no-sandbox", "--disable-gpu", `--remote-debugging-port=${port}`, `--user-data-dir=${path.join(tmp, "profile")}`, "--window-size=1366,820", "about:blank"], { stdio: "ignore", env: { ...process.env, LC_ALL: "C.UTF-8" } });
let page; for (let i = 0; i < 120 && !page; i++) { try { page = (await (await fetch(`http://127.0.0.1:${port}/json`)).json()).find((x) => x.type === "page"); } catch { /* not up yet */ } if (!page) await sleep(250); }
const ws = new WebSocket(page.webSocketDebuggerUrl); await new Promise((r) => (ws.onopen = r));
let id = 0; const wait = new Map(), said = [];
ws.onmessage = (m) => { const d = JSON.parse(m.data); if (d.id) { wait.get(d.id)(d); wait.delete(d.id); } else if (d.method === "Runtime.exceptionThrown") said.push(d.params.exceptionDetails.exception?.description || d.params.exceptionDetails.text); else if (d.method === "Runtime.consoleAPICalled" && d.params.type === "error") said.push(d.params.args.map((x) => x.value ?? x.description).join(" ")); };
const cmd = (method, params = {}) => new Promise((r) => { const i = ++id; wait.set(i, r); ws.send(JSON.stringify({ id: i, method, params })); });
const ev = async (e) => { const r = await cmd("Runtime.evaluate", { expression: e, awaitPromise: true, returnByValue: true, userGesture: true }); return r.result.exceptionDetails ? "ERROR " + r.result.exceptionDetails.exception?.description : r.result.result.value; };
const until = async (e, s = 240) => { const t = Date.now(); while (Date.now() - t < s * 1000) { if ((await ev(e)) === true) return true; await sleep(200); } return false; };
const text = (q) => ev(`document.querySelector(${JSON.stringify(q)}).textContent`), click = (q) => ev(`document.querySelector(${JSON.stringify(q)}).click()`);
const shot = async (n) => { if (!process.env.SHOTS) return; const r = await cmd("Page.captureScreenshot", { format: "png" }); fs.writeFileSync(path.join(process.env.SHOTS, n + ".png"), Buffer.from(r.result.data, "base64")); };
const J = async (e) => { const r = await ev(`(async()=>JSON.stringify(await (${e})))()`); try { return JSON.parse(r ?? "null"); } catch { return r; } };
const ready = "typeof OPT!=='undefined' && !!OPT && !busy && !$('file').disabled", drawn = "(()=>{const i=[...document.querySelectorAll('#spread img:not(.none)')]; return i.length>0 && i.every(x=>x.complete && x.naturalWidth>300)})()";
const idle = async (s = 240) => { await sleep(150); const r = await until("busy===0 && !making && !stale && !!made", s); await sleep(150); return r; };
const key = async (k, code, mod = 0, t) => { const vk = { Enter: 13, ArrowDown: 40 }[k] || k.toUpperCase().charCodeAt(0); await cmd("Input.dispatchKeyEvent", { type: t ? "keyDown" : "rawKeyDown", key: k, code, modifiers: mod, text: t, windowsVirtualKeyCode: vk }); await cmd("Input.dispatchKeyEvent", { type: "keyUp", key: k, code, modifiers: mod, windowsVirtualKeyCode: vk }); };
const type = (t) => cmd("Input.insertText", { text: t }), mouse = (kind, x, y) => cmd("Input.dispatchMouseEvent", { type: kind, x, y, button: "left", buttons: kind === "mouseReleased" ? 0 : 1, clickCount: 1 });
const pickText = (p, a, b) => ev(`(()=>{const p=$("text").children[${p}],r=document.createRange();$("text").focus();r.setStart(p.firstChild,${a});r.setEnd(p.firstChild,${b});const s=getSelection();s.removeAllRanges();s.addRange(r);remember();})()`);
const saved = async (n, end = ".pdf") => { for (let i = 0; i < 100; i++) { const f = fs.readdirSync(down).filter((x) => x.endsWith(end)); if (f.length >= n) return f; await sleep(200); } return fs.readdirSync(down); };
const give = async (f) => { const doc = await cmd("DOM.getDocument"), q = await cmd("DOM.querySelector", { nodeId: doc.result.root.nodeId, selector: "#file" }); await cmd("DOM.setFileInputFiles", { nodeId: q.result.nodeId, files: [path.resolve(f)] }); await sleep(500); await until("!busy"); };
const wrong = () => ev("$('say').classList.contains('bad')"), part = (t) => ev(`[...document.querySelectorAll("#dprops button,#dprops label")].find(e=>e.textContent.trim()===${JSON.stringify(t)}).click()`);
const still = async () => { await sleep(200); await until("!shooting && !shootMore && busy===0", 60); await sleep(150); };
await cmd("Page.enable"); await cmd("Runtime.enable"); await cmd("DOM.enable"); await cmd("Browser.setDownloadBehavior", { behavior: "allow", downloadPath: down });
await cmd("Emulation.setDeviceMetricsOverride", { width: 1366, height: 820, deviceScaleFactor: 1, mobile: false });

// ------------------------------------------------------------------ start, the sample, the preview
await cmd("Page.navigate", { url }); let t = Date.now();
check(await until(ready), "the page gets ready", await text("#say")); console.log(`      ${((Date.now() - t) / 1000).toFixed(1)} s: ${await text("#say")}`); await shot("start");
await click("#samplebtn"); check(await idle(), "the sample book is read and made", await text("#say")); console.log("      " + await text("#say"));
check((await J("BOOK.chapters.length")) === 4, "its four chapters", await J("BOOK.chapters")); check(await until(drawn, 30), "its first page is shown"); await click("#next"); await sleep(900); await shot("pages");
await click("#t_sheets"); check(await until(drawn, 30), "the printing sheets are shown"); await sleep(700); await shot("sheets"); await click("#t_print");
await click("#d_print"); await saved(1); await idle(); await click("#d_sheets"); let f = await saved(2); await idle();
check(f.length === 2 && f.every((x) => fs.readFileSync(path.join(down, x)).subarray(0, 5).toString() === "%PDF-") && f.some((x) => x.includes("- Print")) && f.some((x) => x.includes("- Imposed")), "both files are saved, with their names", f);

// ------------------------------------------------------------------ every setting of the app has its place
const lost = await J(`(()=>{const have=new Set(STEPS.flatMap(s=>s.cards.flatMap(c=>(c.f||[]).map(f=>f[0]))));if(have.has("pn_inside"))["pn_custom_wrap","pn_custom_over_text"].forEach(k=>have.add(k));return Object.keys(OPT.standard).filter(k=>!have.has(k)&&!OPT.app_only.includes(k)&&!k.startsWith("_"))})()`);
check(lost.length === 0, "every setting of the app has a control", lost); check((await J(`STEPS.flatMap(s=>s.cards.flatMap(c=>(c.f||[]).map(f=>f[0]))).filter(k=>k!=="-"&&!(k in OPT.standard)&&!["paste_text","dedication","note_text","blurb","hyph_words","pn_inside"].includes(k))`)).length === 0, "and no control is for a setting that isn't there");
for (const s of await J("STEPS.map(s=>s.id)")) { await ev(`go("${s}")`); await sleep(250); await shot("step-" + s); } await ev('go("lay")'); await sleep(200);
const none = await J(`[...document.querySelectorAll("#work select")].filter(e=>e.id&&e.options.length<2).map(e=>e.id)`); check(none.length === 0, "every list has its choices", none);
await ev(`(()=>{const e=$("f_font_family");e.value="Lora";e.dispatchEvent(new Event("change",{bubbles:true}));})()`); check(await ev("$('d_print').disabled||stale") === true, "after a change nothing old is taken for new"); await idle(); check((await J("S.font_family")) === "Lora", "a font is changed and the pages follow");
await ev("setKey('fmt_cover',true); setKey('printer_type','Single-sided (fronts and backs files)'); changed()"); await idle(); await click("#t_cover"); check(await until(drawn, 30), "the cover is shown"); await sleep(400); await shot("cover"); await click("#t_print");

// ------------------------------------------------------------------ chapters and contents
await ev('go("chap")'); await sleep(200); await ev('document.querySelectorAll("#chs .ch input")[1].click()'); await sleep(300); await idle(); check((await J("BOOK.chapters.map(c=>c.include)")).join() === "true,false,true,true", "a chapter is left out"); await click("#undobtn"); await sleep(300); await idle(); check((await J("BOOK.chapters.map(c=>c.include)")).join() === "true,true,true,true", "Undo");
await ev('void editContents()'); await sleep(700); await ev(`(()=>{const i=document.querySelectorAll("#tocrows .tr:not(.th) input[type=text]")[0];i.value="My first entry";i.dispatchEvent(new Event("change"));})()`); await ev('document.querySelector(".dfoot .main").click()'); await idle(); check((await J("BOOK.toc_edited")) === true, "the contents are edited");

// ------------------------------------------------------------------ the Book Editor and pictures
await ev('go("edit")'); await sleep(900); const n0 = await ev('$("text").children.length'); await pickText(0, 5, 5); await type(" Liddell"); await sleep(1500); await idle(); let g = await J('eng("edit_get",{i:0})');
check(g.paras?.[0].runs[0][0].startsWith("Alice Liddell was") && g.paras.length === n0, "typed words are in the book", g.paras?.[0]); await pickText(0, 0, 13); await key("b", "KeyB", 2); await ev('restore(); spanSet("color","#B00020"); spanSet("size","18")'); await sleep(1500); await idle(); g = await J('eng("edit_get",{i:0})');
check(g.paras[0].runs[0][0] === "Alice Liddell" && g.paras[0].runs[0][1].b && g.paras[0].runs[0][1].color === "#B00020" && String(g.paras[0].runs[0][1].size) === "18" && !g.paras[0].runs[1][1].color && !g.paras[0].runs[1][1].b, "bold, colour and size, on those words only", g.paras[0].runs.slice(0, 2));
await pickText(1, 0, 0); await key("Enter", "Enter", 0, "\r"); await sleep(1500); check((await ev('$("text").children.length')) === n0 + 1, "Enter starts a paragraph"); await key("z", "KeyZ", 2); await sleep(1500); check((await ev('$("text").children.length')) === n0, "and Ctrl+Z takes it back");
await ev(`(async()=>{const c=document.createElement("canvas");c.width=600;c.height=400;const x=c.getContext("2d");x.fillStyle="#087F75";x.fillRect(0,0,600,400);const b=await new Promise(r=>c.toBlob(r));await addPicture(new File([b],"green.png",{type:"image/png"}));})()`); await sleep(1500); await idle(); await click("#text .pic"); await sleep(900);
check((await ev('document.querySelectorAll(".kind").length')) === 14, "the 14 ways to place a picture"); await shot("picture"); await ev('document.querySelectorAll(".kind")[1].click()'); await sleep(700); await ev('document.querySelector(".dfoot .main").click()'); await sleep(1700); await idle(); g = await J('eng("edit_get",{i:0})'); check(g.paras.find((p) => p.st === "image")?.pic.place === "beside", "the text goes beside it"); await ev("at=2;show()"); await sleep(900); await shot("editor");

// ------------------------------------------------------------------ the page designer
await ev('void openDesigner("title")'); await until("!!DE.s && DE.drawn>0", 60); await still(); await click("#da_text"); await still(); await ev('(()=>{const t=$("dprops").querySelector("textarea");t.focus();t.select();})()'); await type("Bound by hand"); await sleep(500); await still();
const it = await J("DE.s.items.at(-1)"), at = (x, y) => J(`(()=>{const r=$("dcv").getBoundingClientRect();return [r.left+DE.x+${x}*DE.w,r.top+DE.y+${y}*DE.h]})()`), a = await at(it.x + it.w / 2, it.y + it.h / 2), z = await at(.505, .8);
await mouse("mousePressed", ...a); for (let i = 1; i <= 6; i++) await mouse("mouseMoved", a[0] + (z[0] - a[0]) * i / 6, a[1] + (z[1] - a[1]) * i / 6); await mouse("mouseReleased", ...z); await still(); const q = await J("DE.s.items.at(-1)"); check(Math.abs(q.x + q.w / 2 - .5) < .003 && q.y > .7, "words are dragged on the title page, and snap to its middle", q); await shot("designer");
await click("#d_done"); await until('!$("box").open', 20); await idle(); check((await J("BOOK.designs")).includes("title"), "the title page is designed");
await ev('void openDesigner("pages","odd")'); await until("!!DE.s", 60); await still(); await click("#dt_even"); await still(); await part("Mirrored"); await sleep(400); await ev('document.querySelector(".over .main")?.click()'); await still(); await click("#d_done"); await until('!$("box").open', 20); await idle(); check((await J("BOOK.designs")).includes("page_odd"), "the odd and even pages are designed");
await ev('void openDesigner("pages","single",8)'); await until("!!DE.s", 60); await still(); await part("Hide the number on this page"); await still(); await click("#d_update"); await sleep(500); await until("busy===0 && !making && DE.s?.single?.fresh", 90); await still(); await shot("single-pages"); await click("#d_done"); await until('!$("box").open', 20); await idle(); await ev("void flowBox()"); await sleep(900); check((await ev('document.querySelectorAll("#flow .sp_").length')) >= (await J("made.count.print")), "Book flow shows every page"); await shot("flow"); await ev('$("box").close_(null)');

// ------------------------------------------------------------------ Forgemaster
await ev('localStorage.setItem("bookforge-web-forge","1"); setMany({margin_inner:0.3}); changed(); 0'); await idle(); await click("#forgebtn"); await until('!!document.querySelector("#forgerun")', 60); await shot("forgemaster"); await click("#forgerun"); await sleep(300); await click("#forgeyes"); await until('!forgeRun && !!document.querySelector("#forgerun")', 180); check((await J("S.margin_inner")) >= .5, "Forgemaster finds and fixes a margin that is too small", await J("S.margin_inner")); await ev('$("box").close_(null)'); await idle();

// ------------------------------------------------------------------ files, projects
await ev('for (const k of ["fmt_cover","fmt_epub","fmt_docx","fmt_html","fmt_txt"]) setKey(k,true); changed(); go("out")'); await idle(); await click("#generate"); await until("!!filesMade && !filesMade.old && !busy"); const kinds = await J("filesMade.files.map(f=>f.kind)"); check(["fmt_pdf", "fmt_impose", "fmt_cover", "fmt_epub", "fmt_docx", "fmt_html", "fmt_txt"].every((k) => kinds.includes(k)), "every kind of file is made", kinds); await shot("files"); await click("#zip"); check((await saved(1, ".zip")).length === 1, "and saved together");
const was = await J("BOOK.chapters"); await click("#savebtn"); const pr = await saved(1, ".bookforge"); check(pr.length === 1, "the project is saved", pr); await give(path.join(down, pr[0])); await idle(); check(JSON.stringify(await J("BOOK.chapters")) === JSON.stringify(was) && (await J("BOOK.designs")).includes("title"), "and opened again, with everything in it", await text("#say"));

// ------------------------------------------------------------------ languages, other alphabets
for (const c of ["es", "ja", "pa-Arab-PK"]) { await ev(`setLanguage("${c}")`); await sleep(400); const w = await J('[LANG,document.documentElement.dir,[...document.querySelectorAll(".step span")].map(e=>e.textContent)]'); check(w[0] === c && w[1] === (c === "pa-Arab-PK" ? "rtl" : "ltr") && !w[2].includes("Import Book"), "the page in " + c, w); await shot("language-" + c); } await ev('setLanguage("en")'); await sleep(300);
for (const [n, w] of [["Arabic", "كان يا ما كان في قديم الزمان ملك عظيم يحب الكتب"], ["Chinese", "从前有一位国王，他非常喜欢读书。"], ["emoji", "A dog 🐶 and a book 📚 and a smile ☺."]]) { await ev(`take(new File(["Chapter 1\\n\\n${w}\\n"],"${n}.txt",{type:"text/plain"}))`); await idle(); check((await J("made.log.filter(x=>/^WARNING/.test(x[0])).length")) === 0, n + " letters have their font", await J("made.log.map(x=>x[0])")); }

// ------------------------------------------------------------------ books given, a file that is no book, the next visit
for (const b of books) { await give(b); if (!/\.bookforge$/.test(b)) await idle(); const s = await text("#say"); check(!(await wrong()) && (await ev("made.count.print")) > 1, "a book of its own: " + path.basename(b), s); console.log("      " + s); }
fs.writeFileSync(path.join(tmp, "broken.epub"), "this is no e-book"); await give(path.join(tmp, "broken.epub")); check(await wrong(), "a file that is no book is told in words", await text("#say")); console.log("      " + await text("#say"));
await click("#samplebtn"); await idle(); await ev('setKey("font_family","Lora"); setKey("fmt_cover",true); changed()'); await idle(); await sleep(8500); await ev("unsaved=false"); const before = asked; await cmd("Page.navigate", { url }); await sleep(500); t = Date.now(); check(await until(ready), "the second visit gets ready"); console.log(`      ${((Date.now() - t) / 1000).toFixed(1)} s`);
check(asked === before, "... without loading the parts again", asked - before); check(await ev("S.font_family==='Lora' && S.fmt_cover===true"), "... with the settings of the last visit"); check(await until("!!document.getElementById('golast')", 10), "... and offers the last book"); await ev("document.querySelector('#golast .main').click()"); await idle(); check((await J("BOOK.chapters.length")) === 4, "which opens as it was");

// ------------------------------------------------------------------ a phone
await cmd("Emulation.setDeviceMetricsOverride", { width: 390, height: 800, deviceScaleFactor: 2, mobile: true }); await sleep(500);
for (const s of await J("STEPS.map(s=>s.id)")) { await ev(`go("${s}")`); await sleep(400); const over = await ev("Math.max(innerWidth-390,document.documentElement.scrollWidth-innerWidth)"); check(over <= 1, `on a phone nothing sticks out: ${s}`, over); await shot("phone-" + s); } await click("#showright"); await sleep(600); await shot("phone-preview"); await click("#closeright");
check(said.length === 0, "no error in the page", said);
console.log(`\n${bad} failure(s)`); ws.close(); p.kill(); await sleep(300); try { fs.rmSync(tmp, { recursive: true, force: true }); } catch { /* the browser still has it */ } process.exit(bad ? 1 : 0);
