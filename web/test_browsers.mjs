// Opens the finished site in Firefox or Safari and makes a book with it (test_site.mjs does the full test, in Chrome).
//   node web/test_browsers.mjs firefox|safari|webkit SITE_FOLDER_OR_ADDRESS [book]
//   (geckodriver / safaridriver / WebKitWebDriver on the PATH; webkit = Safari's engine on Linux, MINIBROWSER = its browser; SHOTS = a folder for pictures)
import { spawn } from "node:child_process"; import fs from "node:fs"; import http from "node:http"; import os from "node:os"; import path from "node:path";
const [name, where, book] = process.argv.slice(2), sleep = (t) => new Promise((r) => setTimeout(r, t)); let bad = 0;
const check = (ok, what, got) => { console.log((ok ? "PASS  " : "FAIL  ") + what + (ok ? "" : "   got " + JSON.stringify(got)?.slice(0, 600))); if (!ok) bad++; };
let url = where;
if (!/^https?:/.test(where)) {
  const types = { ".html": "text/html", ".css": "text/css", ".js": "text/javascript", ".json": "application/json", ".txt": "text/plain", ".png": "image/png", ".wasm": "application/wasm" };
  const server = http.createServer((q, a) => { let f = path.join(where, decodeURIComponent(q.url.split("?")[0])); if (f.endsWith(path.sep)) f += "index.html";
    fs.readFile(f, (e, d) => { if (e) { a.writeHead(404); a.end(); } else { a.writeHead(200, { "Content-Type": types[path.extname(f)] || "application/octet-stream" }); a.end(d); } }); });
  await new Promise((r) => server.listen(0, "127.0.0.1", r)); url = `http://127.0.0.1:${server.address().port}/`;
}
const port = 9900 + Math.floor(Math.random() * 90), driver = spawn({ safari: "safaridriver", webkit: "WebKitWebDriver" }[name] || "geckodriver", name === "webkit" ? [`--port=${port}`] : ["--port", String(port)], { stdio: "inherit" });
const wd = async (method, to, body) => { const r = await fetch(`http://127.0.0.1:${port}${to}`, { method, headers: { "Content-Type": "application/json" }, body: body ? JSON.stringify(body) : undefined }); const v = (await r.json()).value; if (v && v.error) throw new Error(v.error + ": " + v.message); return v; };
let s; const caps = name === "safari" ? { browserName: "safari" } : name === "webkit" ? { "webkitgtk:browserOptions": { binary: process.env.MINIBROWSER, args: ["--automation"] } } : { browserName: "firefox", "moz:firefoxOptions": { args: ["-headless"], prefs: { "browser.download.folderList": 2, "browser.download.dir": "/tmp" } } };
for (let i = 0; i < 40 && !s; i++) { try { s = await wd("POST", "/session", { capabilities: { alwaysMatch: caps } }); } catch (e) { if (!/fetch failed/.test(e.message)) console.log(e.message); await sleep(500); } }
if (!s) { console.log("FAIL  the browser doesn't start"); driver.kill(); process.exit(1); }
console.log(`      ${s.capabilities.browserName} ${s.capabilities.browserVersion}`); const S = `/session/${s.sessionId}`;
const ev = (script) => wd("POST", `${S}/execute/sync`, { script, args: [] }).catch((e) => "ERROR " + e.message);
const until = async (e, sec = 300) => { const t = Date.now(); while (Date.now() - t < sec * 1000) { if ((await ev(`return !!(${e})`)) === true) return true; await sleep(400); } return false; };
const text = (q) => ev(`return document.querySelector(${JSON.stringify(q)}).textContent`), click = (q) => ev(`document.querySelector(${JSON.stringify(q)}).click()`);
const shot = async (n) => { if (process.env.SHOTS) fs.writeFileSync(path.join(process.env.SHOTS, `${name}-${n}.png`), Buffer.from(await wd("GET", `${S}/screenshot`), "base64")); };
const page = (js) => ev(`const s = document.createElement("script"); s.textContent = ${JSON.stringify(js)}; document.head.append(s)`);
const drawn = "[...document.querySelectorAll('#spread img:not(.none)')].length > 0 && [...document.querySelectorAll('#spread img:not(.none)')].every((x) => x.complete && x.naturalWidth > 300)";
const ready = "!document.getElementById('file').disabled && document.querySelectorAll('.step').length === 7", made = "!document.getElementById('d_print').disabled && !document.body.classList.contains('busy')";
await wd("POST", `${S}/window/rect`, { width: 1366, height: 900 }).catch(() => 0);
try {
  await wd("POST", `${S}/url`, { url }); let t = Date.now();
  check(await until(ready), "the page gets ready", await text("#say")); console.log(`      ${((Date.now() - t) / 1000).toFixed(1)} s: ${await text("#say")}`);
  await click("#samplebtn"); check(await until(made), "the sample book is read and made", await text("#say")); console.log("      " + await text("#say"));
  check(await until(drawn, 60), "its pages are shown"); await click("#next"); await sleep(1500); await shot("pages");
  await click("#t_sheets"); await sleep(500); check(await until(drawn, 60), "the printing sheets are shown"); await sleep(700); await shot("sheets");
  await page("{ const o = URL.createObjectURL; URL.createObjectURL = (b) => { b.slice(0, 5).text().then((x) => { document.documentElement.dataset.got = (document.documentElement.dataset.got || '') + x + b.size + ' '; }); return o.call(URL, b); }; }");
  await click("#d_print"); await until("/%PDF/.test(document.documentElement.dataset.got || '')", 90); await sleep(300); await until(made); const got = await ev("return document.documentElement.dataset.got || ''"); check(/%PDF-\d{5,}/.test(got), "the print PDF is handed over", got + " " + await text("#say")); console.log("      " + got);
  // the bigger parts: every step opens, the editor keeps what is typed, the page designer draws and is used, a project and an e-book are made
  await page("window.T9 = {}; (async () => { const w = (t) => new Promise((r) => setTimeout(r, t)), idle = async () => { await w(300); while (busy || making || stale) await w(200); }; const say9 = (k, v) => { document.documentElement.dataset[k] = String(v); }; try { await idle(); for (const s of STEPS) { go(s.id); await w(250); } say9('steps', document.querySelectorAll('.step').length); go('edit'); await w(1200); const n = $('text').children[0].firstChild, r = document.createRange(); $('text').focus(); r.setStart(n, 0); r.setEnd(n, 5); const s = getSelection(); s.removeAllRanges(); s.addRange(r); cmd('bold'); await w(1800); await idle(); const g = await eng('edit_get', { i: 0 }); say9('editor', g.paras[0].runs[0][0] + '/' + !!g.paras[0].runs[0][1].b); openDesigner('title'); await w(2500); await de('add_text'); await w(1500); say9('designer', DE.s.items.length + '/' + document.querySelector('.dpage').naturalWidth); await de('done'); await w(500); await idle(); say9('designed', BOOK.designs.join()); const p = await eng('project_save', [...YOURS]); say9('project', p.byteLength); await openProject(new File([p], 'x.bookforge')); await idle(); say9('opened', BOOK.chapters.length + '/' + BOOK.designs.join()); await setLanguage('ru'); say9('language', document.querySelector('.step span').textContent); await setLanguage('en'); setKey('fmt_epub', true); const m = await generate(); say9('files', m ? m.files.map((f) => f.kind).join() : 'none'); } catch (e) { say9('broke', e.message + ' ' + e.stack); } say9('done9', 1); })();");
  await until("document.documentElement.dataset.done9", 240); const d = (k) => ev(`return document.documentElement.dataset.${k} || ''`); check(!(await d("broke")), "nothing breaks", await d("broke"));
  check((await d("steps")) === "7", "every step opens", await d("steps")); check((await d("editor")) === "Alice/true", "the Book Editor makes words bold", await d("editor")); check(/^[3-9]\/[1-9]\d\d/.test(await d("designer")), "the page designer draws the page", await d("designer")); check((await d("designed")) === "title", "and its page is used", await d("designed"));
  check(+(await d("project")) > 5000 && (await d("opened")) === "4/title", "a project is saved and opened", [await d("project"), await d("opened")]); check((await d("language")).length > 3 && !/[a-z]/.test(await d("language")), "the page in Russian", await d("language")); check(/fmt_epub/.test(await d("files")), "an e-book is made", await d("files")); await page("go('edit')"); await sleep(1500); await shot("editor"); await page("go('src')"); await sleep(500);
  if (book) {
    const give = async (f) => { const e = await wd("POST", `${S}/element`, { using: "css selector", value: "#file" }); await wd("POST", `${S}/element/${Object.values(e)[0]}/value`, { text: f }); await sleep(1500); await until(made + " || document.getElementById('say').classList.contains('bad')"); const s = await text("#say"); console.log(`      ${f}: ${s}`); return !(await ev("return document.getElementById('say').classList.contains('bad')")); };
    if (await give(path.resolve(book))) check(true, "a book of its own is read");
    else {
      // can this browser's test driver hand over files at all? A bare page with nothing but a file box says so (safaridriver on GitHub can't).
      await wd("POST", `${S}/url`, { url: url + "licences.html" }); await sleep(500);
      await page("{ const i = document.createElement('input'); i.type = 'file'; i.id = 'bare'; document.body.prepend(i); i.onchange = () => i.files[0].arrayBuffer().then((b) => { document.documentElement.dataset.bare = 'read ' + b.byteLength; }, (e) => { document.documentElement.dataset.bare = 'not read: ' + e.message; }); }");
      const e = await wd("POST", `${S}/element`, { using: "css selector", value: "#bare" }); await wd("POST", `${S}/element/${Object.values(e)[0]}/value`, { text: path.resolve(book) }); await sleep(2500);
      const bare = await ev("return document.documentElement.dataset.bare || 'nothing'"); console.log("      a bare file box: " + bare);
      check(/^not read/.test(bare), "only the test driver can't hand over files, the page isn't at fault", bare);
      // so the same file box gets the book from inside the page
      await wd("POST", `${S}/url`, { url }); await until(ready);
      await page("fetch('sample.epub').then((x) => x.arrayBuffer()).then((b) => { const d = new DataTransfer(); d.items.add(new File([b], 'my own book.epub')); const i = document.getElementById('file'); i.files = d.files; i.dispatchEvent(new Event('change')); });");
      await sleep(1500); await until(made); check((await text("#drop b")) === "my own book.epub" && !(await ev("return document.getElementById('say').classList.contains('bad')")), "a book of its own is read", await text("#say")); console.log("      " + await text("#drop b") + ": " + await text("#say"));
    }
  }
  await wd("POST", `${S}/url`, { url }); t = Date.now(); check(await until(ready), "the second visit gets ready", await text("#say")); console.log(`      ${((Date.now() - t) / 1000).toFixed(1)} s`);
} catch (e) { check(false, "the test itself", e.message); await shot("error").catch(() => 0); }
console.log(`\n${bad} failure(s)`); await wd("DELETE", S).catch(() => 0); driver.kill(); process.exit(bad ? 1 : 0);
