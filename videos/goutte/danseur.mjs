// Calcule le corps assis, image par image : node danseur.mjs dossier
// Le buste vient de la capture « gestea » ; les bras suivent une chorégraphie écrite ici : une vague lente, du coude aux doigts.
// Écrit dossier/corps.json, faces.bin et images.bin (sommets puis articulations, en dixièmes de millimètre, entiers 32 bits, z vers le haut).
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

export const IPS = 24, DEBUT = 8, FIN = 23.5, TEMPO = 60 / 80;
// corps3d.js est écrit pour le navigateur : fetch() n'ouvre pas les fichiers du disque dans Node.
globalThis.fetch = async url => {
  const b = fs.readFileSync(fileURLToPath(url));
  return { json: async () => JSON.parse(b), arrayBuffer: async () => b.buffer.slice(b.byteOffset, b.byteOffset + b.length) };
};
const { LES_CORPS, squelette } = await import('../styles/danseurs/corps3d.js');
const corps = LES_CORPS.paul, { n, m, repos, faces, os, poids, T } = corps;

const mul = ([a, b, c, d], [e, f, g, h]) => [d * e + a * h + b * g - c * f, d * f - a * g + b * h + c * e, d * g + a * f - b * e + c * h, d * h - a * e - b * f - c * g];
const tourne = ([x, y, z, w], v) => {
  const tx = 2 * (y * v[2] - z * v[1]), ty = 2 * (z * v[0] - x * v[2]), tz = 2 * (x * v[1] - y * v[0]);
  return [v[0] + w * tx + y * tz - z * ty, v[1] + w * ty + z * tx - x * tz, v[2] + w * tz + x * ty - y * tx];
};
const unite = v => { const l = Math.hypot(...v) || 1; return v.map(x => x / l); };
const moins = (a, b) => a.map((v, i) => v - b[i]), plus = (a, b) => a.map((v, i) => v + b[i]);
const aligne = (a, b) => { a = unite(a); b = unite(b); return unite([a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0], 1 + a[0] * b[0] + a[1] * b[1] + a[2] * b[2]]); };
const axe = (a, x, y, z) => { const s = Math.sin(a / 2); return [x * s, y * s, z * s, Math.cos(a / 2)]; };
const ss = u => { u = Math.min(1, Math.max(0, u)); return u * u * (3 - 2 * u); }, mele = (a, b, u) => a + (b - a) * u;

const JAMBES = new Set([0, 1, 12, 13, 14, 20, 21, 22]), BRAS = [[1, 8, 9, 10, 11], [-1, 16, 17, 18, 19]]; // épaule, coude, poignet, main
function pose(t) {
  const { Q, P } = squelette(corps, { mouvement: 'gestea', depart: 6 + (t - DEBUT) * 0.3, vitesse: 1, tour: 0, assis: true }, 0);
  const vif = ss((t - 11) / 2.2), ouvert = ss((t - 21.2) / 1.3), v = (t - 11) * Math.PI / 2 / TEMPO; // une vague pour quatre temps
  // Le buste accompagne : il s'incline et tourne autour du bassin.
  const R = mul(axe(0.13 * vif * (1 - ouvert) * Math.sin(v - 0.4), 0, 0, 1), axe(0.22 * vif * (1 - ouvert) * Math.sin(v * 0.5), 0, 1, 0)), bas = P[0];
  for (let j = 0; j < T.length; j++) if (!JAMBES.has(j)) { Q[j] = mul(R, Q[j]); P[j] = plus(bas, tourne(R, moins(P[j], bas))); }
  for (const [s, e, c, p, d] of BRAS) {
    const f = v + (s > 0 ? 0 : mele(0, Math.PI, ss((t - 13.5) / 3))); // d'abord ensemble, puis l'un répond à l'autre
    const vague = (centre, ampleur, retard, repose, final) => mele(mele(repose, centre + ampleur * Math.sin(f - retard), vif), final, ouvert);
    const dir = (h, a) => tourne(R, [s * Math.cos(h) * Math.cos(a), Math.sin(h), Math.cos(h) * Math.sin(a)]);
    const devant = mele(1.0, 0.35 + 0.3 * Math.sin(f * 0.5 + 1), vif) * (1 - 0.7 * ouvert);
    const vers = [dir(vague(0.15, 0.62, 0, -1.05, 0.42), devant), dir(vague(0.55, 0.95, 0.75, -0.75, 0.95), devant * 0.8), dir(vague(0.45, 1.15, 1.45, -0.6, 1.1), devant * 0.5)];
    [[e, c], [c, p], [p, d]].forEach(([a, b], k) => { Q[a] = aligne(moins(T[b], T[a]), vers[k]); P[b] = plus(P[a], tourne(Q[a], moins(T[b], T[a]))); });
    Q[d] = Q[p];
  }
  return { Q, P };
}

const ecrire = (s, i, [x, y, z]) => { s[i * 3] = Math.round(x * 1e4); s[i * 3 + 1] = Math.round(-z * 1e4); s[i * 3 + 2] = Math.round(y * 1e4); };
const dossier = process.argv[2], images = Math.round((FIN - DEBUT) * IPS);
fs.mkdirSync(dossier, { recursive: true });
fs.writeFileSync(path.join(dossier, 'faces.bin'), new Uint8Array(Uint32Array.from(faces).buffer));
const f = fs.openSync(path.join(dossier, 'images.bin'), 'w'), sortie = new Int32Array((n + T.length) * 3);
for (let i = 0; i < images; i++) {
  const { Q, P } = pose(DEBUT + i / IPS);
  for (let k = 0; k < n; k++) { // le corps suit ses os : moyenne des positions données par trois os au plus
    const v = [repos[k * 3], repos[k * 3 + 1], repos[k * 3 + 2]]; let p = [0, 0, 0];
    for (let q = k * 3; q < k * 3 + 3; q++) if (poids[q]) { const j = os[q], w = poids[q] / 255, a = plus(P[j], tourne(Q[j], moins(v, T[j]))); p = p.map((x, d) => x + w * a[d]); }
    ecrire(sortie, k, p);
  }
  P.forEach((p, j) => ecrire(sortie, n + j, p));
  fs.writeSync(f, new Uint8Array(sortie.buffer));
}
fs.closeSync(f);
fs.writeFileSync(path.join(dossier, 'corps.json'), JSON.stringify({ sommets: n, faces: m, articulations: T.length, images, debut: DEBUT, ips: IPS, assise: corps.assise }));
