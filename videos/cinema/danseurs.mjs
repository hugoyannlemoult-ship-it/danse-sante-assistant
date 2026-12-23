// Calcule les danseurs en 3D, image par image, pour Blender : node danseurs.mjs demande.json dossier
// demande.json : { ips, images, danseurs: { nom: { corps, danse, de, a } } } (voir corps3d.js pour « danse » ;
// de, a : première image et image de fin où l'on a besoin de ce danseur).
// Écrit dossier/nom.bin (faces, corps au repos, puis chaque image ; positions en dixièmes de millimètre, entiers 32 bits) et dossier/danseurs.json.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

// corps3d.js est écrit pour le navigateur : fetch() n'ouvre pas les fichiers du disque dans Node.
globalThis.fetch = async url => {
  const b = fs.readFileSync(fileURLToPath(url));
  return { json: async () => JSON.parse(b), arrayBuffer: async () => b.buffer.slice(b.byteOffset, b.byteOffset + b.length) };
};
const { LES_CORPS, squelette, jupe } = await import('../styles/danseurs/corps3d.js');

const [fichier, dossier] = process.argv.slice(2);
const { ips, images, danseurs } = JSON.parse(fs.readFileSync(fichier, 'utf8'));
fs.mkdirSync(dossier, { recursive: true });

const tourne = ([x, y, z, w], v) => {
  const tx = 2 * (y * v[2] - z * v[1]), ty = 2 * (z * v[0] - x * v[2]), tz = 2 * (x * v[1] - y * v[0]);
  return [v[0] + w * tx + y * tz - z * ty, v[1] + w * ty + z * tx - x * tz, v[2] + w * tz + x * ty - y * tx];
};
// Le corps suit ses os : chaque point est une moyenne des positions données par trois os au plus.
function peau(corps, { Q, P }, sortie) {
  const { n, repos, os, poids, T } = corps;
  const M = Q.map((q, j) => {
    const a = tourne(q, [1, 0, 0]), b = tourne(q, [0, 1, 0]), c = tourne(q, [0, 0, 1]), t = tourne(q, T[j]);
    return [0, 1, 2].map(d => [a[d], b[d], c[d], P[j][d] - t[d]]);
  });
  for (let i = 0; i < n; i++) {
    const x = repos[i * 3], y = repos[i * 3 + 1], z = repos[i * 3 + 2], p = [0, 0, 0];
    for (let k = i * 3; k < i * 3 + 3; k++) for (let d = 0; d < 3 && poids[k]; d++) { const m = M[os[k]][d]; p[d] += poids[k] / 255 * (m[0] * x + m[1] * y + m[2] * z + m[3]); }
    ecrire(sortie, i, p);
  }
}
// Blender a z vers le haut et y vers le fond.
const ecrire = (s, i, [x, y, z]) => { s[i * 3] = Math.round(x * 1e4); s[i * 3 + 1] = Math.round(-z * 1e4); s[i * 3 + 2] = Math.round(y * 1e4); };

const fiches = {};
for (const [nom, { corps: c, danse, de = 0, a = images }] of Object.entries(danseurs)) {
  const corps = LES_CORPS[c], tissu = corps.tenue === 'robe' && !danse.assis;
  const f = fs.openSync(path.join(dossier, `${nom}.bin`), 'w');
  fs.writeSync(f, new Uint8Array(Uint32Array.from(corps.faces).buffer));
  const repos = new Int32Array(corps.n * 3);
  for (let i = 0; i < corps.n; i++) ecrire(repos, i, corps.repos.subarray(i * 3, i * 3 + 3));
  fs.writeSync(f, new Uint8Array(repos.buffer)); // au repos : sert à accrocher les plis des vêtements
  const points = new Int32Array(corps.n * 3), articulations = new Int32Array(corps.T.length * 3), toile = new Int32Array(440 * 3);
  for (let i = de; i < a; i++) {
    const t = i / ips, S = squelette(corps, danse, t);
    peau(corps, S, points); fs.writeSync(f, new Uint8Array(points.buffer));
    S.P.forEach((p, j) => ecrire(articulations, j, p)); fs.writeSync(f, new Uint8Array(articulations.buffer));
    if (tissu) { const V = jupe(corps, danse, t); for (let k = 0; k < 440; k++) ecrire(toile, k, [V[k * 3], V[k * 3 + 1], V[k * 3 + 2]]); fs.writeSync(f, new Uint8Array(toile.buffer)); }
  }
  fs.closeSync(f);
  fiches[nom] = { corps: c, sommets: corps.n, faces: corps.m, articulations: corps.T.length, tissu, de, a, assis: !!danse.assis, assise: corps.assise};
}
fs.writeFileSync(path.join(dossier, 'danseurs.json'), JSON.stringify(fiches));
