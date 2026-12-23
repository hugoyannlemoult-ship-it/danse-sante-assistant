// Calcule le corps assis, image par image : node danseur.mjs dossier
// Le buste vient de la capture « gestea » ; les bras suivent une chorégraphie écrite ici : une vague lente, du coude aux doigts.
// Écrit dossier/corps.json, faces.bin, repos.bin et images.bin (sommets puis articulations, en dixièmes de millimètre, entiers 32 bits, z vers le haut).
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

export const IPS = 24, DEBUT = 8, FIN = 30.1, TEMPO = 0.6897, DANSE = 10.74, FINALE = 20.73;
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
  const vif = ss((t - DANSE + 0.4) / 1.2), leve = ss((t - FINALE) / 0.55), temps = (t - DANSE) / TEMPO;
  const v = temps * Math.PI * 2 / 3 + 0.3 * Math.sin(temps * Math.PI) * vif; // valse : une vague par mesure de trois temps, avec un élan sur chaque temps
  const rebond = Math.abs(Math.sin(temps * Math.PI)) * vif;
  // Il est assis au bord de la chaise, penché vers nous, dos droit et tête haute ; il s'incline, tourne et marque chaque temps autour du bassin.
  const calme = 1 - 0.75 * leve;
  const R = mul(axe(0.10 * vif * calme * Math.sin(v - 0.4), 0, 0, 1), mul(axe(0.26 * vif * calme * Math.sin(v * 0.5), 0, 1, 0), axe(0.36 - 0.04 * leve + 0.05 * vif * calme * Math.cos(v), 1, 0, 0))), bas = P[0];
  for (let j = 0; j < T.length; j++) if (!JAMBES.has(j)) { Q[j] = mul(R, Q[j]); P[j] = plus(bas, tourne(R, moins(P[j], bas))); P[j][1] += 0.014 * rebond * (P[j][1] - bas[1]) / 0.6; }
  for (const j of [5, 6]) Q[j] = mul(axe(-0.33 - 0.08 * leve, 1, 0, 0), Q[j]);
  // Les pieds battent la mesure, l'un après l'autre.
  [[12, 13, 14, 0], [20, 21, 22, 1]].forEach(([h, g, p, k]) => {
    const d = ((temps + k) % 2 + 2) % 2, haut = vif * (d > 1 ? Math.sin((d - 1) * Math.PI) ** 1.5 : 0) * (1 - 0.5 * leve);
    Q[h] = mul(axe((k ? 1 : -1) * 0.17, 0, 1, 0), mul(axe(-0.13 * haut, 1, 0, 0), Q[h])); // genoux rapprochés
    P[g] = plus(P[h], tourne(Q[h], moins(T[g], T[h])));
    P[p] = plus(P[g], tourne(Q[g], moins(T[p], T[g]))); Q[p] = mul(axe(0.25 * haut, 1, 0, 0), Q[p]);
  });
  for (const [s, e, c, p, d] of BRAS) {
    const f = v + (s > 0 ? 0 : mele(0, Math.PI, ss((temps - 3) / 3)) - mele(0, Math.PI, ss((temps - 9) / 3))); // ensemble, puis en réponse, puis ensemble
    const vague = (centre, ampleur, retard, repose, final) => mele(mele(repose, centre + ampleur * Math.sin(f - retard), vif), final + 0.07 * Math.sin(temps * Math.PI - retard), leve);
    const dir = (h, a) => tourne(R, [s * Math.cos(h) * Math.cos(a), Math.sin(h), Math.cos(h) * Math.sin(a)]);
    const devant = mele(1.0, 0.35 + 0.3 * Math.sin(f * 0.5 + 1), vif) * (1 - 0.7 * leve);
    const vers = [dir(vague(0.32, 0.62, 0, -1.05, 0.72), devant), dir(vague(0.78, 0.80, 0.65, -0.75, 1.10), devant * 0.8), dir(vague(0.80, 0.85, 1.2, -0.6, 1.15), devant * 0.5)];
    [[e, c], [c, p], [p, d]].forEach(([a, b], k) => { Q[a] = aligne(moins(T[b], T[a]), vers[k]); P[b] = plus(P[a], tourne(Q[a], moins(T[b], T[a]))); });
    Q[d] = Q[p];
  }
  return { Q, P };
}

const ecrire = (s, i, [x, y, z]) => { s[i * 3] = Math.round(x * 1e4); s[i * 3 + 1] = Math.round(-z * 1e4); s[i * 3 + 2] = Math.round(y * 1e4); };
const dossier = process.argv[2], images = Math.round((FIN - DEBUT) * IPS);
fs.mkdirSync(dossier, { recursive: true });
fs.writeFileSync(path.join(dossier, 'faces.bin'), new Uint8Array(Uint32Array.from(faces).buffer));
const debout = new Int32Array(n * 3); // corps au repos : sert à accrocher les cheveux
for (let k = 0; k < n; k++) ecrire(debout, k, repos.subarray(k * 3, k * 3 + 3));
fs.writeFileSync(path.join(dossier, 'repos.bin'), new Uint8Array(debout.buffer));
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
