// Opens the finished site in a real Chrome and makes books with it, as a visitor would.
//   node web/test_site.mjs SITE_FOLDER_OR_ADDRESS [book files...]      (Node 22 or newer; CHROME = the browser's path, SHOTS = a folder for pictures)
import { spawn } from "node:child_process"; import fs from "node:fs"; import http from "node:http"; import os from "node:os"; import path from "node:path";
const [where, ...books] = process.argv.slice(2), tmp = fs.mkdtempSync(path.join(os.tmpdir(), "bfweb-")), down = path.join(tmp, "down"); fs.mkdirSync(down);
const sleep = (t) => new Promise((r) => setTimeout(r, t)); let bad = 0, asked = 0;
const check = (ok, what, got) => { console.log((ok ? "PASS  " : "FAIL  ") + what + (ok ? "" : "   got " + JSON.stringify(got)?.slice(0, 600))); if (!ok) bad++; };
let url = where;
if (!/^https?:/.test(where)) {
  const types = { ".html": "text/html", ".js": "text/javascript", ".mjs": "text/javascript", ".json": "application/json", ".txt": "text/plain", ".png": "image/png", ".wasm": "application/wasm" };
  const server = http.createServer((q, a) => { let f = path.join(where, decodeURIComponent(q.url.split("?")[0])); if (f.endsWith(path.sep)) f += "index.html"; if (q.url.includes("/parts/") && !q.url.includes("list.json")) asked++;
    fs.readFile(f, (e, d) => { if (e) { a.writeHead(404); a.end(); } else { a.writeHead(200, { "Content-Type": types[path.extname(f)] || "application/octet-stream" }); a.end(d); } }); });
  await new Promise((r) => server.listen(0, "127.0.0.1", r)); url = `http://127.0.0.1:${server.address().port}/`;
}
const chrome = process.env.CHROME || "google-chrome", port = 9300 + Math.floor(Math.random() * 600);
const p = spawn(chrome, ["--headless=new", "--no-sandbox", "--disable-gpu", `--remote-debugging-port=${port}`, `--user-data-dir=${path.join(tmp, "profile")}`, "--window-size=1366,820", "about:blank"], { stdio: "ignore", env: { ...process.env, LC_ALL: "C.UTF-8" } });
let page; for (let i = 0; i < 120 && !page; i++) { try { page = (await (await fetch(`http://127.0.0.1:${port}/json`)).json()).find((x) => x.type === "page"); } catch { /* not up yet */ } if (!page) await sleep(250); }
const ws = new WebSocket(page.webSocketDebuggerUrl); await new Promise((r) => (ws.onopen = r));
let id = 0; const wait = new Map(), said = [];
ws.onmessage = (m) => { const d = JSON.parse(m.data); if (d.id) { wait.get(d.id)(d); wait.delete(d.id); } else if (d.method === "Runtime.exceptionThrown") said.push(d.params.exceptionDetails.exception?.description || d.params.exceptionDetails.text); };
const cmd = (method, params = {}) => new Promise((r) => { const i = ++id; wait.set(i, r); ws.send(JSON.stringify({ id: i, method, params })); });
const ev = async (e) => { const r = await cmd("Runtime.evaluate", { expression: e, awaitPromise: true, returnByValue: true, userGesture: true }); return r.result.exceptionDetails ? "ERROR " + r.result.exceptionDetails.exception?.description : r.result.result.value; };
const until = async (e, s = 240) => { const t = Date.now(); while (Date.now() - t < s * 1000) { if ((await ev(e)) === true) return true; await sleep(200); } return false; };
const text = (q) => ev(`document.querySelector(${JSON.stringify(q)}).textContent`), click = (q) => ev(`document.querySelector(${JSON.stringify(q)}).click()`);
const shot = async (n) => { if (!process.env.SHOTS) return; const r = await cmd("Page.captureScreenshot", { format: "png" }); fs.writeFileSync(path.join(process.env.SHOTS, n + ".png"), Buffer.from(r.result.data, "base64")); };
const ready = "!document.getElementById('file').disabled", drawn = "(()=>{const i=[...document.querySelectorAll('#spread img:not(.none)')]; return i.length>0 && i.every(x=>x.complete && x.naturalWidth>300)})()";
const saved = async (n) => { for (let i = 0; i < 100; i++) { const f = fs.readdirSync(down).filter((x) => x.endsWith(".pdf")); if (f.length >= n) return f; await sleep(200); } return fs.readdirSync(down); };
await cmd("Page.enable"); await cmd("Runtime.enable"); await cmd("Browser.setDownloadBehavior", { behavior: "allow", downloadPath: down });
await cmd("Emulation.setDeviceMetricsOverride", { width: 1366, height: 820, deviceScaleFactor: 1, mobile: false });

await cmd("Page.navigate", { url }); let t = Date.now();
check(await until(`${ready} && document.getElementById('page_size').options.length>5`), "the page gets ready", await text("#say")); console.log(`      ${((Date.now() - t) / 1000).toFixed(1)} s: ${await text("#say")}`);
await click("#samplebtn"); await sleep(300); check(await until("!busy && !!made"), "the sample book is read and made", await text("#say")); console.log("      " + await text("#say"));
check(await ev("document.querySelectorAll('#chs input').length") === 4, "its four chapters", await text("#chs"));
check(await until(drawn, 30), "its first page is shown"); await click("#next"); await sleep(900); await shot("pages");
await click("#t_sheets"); check(await until(drawn, 30), "the printing sheets are shown"); await sleep(700); await shot("sheets");
await click("#d_print"); await click("#d_sheets"); let f = await saved(2);
check(f.length === 2 && f.every((x) => fs.readFileSync(path.join(down, x)).subarray(0, 5).toString() === "%PDF-") && f.some((x) => x.includes("- Print")) && f.some((x) => x.includes("- Imposed")), "both files are saved, with their names", f);
await ev("for (const [k,v] of [['fmt_cover',true]]) { const e=document.getElementById(k); e.checked=v; e.dispatchEvent(new Event('change')); } const pr=document.getElementById('printer_type'); pr.selectedIndex=1; pr.dispatchEvent(new Event('change')); const fo=document.getElementById('font_family'); fo.value='Lora'; fo.dispatchEvent(new Event('change'));");
check(await ev("document.getElementById('d_print').disabled") === true, "after a change nothing old can be saved"); await click("#update"); await sleep(300); await until("!busy");
check(await ev("made.names.sheets.length===2 && made.count.cover===1 && !document.getElementById('t_cover').hidden"), "a cover, and two files for a one-sided printer", await ev("JSON.stringify(made.names)"));
await click("#t_cover"); check(await until(drawn, 30), "the cover is shown"); await sleep(500); await shot("cover");
check((await text("#notes")).includes("Actual size"), "how to print it", (await text("#notes")).slice(0, 200));
for (const b of books) {
  const doc = await cmd("DOM.getDocument"), q = await cmd("DOM.querySelector", { nodeId: doc.result.root.nodeId, selector: "#file" });
  await cmd("DOM.setFileInputFiles", { nodeId: q.result.nodeId, files: [path.resolve(b)] }); await sleep(400); await until("!busy");
  const s = await text("#say"); check(!(await ev("document.getElementById('say').classList.contains('bad')")) && (await ev("made.count.print")) > 1, "a book of its own: " + path.basename(b), s); console.log("      " + s);
}
fs.writeFileSync(path.join(tmp, "broken.epub"), "this is no e-book");
{ const doc = await cmd("DOM.getDocument"), q = await cmd("DOM.querySelector", { nodeId: doc.result.root.nodeId, selector: "#file" }); await cmd("DOM.setFileInputFiles", { nodeId: q.result.nodeId, files: [path.join(tmp, "broken.epub")] }); await sleep(500); await until("!busy");
  check(await ev("document.getElementById('say').classList.contains('bad')"), "a file that is no book is told in words", await text("#say")); console.log("      " + await text("#say")); }
const before = asked; await cmd("Page.navigate", { url }); await sleep(500); t = Date.now(); check(await until(`${ready} && document.getElementById('page_size').options.length>5`), "the second visit gets ready"); console.log(`      ${((Date.now() - t) / 1000).toFixed(1)} s`);
check(asked === before, "... without loading the parts again", asked - before);
check(await ev("document.getElementById('font_family').value==='Lora' && document.getElementById('fmt_cover').checked"), "... and with the settings of the last visit");
check(said.length === 0, "no error in the page", said);
console.log(`\n${bad} failure(s)`); ws.close(); p.kill(); await sleep(300); try { fs.rmSync(tmp, { recursive: true, force: true }); } catch { /* the browser still has it */ } process.exit(bad ? 1 : 0);
