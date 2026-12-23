// Fabrique les vidéos : node rendre.mjs [style…] [--textes fichier.json] [--images 0,2.5,6] [--sortie dossier]
//   [--variante fichier.json] [--logo image.png] [--musique fichier.mp3]
// node rendre.mjs --essai : dessine une seule image, pour vérifier que le moteur marche sur cet ordinateur.
// Avec --images, écrit seulement ces instants en JPEG, pour contrôler avant le rendu complet.
import { chromium } from 'playwright';
import http from 'node:http';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { spawn, execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { parseArgs } from 'node:util';

const ICI = path.dirname(fileURLToPath(import.meta.url)), IPS = 24;
const TOUS = JSON.parse(fs.readFileSync(path.join(ICI, 'styles.json'), 'utf8')).map(s => s.code);
const LOGO = 10.5; // instant où le logo arrive, comme dans poserLogo (commun.js)
const { values: o, positionals } = parseArgs({ allowPositionals: true, options: {
  textes: { type: 'string', default: 'textes.json' }, images: { type: 'string' }, sortie: { type: 'string', default: path.join(ICI, 'sortie') }, ouvriers: { type: 'string', default: '3' },
  variante: { type: 'string' }, logo: { type: 'string' }, musique: { type: 'string' }, essai: { type: 'boolean' } } });
if (o.essai) Object.assign(o, { images: '1', sortie: path.join(os.tmpdir(), 'danse-sante-essai') });
const styles = positionals.length ? positionals : o.essai ? [TOUS[0]] : TOUS;
for (const s of styles) if (!TOUS.includes(s)) { console.error(`style inconnu : ${s} (choix : ${TOUS.join(', ')})`); process.exit(2); }
for (const nom of ['logo', 'musique']) if (o[nom] && !fs.existsSync(o[nom])) { console.error(`fichier introuvable (--${nom}) : ${o[nom]}`); process.exit(2); }
fs.mkdirSync(o.sortie, { recursive: true });

// Python s'appelle « python » sous Windows ; la variable PYTHON permet d'en choisir un autre.
const PYTHON = process.env.PYTHON || (process.platform === 'win32' ? 'python' : 'python3');
function verifier(programme, args, aide) {
  try { execFileSync(programme, args, { stdio: 'ignore' }); } catch { console.error(`« ${programme} » ne fonctionne pas : ${aide}`); process.exit(2); }
}
if (!o.images) { // mieux vaut le savoir avant plusieurs minutes de rendu
  verifier('ffmpeg', ['-version'], 'installez ffmpeg et ajoutez-le au PATH.');
  if (!o.musique) verifier(PYTHON, ['-c', 'import numpy'], 'installez Python 3 puis numpy (pip install numpy), ou indiquez son chemin dans la variable PYTHON.');
}

const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json', '.jpg': 'image/jpeg', '.ttf': 'font/ttf' };
const serveur = http.createServer((req, res) => {
  // Le logo peut se trouver n'importe où : il a sa propre adresse.
  if (o.logo && req.url === '/logo') { fs.createReadStream(o.logo).pipe(res); return; }
  const f = path.join(ICI, decodeURIComponent(new URL(req.url, 'http://x').pathname));
  if (!f.startsWith(ICI + path.sep) || !fs.existsSync(f) || fs.statSync(f).isDirectory()) { res.writeHead(404).end(); return; }
  res.writeHead(200, { 'content-type': TYPES[path.extname(f)] || 'application/octet-stream' }); fs.createReadStream(f).pipe(res);
});
await new Promise(r => serveur.listen(0, '127.0.0.1', r));
// Sous Windows, Edge d'abord : il est déjà installé et signé par Microsoft. Le Chromium de Playwright
// ne l'est pas, et le Contrôle intelligent des applications peut le bloquer.
async function lancerNavigateur() {
  const args = ['--ignore-gpu-blocklist', '--enable-unsafe-swiftshader'], echecs = [];
  for (const channel of process.platform === 'win32' ? ['msedge', undefined] : [undefined]) {
    try { return await chromium.launch({ args, channel }); } catch (e) { echecs.push(e.message.split('\n')[0]); }
  }
  console.error(`aucun navigateur ne démarre : ${echecs.join(' ; ')}`); process.exit(3);
}
const navigateur = await lancerNavigateur();

async function ouvrir(style) {
  const page = await navigateur.newPage();
  page.on('pageerror', e => { console.error(`[${style}]`, e.message); process.exit(1); });
  page.on('console', m => m.type() === 'error' && !/favicon/.test(m.location().url) && console.error(`[${style}]`, m.text()));
  await page.goto(`http://127.0.0.1:${serveur.address().port}/index.html?fige&style=${style}&textes=${encodeURIComponent(o.textes)}${o.variante ? `&variante=${encodeURIComponent(o.variante)}` : ''}${o.logo ? '&logo=/logo' : ''}`);
  await page.waitForFunction(() => window.PRET, null, { timeout: 120000 });
  return page;
}
const image = async (page, t) => Buffer.from((await page.evaluate(x => window.image(x), t)).split(',')[1], 'base64');

for (const style of styles) {
  const debut = Date.now();
  if (o.images) {
    const page = await ouvrir(style);
    for (const t of o.images.split(',').map(Number)) fs.writeFileSync(path.join(o.sortie, `${style}-${t.toFixed(2).padStart(5, '0')}.jpg`), await image(page, t));
    await page.close();
  } else {
    const pages = await Promise.all(Array.from({ length: +o.ouvriers }, () => ouvrir(style)));
    const total = Math.round(await pages[0].evaluate(() => window.DUREE) * IPS), pretes = new Map(), attentes = new Map();
    const muet = path.join(o.sortie, `.${style}-muet.mp4`), son = path.join(o.sortie, `.${style}.wav`), film = path.join(o.sortie, `${style}.mp4`);
    const ff = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', String(IPS), '-c:v', 'mjpeg', '-i', '-',
      '-vf', 'scale=out_range=tv:out_color_matrix=bt709,format=yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv',
      '-c:v', 'libx264', '-preset', 'medium', '-crf', '19', muet], { stdio: ['pipe', 'inherit', 'inherit'] });
    const fini = new Promise((ok, ko) => ff.on('close', c => c ? ko(new Error(`ffmpeg : code ${c}`)) : ok()));
    let suivante = 0;
    const travail = pages.map(async page => {
      while (suivante < total) {
        const i = suivante++, b = await image(page, i / IPS);
        if (attentes.has(i)) attentes.get(i)(b); else pretes.set(i, b);
      }
    });
    for (let i = 0; i < total; i++) {
      const b = pretes.get(i) ?? await new Promise(r => attentes.set(i, r));
      pretes.delete(i); attentes.delete(i);
      if (!ff.stdin.write(b)) await new Promise(r => ff.stdin.once('drain', r));
    }
    ff.stdin.end(); await Promise.all([...travail, fini]); await Promise.all(pages.map(p => p.close()));
    // La musique choisie est répétée si besoin, puis s'éteint avec l'image ; sinon, la valse du style.
    const duree = total / IPS;
    if (!o.musique) execFileSync(PYTHON, [path.join(ICI, 'musique.py'), style, son], { stdio: 'inherit' });
    const entree = o.musique ? ['-stream_loop', '-1', '-i', o.musique] : ['-i', son];
    const fondu = o.musique ? `atrim=0:${duree},afade=t=out:st=${duree - 1.2}:d=1.2,` : '';
    const musique = `${fondu}loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000`;
    // La musique baisse quand le logo arrive et laisse la place à la signature sonore.
    let jingle = path.join(o.sortie, `.${style}-signature.wav`);
    // Sans numpy (Windows peut le bloquer), la signature déjà enregistrée prend le relais.
    try { execFileSync(PYTHON, [path.join(ICI, 'musique.py'), 'signature', jingle], { stdio: 'ignore' }); }
    catch { fs.rmSync(jingle, { force: true }); jingle = path.join(ICI, 'signature.mp3'); }
    const mixage = `[1:a:0]${musique},volume='1-0.8*clip((t-${LOGO - 0.5})/0.5,0,1)':eval=frame[m];`
      + `[2:a:0]adelay=${LOGO * 1000}:all=1[s];[m][s]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.84:level=0[a]`;
    execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-i', muet, ...entree, '-i', jingle, '-filter_complex', mixage, '-map', '0:v', '-map', '[a]', '-c:v', 'copy',
      '-ar', '48000', '-ac', '2', '-c:a', 'aac', '-b:a', '192k', '-t', String(duree), '-movflags', '+faststart', film], { stdio: 'inherit' });
    if (path.dirname(jingle) !== ICI) fs.rmSync(jingle, { force: true });
    fs.rmSync(muet); fs.rmSync(son, { force: true });
  }
  console.log(`${style} : ${((Date.now() - debut) / 1000).toFixed(0)} s`);
}
await navigateur.close(); serveur.close();
