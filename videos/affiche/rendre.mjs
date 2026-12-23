// Rend la pub : node videos/affiche/rendre.mjs [sortie.mp4]   (Playwright, ffmpeg et Python avec numpy)
import { execFileSync, spawn } from "node:child_process";
import { existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, statSync, writeFileSync } from "node:fs";
import http from "node:http";
import { createRequire } from "node:module";
import { tmpdir } from "node:os";
import { dirname, extname, join, normalize, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const ICI = dirname(fileURLToPath(import.meta.url)), DEPOT = resolve(ICI, "../.."), IPS = 30, PAGES = 3;
const sortie = resolve(process.argv[2] || join(ICI, "sortie/danse-assise-fete.mp4"));
const exiger = createRequire(import.meta.url);
let chromium;
try { ({ chromium } = exiger("playwright")); } catch { ({ chromium } = createRequire(join(execFileSync("npm", ["root", "-g"], { encoding: "utf8" }).trim(), "x.js"))("playwright")); }

const TYPES = { ".html": "text/html", ".js": "text/javascript", ".png": "image/png", ".ttf": "font/ttf" };
const serveur = http.createServer((q, r) => {
  const f = normalize(join(DEPOT, decodeURIComponent(q.url.split("?")[0])));
  if (!f.startsWith(DEPOT) || !existsSync(f) || !statSync(f).isFile()) return r.writeHead(404).end();
  r.writeHead(200, { "content-type": TYPES[extname(f)] || "application/octet-stream" }).end(readFileSync(f));
}).listen(0, "127.0.0.1");
await new Promise((ok) => serveur.once("listening", ok));

const brouillon = mkdtempSync(join(tmpdir(), "affiche-"));
mkdirSync(dirname(sortie), { recursive: true });
const { DUREE } = await import("./danse.js"), { LOGO } = await import("./film.js"), total = Math.round(DUREE * IPS);
const navigateur = await chromium.launch();
try {
  let suivante = 0;
  await Promise.all(Array.from({ length: PAGES }, async () => {
    const page = await navigateur.newPage();
    await page.goto(`http://127.0.0.1:${serveur.address().port}/videos/affiche/film.html`);
    await page.waitForFunction("window.pret");
    for (let i = suivante++; i < total; i = suivante++) {
      const u = await page.evaluate((t) => window.image(t), i / IPS);
      writeFileSync(join(brouillon, `${String(i).padStart(4, "0")}.jpg`), Buffer.from(u.split(",")[1], "base64"));
    }
  }));
  // La musique du projet, qui s'efface sous les trois notes de la marque quand le logo arrive.
  const m = join(brouillon, "m.wav"), s = join(brouillon, "s.wav");
  execFileSync("python3", [join(DEPOT, "musiques/composer.py"), "ligne-soiree", m, String(DUREE)]);
  execFileSync("python3", [join(DEPOT, "videos/styles/musique.py"), "signature", s]);
  const son = `[1:a]loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000,volume='1-0.7*clip((t-${LOGO - 0.4})/0.4,0,1)*clip((${LOGO + 2.4}-t)/0.6,0,1)':eval=frame[m];[2:a]adelay=${Math.round(LOGO * 1000)}:all=1[s];[m][s]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.84:level=0,afade=t=out:st=${DUREE - 0.5}:d=0.5[a]`;
  const f = spawn("ffmpeg", ["-v", "error", "-y", "-framerate", String(IPS), "-i", join(brouillon, "%04d.jpg"), "-i", m, "-i", s, "-filter_complex", son, "-map", "0:v", "-map", "[a]",
    "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-c:v", "libx264", "-preset", "slow", "-crf", "21", "-maxrate", "14M", "-bufsize", "20M", "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-c:a", "aac", "-b:a", "192k", "-t", String(DUREE), "-movflags", "+faststart", sortie], { stdio: "inherit" });
  if (await new Promise((ok) => f.on("close", ok))) throw new Error("ffmpeg a échoué");
  console.log(sortie);
} finally {
  await navigateur.close(); serveur.close(); rmSync(brouillon, { recursive: true, force: true });
}
