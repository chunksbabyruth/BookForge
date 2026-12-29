// BookForge's engine in the browser: Python (Pyodide) runs here, away from the page, so the page never freezes.
let FILES = null, py = null, eng = null;
const HOME = "https://bookforge.invalid/";           // (never asked for: every part is served from FILES below)
const real = self.fetch ? self.fetch.bind(self) : null;
self.fetch = async (u, o) => {
  const url = String(u && u.url ? u.url : u), name = decodeURIComponent(url.split("/").pop().split("?")[0]);
  const b = FILES && FILES[name];
  if (!b) { if (url.startsWith(HOME)) return new Response("", { status: 404 }); return real(u, o); }
  const type = name.endsWith(".wasm") ? "application/wasm" : name.endsWith(".json") ? "application/json" : "application/octet-stream";
  return new Response(b, { status: 200, headers: { "Content-Type": type } });
};
self.bfSay = (text, share) => postMessage({ say: text, share });
// (a plain worker, because a page opened by double-clicking can't start a "module" one; Pyodide only asks whether importScripts works)
self.importScripts = () => { throw new Error("not used"); };
const code = (n) => URL.createObjectURL(new Blob([FILES[n]], { type: "text/javascript" }));

async function start(files, wheels) {
  FILES = files;
  self.bfSay("Starting Python...", 0.55);
  const { loadPyodide } = await import(code("pyodide.mjs"));
  const made = await import(code("pyodide.asm.mjs"));
  py = await loadPyodide({ indexURL: HOME, createPyodideModule: made.default });
  let n = 0;
  for (const w of wheels) {
    self.bfSay("Getting the engine ready...", 0.65 + 0.25 * (n++ / wheels.length));
    await py.loadPackage(HOME + w, { messageCallback: () => {}, checkIntegrity: false });
  }
  self.bfSay("Getting the engine ready...", 0.92);
  py.unpackArchive(FILES["engine.zip"], "zip", { extractDir: "/app" });
  for (const n of Object.keys(FILES)) delete FILES[n];               // (the memory is given back)
  await py.runPythonAsync(`import sys, os
sys.path.insert(0, "/app"); os.chdir("/app"); os.environ["BOOKFORGE_NO_UPDATE_CHECK"] = "1"
for d in ("/in", "/out", "/fonts"): os.makedirs(d, exist_ok=True)`);
  eng = py.pyimport("web_engine");
  return JSON.parse(eng.options());
}

const short = (e) => { const l = String(e && e.message || e).trim().split("\n"); return l[l.length - 1].replace(/^[\w.]*(Error|Exception|Warning|ValueError|NothingToPrint|OutputCheckFailed): /, ""); };

onmessage = async (m) => {
  const { id, fn, args } = m.data;
  try {
    let r, give = [];
    if (fn === "start") r = await start(args[0], args[1]);
    else {
      if (fn === "read" && args[0]) {                 // (the book's file goes into the engine's own folder)
        for (const f of py.FS.readdir("/in")) if (f !== "." && f !== "..") py.FS.unlink("/in/" + f);
        args[0] = args[0].replace(/[\\/]/g, "_"); py.FS.writeFile("/in/" + args[0], new Uint8Array(args.pop()));
      }
      const kept = [], give_py = args.map((a) => { if (a instanceof ArrayBuffer) { const p = py.toPy(new Uint8Array(a)); kept.push(p); return p; } return a; });
      let p = eng[fn](...give_py);
      for (const k of kept) if (k && k.destroy) k.destroy();
      if (typeof p === "string") r = JSON.parse(p);
      else if (p && p.toJs) { const b = p.toJs(); p.destroy(); r = b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength); give = [r]; }
      else r = p;
    }
    postMessage({ id, r }, give);
  } catch (e) { let w = short(e); try { w = JSON.parse(eng.words(w)); } catch (x) { /* (as it is) */ } postMessage({ id, error: w, more: String(e && e.message || e).slice(-3000) }); }
};
