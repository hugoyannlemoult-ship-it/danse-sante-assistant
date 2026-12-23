// Calcule le corps assis, image par image : node danseur.mjs dossier
// Le buste vient de la capture « gestea » ; les bras suivent une chorégraphie écrite ici : une valse, de l'épaule aux doigts.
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
const point = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const moins = (a, b) => a.map((v, i) => v - b[i]), plus = (a, b) => a.map((v, i) => v + b[i]);
const aligne = (a, b) => { a = unite(a); b = unite(b); return unite([a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0], 1 + a[0] * b[0] + a[1] * b[1] + a[2] * b[2]]); };
const axe = (a, x, y, z) => { const s = Math.sin(a / 2); return [x * s, y * s, z * s, Math.cos(a / 2)]; };
const ss = u => { u = Math.min(1, Math.max(0, u)); return u * u * (3 - 2 * u); }, mele = (a, b, u) => a + (b - a) * u;

const BUSTE = [[1, 0], [2, 1], [3, 2], [4, 3], [5, 4], [6, 5], [7, 3], [15, 3], [8, 7], [16, 15]]; // articulation et celle qui la porte
const JAMBES = new Set([0, 1, 12, 13, 14, 20, 21, 22]), BRAS = [[1, 7, 8, 9, 10, 11], [-1, 15, 16, 17, 18, 19]]; // clavicule, épaule, coude, milieu de l'avant-bras, poignet
function pose(t) {
  const { Q, P } = squelette(corps, { mouvement: 'gestea', depart: 6 + (t - DEBUT) * 0.3, vitesse: 1, tour: 0, assis: true }, 0);
  // Colonne droite : de la capture, on ne garde qu'un cinquième du mouvement du buste et de la tête.
  for (const [j, p] of BUSTE) {
    const m = Q[j][3] < 0 ? -1 : 1; let q = Q[j].map((x, i) => 0.2 * m * x + (i === 3 ? 0.8 : 0)); const l = Math.hypot(...q);
    Q[j] = q.map(x => x / l); P[j] = plus(P[p], tourne(Q[p], moins(T[j], T[p])));
  }
  const vif = ss((t - DANSE + 0.4) / 1.2), leve = ss((t - FINALE) / 0.55), temps = (t - DANSE) / TEMPO;
  const v = temps * Math.PI * 2 / 3 + 0.3 * Math.sin(temps * Math.PI) * vif; // valse : une vague par mesure de trois temps, avec un élan sur chaque temps
  const rebond = Math.abs(Math.sin(temps * Math.PI)) * vif;
  // Il est assis au bord de la chaise, penché vers nous, dos droit et tête haute ; il s'incline, tourne et marque chaque temps autour du bassin.
  const calme = 1 - 0.75 * leve;
  const R = mul(axe(0.10 * vif * calme * Math.sin(v - 0.4), 0, 0, 1), mul(axe(0.26 * vif * calme * Math.sin(v * 0.5), 0, 1, 0), axe(0.09 - 0.05 * leve + 0.05 * vif * calme * Math.cos(v), 1, 0, 0))), bas = P[0];
  for (let j = 0; j < T.length; j++) if (!JAMBES.has(j)) { Q[j] = mul(R, Q[j]); P[j] = plus(bas, tourne(R, moins(P[j], bas))); P[j][1] += 0.014 * rebond * (P[j][1] - bas[1]) / 0.6; }
  for (const j of [5, 6]) Q[j] = mul(axe(-0.06 - 0.10 * leve, 1, 0, 0), Q[j]);
  // Les pieds battent la mesure, l'un après l'autre.
  [[12, 13, 14, 0], [20, 21, 22, 1]].forEach(([h, g, p, k]) => {
    const d = ((temps + k) % 2 + 2) % 2, haut = vif * (d > 1 ? Math.sin((d - 1) * Math.PI) ** 1.5 : 0) * (1 - 0.5 * leve);
    Q[h] = mul(axe((k ? 1 : -1) * 0.17, 0, 1, 0), mul(axe(-0.13 * haut, 1, 0, 0), Q[h])); // genoux rapprochés
    P[g] = plus(P[h], tourne(Q[h], moins(T[g], T[h])));
    P[p] = plus(P[g], tourne(Q[g], moins(T[p], T[g]))); Q[p] = mul(axe(0.25 * haut, 1, 0, 0), Q[p]);
  });
  // Des bras d'homme : la clavicule suit le bras levé, le coude ne plie que vers l'avant et le haut, l'avant-bras reste droit, le poignet accompagne à peine.
  for (const [s, k, e, c, p, d] of BRAS) {
    const f = v + (s > 0 ? 0 : mele(0, Math.PI, ss((temps - 3) / 3)) - mele(0, Math.PI, ss((temps - 9) / 3))); // ensemble, puis en réponse, puis ensemble
    const onde = (centre, ampleur, retard, repose, final) => mele(mele(repose, centre + ampleur * Math.sin(f - retard), vif), final + 0.05 * Math.sin(temps * Math.PI - retard), leve);
    const haut = onde(0.24, 0.58, 0, -1.05, 0.80), pli = onde(0.72, 0.46, 0.9, 1.15, 0.26), souple = onde(-0.05, 0.13, 1.7, 0.05, -0.06);
    const devant = mele(1.05, 0.30 + 0.18 * Math.sin(f * 0.5 + 1), vif) * (1 - 0.5 * leve);
    const leveEpaule = axe(s * 0.34 * ss((haut + 0.2) / 1.1), ...tourne(R, [0, 0, 1]));
    Q[k] = mul(leveEpaule, Q[k]); P[e] = plus(P[k], tourne(leveEpaule, moins(P[e], P[k])));
    const bras = tourne(R, [s * Math.cos(haut) * Math.cos(devant), Math.sin(haut), Math.cos(haut) * Math.sin(devant)]);
    const sens = tourne(R, [-s * 0.25, 0.85 * ss((haut + 0.9) / 0.8), 0.6]), n = unite(moins(sens, bras.map(x => x * point(sens, bras))));
    const avant = bras.map((x, i) => x * Math.cos(pli) + n[i] * Math.sin(pli));
    Q[e] = aligne(moins(T[c], T[e]), bras); P[c] = plus(P[e], tourne(Q[e], moins(T[c], T[e])));
    Q[c] = mul(aligne(tourne(Q[e], moins(T[d], T[c])), avant), Q[e]);
    Q[p] = Q[c]; P[p] = plus(P[c], tourne(Q[c], moins(T[p], T[c]))); P[d] = plus(P[c], tourne(Q[c], moins(T[d], T[c])));
    const pivot = unite([avant[1] * n[2] - avant[2] * n[1], avant[2] * n[0] - avant[0] * n[2], avant[0] * n[1] - avant[1] * n[0]]);
    Q[d] = mul(axe(souple, ...pivot), Q[c]);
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
