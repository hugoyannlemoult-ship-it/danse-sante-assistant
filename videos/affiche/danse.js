// La chorégraphie : des poses posées sur les temps, reliées par des ressorts pour garder le poids et l'élan.
import { borne } from "./dessin.js";

export const BPM = 127, TEMPS = 60 / BPM, DUREE = 15;
const G = { genou: [-196, -14, 0.25], hanche: [-250, -150, 0] }, D = { genou: [196, -14, -0.25] };
// temps, main gauche, main droite (x, y, poignet), penché, glissé, tête, tourne, rire
const POSES = [
  [0, G.genou, D.genou, 0, 0, 0, 0, 0.3], [1, G.genou, D.genou, 0.03, 10, 0.09, 0.4, 0.3], [2, G.genou, D.genou, -0.03, -10, -0.09, -0.4, 0.3],
  [3, G.genou, D.genou, 0.04, 14, 0.1, 0.5, 0.5], [4, G.genou, [340, -560, 0.25], -0.05, -14, -0.12, 0.4, 0.6], [4.5, G.genou, [370, -540, 0.55], -0.05, -14, -0.06, 0.2, 0.6],
  [5, G.genou, [300, -580, -0.5], -0.05, -14, 0.08, -0.2, 0.6], [5.5, G.genou, [370, -540, 0.55], -0.05, -14, -0.06, 0.2, 0.8], [6, G.genou, [300, -580, -0.5], -0.04, -12, 0.08, -0.2, 0.9],
  [6.8, [-420, -330, 0], [420, -330, 0], 0, 0, 0, 0, 1], [7.75, [-26, -318, -0.55], [26, -318, 0.55], 0, 0, 0, 0, 1], [8.3, [-380, -640, 0], [380, -640, 0], 0, 0, 0, 0, 1],
  [9.6, [-460, -520, 0.2], [150, -745, -0.2], -0.16, -46, -0.14, -0.8, 1], [10.6, [-150, -745, 0.2], [460, -520, -0.2], 0.16, 46, 0.14, 0.8, 1],
  [11.6, [-470, -430, 0.3], [250, -690, -0.3], -0.18, -50, -0.16, -0.9, 1], [12.6, [-250, -690, 0.3], [470, -430, -0.3], 0.18, 50, 0.16, 0.9, 1],
  [13.6, [-350, -650, 0.3], [330, -110, 0.7], 0.12, 30, 0.12, -0.5, 1], [14.6, [-330, -110, -0.7], [350, -650, -0.3], -0.12, -30, -0.12, 0.5, 1],
  [15.6, [-250, -740, 0], [250, -740, 0], 0, 0, 0, 0, 1], [16.6, [-500, -360, -0.4], [500, -360, 0.4], 0, 0, 0.06, 0, 1],
  [17.6, [-430, -580, 0.2], [150, -745, -0.2], -0.17, -48, -0.15, -0.7, 1], [18.6, [-150, -745, 0.2], [430, -580, -0.2], 0.17, 48, 0.15, 0.7, 1],
  [19.6, [-430, -580, 0.2], [150, -745, -0.2], -0.17, -48, -0.15, -0.7, 1], [20.6, [-150, -745, 0.2], [430, -580, -0.2], 0.17, 48, 0.15, 0.7, 1],
  [21.6, [-350, -650, 0.3], [330, -110, 0.7], 0.12, 30, 0.12, -0.5, 1], [22.6, [-330, -110, -0.7], [350, -650, -0.3], -0.12, -30, -0.12, 0.5, 1],
  [23.2, [-230, -200, 0], [230, -200, 0], 0, 0, 0, 0, 1], [23.8, [-270, -760, 0], [270, -760, 0], 0, 0, 0, 0, 1],
  [25.6, [-380, -680, 0], [160, -730, 0], -0.13, -36, -0.12, -0.4, 1], [26.6, [-160, -730, 0], [380, -680, 0], 0.13, 36, 0.12, 0.4, 1],
  [27.6, [-380, -680, 0], [160, -730, 0], -0.13, -36, -0.12, -0.4, 1], [28.6, [-160, -730, 0], [380, -680, 0], 0.13, 36, 0.12, 0.4, 1],
  [29.6, [-440, -560, 0], [440, -560, 0], 0, 0, 0, 0, 1],
];

const N = 240, TABLE = (() => {
  const plat = (p) => [...p[1], ...p[2], ...p.slice(3)], raide = [15, 15, 11, 15, 15, 11, 10, 10, 9, 9, 8];
  const x = plat(POSES[0]), v = x.map(() => 0), sortie = [];
  let k = 0;
  for (let i = 0; i <= (DUREE + 2) * N; i++) {
    const b = i / N / TEMPS;
    while (k + 1 < POSES.length && POSES[k + 1][0] - 0.42 <= b) k++; // le geste part avant le temps pour arriver dessus
    const but = plat(POSES[k]);
    for (let j = 0; j < x.length; j++) { const w = raide[j], z = j % 3 === 2 && j < 6 ? 0.5 : 0.72; v[j] += (w * w * (but[j] - x[j]) - 2 * z * w * v[j]) / N; x[j] += v[j] / N; }
    sortie.push(x.slice());
  }
  return sortie;
})();

/** Coup sur chaque temps : 1 au temps, puis 0. */
export const coup = (t, vite = 7) => { const b = t / TEMPS; return Math.exp(-(b - Math.floor(b)) * vite * TEMPS * 2); };

/** Pose de la vedette (et de ses amis, avec un petit retard). */
export function pose(t, retard = 0) {
  const u = Math.max(0, t - retard), x = TABLE[Math.min(TABLE.length - 1, Math.round(u * N))], b = u / TEMPS;
  const tape = (d) => { const f = ((b + d) % 2 + 2) % 2; return f < 1 ? Math.sin(f * Math.PI) ** 0.7 : 0; };
  const r = Math.sin(b * Math.PI * 2 - 0.9);
  return {
    g: [x[0], x[1] + r * 7, x[2]], d: [x[3], x[4] + r * 7, x[5]], penche: x[6], glisse: x[7], tete: x[8], tourne: borne(x[9], -1, 1), rire: borne(x[10]),
    etire: 0.018 * Math.sin(b * Math.PI * 2 + 0.6), hoche: 7 * r, tg: tape(0), td: tape(1), gg: 8 * Math.sin(b * Math.PI), gd: 8 * Math.sin(b * Math.PI),
    yeux: b < 6.4 && !(b > 2.45 && b < 2.75) ? 1 : 0, evg: b < 6.4 ? 0.25 : 0.85, evd: b < 3.4 ? 0.25 : 0.85,
  };
}

/** Danse libre des gens du quartier : chacun son balancement. */
export function foule(t, i, debout = 1) {
  const b = t / TEMPS * Math.PI + i * 1.7, s = Math.sin(b), k = Math.sin(b * 0.5 + i), r = Math.abs(Math.cos(b));
  return {
    debout, hanche: 22 * s, rebond: 26 * (1 - r), penche: 0.1 * s, glisse: -26 * s, tete: 0.13 * s, tourne: k * 0.8, rire: 0.9, yeux: i % 3 === 0 ? 1 : 0,
    g: [-300 - 90 * k, -520 - 130 * s, 0.4 * s], d: [300 - 90 * k, -520 + 130 * s, 0.4 * s], tg: Math.max(0, s), td: Math.max(0, -s), evg: 0.8, evd: 0.8,
  };
}
