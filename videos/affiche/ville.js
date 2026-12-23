// Le quartier la nuit : piste de danse lumineuse, immeubles modernes, balcons en fête, guirlandes, boule à facettes.
import { TAU, borne, elastique, galbe, hasard, mele, ombre, plein, sortie } from "./dessin.js";
import { personnage, TENUES } from "./personnage.js";
import { foule } from "./danse.js";

const FLUO = ["#ff2f92", "#19e6d2", "#d9ff2e", "#ff7a2f", "#8f5bff"];
const teinte = (base, o) => ({ ...base, ...o });
const { andre, odette, marcel } = TENUES;
/** Tous les voisins : mêmes dessins, autres peaux, cheveux et couleurs. */
export const VOISINS = [
  teinte(marcel, { peau: "#ffc29c", peauO: "#d9685a", joue: "#ff7f70", barbe: false, cheveux: "#5a2350", cheveuxO: "#2a0f38", haut: "#8f5bff", hautO: "#3f1d9c", col: null, rayures: null, pantalon: "#19d6c4", pantalonO: "#0a6f9e" }),
  teinte(odette, { peau: "#f2a97e", peauO: "#c9593f", coiffure: "chignon", cheveux: "#ff7a2f", cheveuxO: "#b22a4a", robe: "#19d6c4", robeO: "#0a6f9e", pois: "#d9ff2e", collier: null, boucles: "#ff3f78" }),
  teinte(marcel, { barbe: false, coiffure: "afro", cheveux: "#2a1238", cheveuxO: "#12061f", haut: "#ffc21a", hautO: "#f0641e", col: null, rayures: "#ff3f78", pantalon: "#ff3f78", pantalonO: "#a3125f", boucles: "#19e6d2" }),
  teinte(odette, { peau: "#c97b52", peauO: "#7d3340", coiffure: "carre", cheveux: "#3a1746", cheveuxO: "#190a2b", robe: "#d9ff2e", robeO: "#3fb56a", pois: "#3148ff", collier: "#ff3f78" }),
  teinte(andre, { peau: "#a86446", peauO: "#5f2738", barbe: true, coiffure: "court", cheveux: "#2f1540", cheveuxO: "#12061f", sourcil: "#12061f", lunettes: null, veste: "#ff3f78", vesteO: "#a3125f", revers: "#ff7fa6", rayures: null, pantalon: "#5a35d6", pantalonO: "#2a1490" }),
  teinte(odette, { peau: "#ffd0b0", peauO: "#de7a68", coiffure: "chignon", cheveux: "#f4efff", cheveuxO: "#9a8ce0", robe: "#ff7a2f", robeO: "#b22a4a", pois: "#fff6e3", collier: "#19e6d2", lunettes: "#3148ff" }),
];

const lueurs = new Map();
export function lueur(c, couleur, x, y, r, a = 1) {
  if (!lueurs.has(couleur)) {
    const o = new OffscreenCanvas(256, 256), k = o.getContext("2d"), g = k.createRadialGradient(128, 128, 0, 128, 128, 128);
    for (let i = 0; i <= 10; i++) g.addColorStop(i / 10, `color-mix(in srgb, ${couleur} ${100 * (1 - i / 10) ** 2.2}%, transparent)`);
    k.fillStyle = g; k.fillRect(0, 0, 256, 256); lueurs.set(couleur, o);
  }
  c.save(); c.globalCompositeOperation = "screen"; c.globalAlpha *= a; c.drawImage(lueurs.get(couleur), x - r, y - r, 2 * r, 2 * r); c.restore();
}

export function ciel(c, cam, t) {
  const g = c.createLinearGradient(0, 0, 0, cam.horizon + 60);
  g.addColorStop(0, "#130a4a"); g.addColorStop(0.45, "#3a1390"); g.addColorStop(0.78, "#a11d9a"); g.addColorStop(1, "#ff5a6e");
  c.fillStyle = g; c.fillRect(0, 0, 1080, 1920);
  const h = hasard(3); c.fillStyle = "#fff3d6";
  for (let i = 0; i < 70; i++) { const x = h() * 1080, y = h() * 800, r = 1 + h() * 1.8; c.globalAlpha = 0.25 + 0.6 * Math.abs(Math.sin(t * 1.4 + i)); c.beginPath(); c.arc(x, y, r, 0, TAU); c.fill(); }
  c.globalAlpha = 1;
}

/** Faisceaux de projecteurs qui balaient le ciel. */
export function faisceaux(c, cam, t, a) {
  c.save(); c.globalCompositeOperation = "screen";
  [[-1500, 0, 0.35], [-600, 1, -0.2], [600, 2, 0.2], [1500, 4, -0.35]].forEach(([x, k, base], i) => {
    const p = cam.p(x, 430, 2600), an = -Math.PI / 2 + base + 0.32 * Math.sin(t * 0.9 + i * 1.6), L = 1900, e = 0.085;
    const g = c.createRadialGradient(p[0], p[1], 0, p[0], p[1], L);
    g.addColorStop(0, FLUO[k]); g.addColorStop(1, "transparent"); c.globalAlpha = 0.42 * a; c.fillStyle = g;
    c.beginPath(); c.moveTo(...p); c.lineTo(p[0] + Math.cos(an - e) * L, p[1] + Math.sin(an - e) * L); c.lineTo(p[0] + Math.cos(an + e) * L, p[1] + Math.sin(an + e) * L); c.fill();
  });
  c.restore();
}

/** Tours du fond, simples et colorées. */
const TOURS = [
  [-1900, 900, 2500, 3300, "#4a1fa8", "#2a0f78", 0], [1250, 900, 2900, 3300, "#53209e", "#2a0f78", 1], [-820, 620, 1900, 2700, "#7a22b0", "#3b1388", 2],
  [330, 560, 2300, 2700, "#6a1fb4", "#33107f", 3], [-250, 480, 1450, 3000, "#a32aa8", "#5a1690", 4], [900, 560, 1500, 2300, "#5b1fae", "#2c0f7c", 5], [-1500, 640, 1500, 2300, "#5b1fae", "#2c0f7c", 6],
];
export function tours(c, cam, t, naissance) {
  [...TOURS].sort((a, b) => b[3] - a[3]).forEach(([x, l, h, d, coul, coulO, n]) => {
    const u = elastique((t - naissance - n * 0.07) / 1.1); if (u <= 0) return;
    const k = cam.k(d), [px, py] = cam.p(x, 430, d);
    c.save(); c.translate(px, py); c.scale(k, k * u);
    const f = new Path2D(); f.roundRect(0, -h, l, h + 40, n % 3 === 0 ? [l / 2, l / 2, 0, 0] : n % 3 === 1 ? [0, 260, 0, 0] : [24, 24, 0, 0]);
    plein(c, f, coul); ombre(c, f, coulO, l, -h * 0.35, l * 1.1, h * 0.75, 0.9); ombre(c, f, "#ff5a9a", 0, 0, l * 1.2, 900, 0.55);
    c.clip(f);
    const al = hasard(50 + n), nx = Math.floor(l / 105), pas = l / nx;
    for (let j = 0; j < h / 130 - 1; j++) for (let i = 0; i < nx; i++) {
      const v = al(), q = al(); if (v < 0.3) continue;
      const allume = borne((t - naissance - 0.4 - q * 1.6) * 6); 
      c.globalAlpha = 0.18 + allume * (v > 0.62 ? 0.8 : 0.2); c.fillStyle = v > 0.94 ? "#19e6d2" : v > 0.88 ? "#ff7fb0" : "#ffd27a";
      c.beginPath(); c.roundRect(i * pas + 24, -h + 170 + j * 130, pas - 48, 78, 8); c.fill();
    }
    c.restore();
  });
}

/** Immeubles du premier rang : à chaque balcon, un voisin qui danse. */
const L_BAIE = 330, H_ETAGE = 470;
const IMMEUBLES = [{ x: -560, sens: -1, d: 620, coul: "#2f36d8", coulO: "#1a1382", dalle: "#7f8bff", n: 0 }, { x: 560, sens: 1, d: 620, coul: "#c22a8c", coulO: "#5e1277", dalle: "#ff8fc0", n: 1 }];
export function immeubles(c, cam, t, naissance, fete) {
  for (const m of IMMEUBLES) {
    const u = elastique((t - naissance - 0.25 - m.n * 0.16) / 1.1); if (u <= 0) continue;
    const k = cam.k(m.d), [px, py] = cam.p(m.x, 430, m.d), l = 3 * L_BAIE + 60, h = 5 * H_ETAGE + 120 + m.n * H_ETAGE * 0;
    c.save(); c.translate(px, py); c.scale(k * m.sens, k * u);
    const f = new Path2D(); f.roundRect(0, -h, l, h + 20, [150, 0, 0, 0]);
    plein(c, f, m.coul); ombre(c, f, m.coulO, l * 0.9, -h * 0.5, l, h * 0.8, 0.95); ombre(c, f, "#ff9a5a", 0, 0, 520, 760, 0.6);
    for (let e = 0; e < 5; e++) for (let i = 0; i < 3; i++) {
      const n = e * 3 + i + m.n * 15, x = 40 + i * L_BAIE, y = -H_ETAGE * (e + 1) + 40, al = hasard(n + 90), q = al(), v = al();
      const a = borne((t - fete - q * 2.3) * 7), b = new Path2D(); b.roundRect(x, y, L_BAIE - 50, 330, [e === 0 ? 120 : 22, e === 0 ? 120 : 22, 6, 6]);
      plein(c, b, "#1b0f5e");
      if (a <= 0) continue;
      const fond = ["#ffc21a", "#ff7a2f", "#19e6d2", "#ff5fa0", "#b58bff", "#d9ff2e"][Math.floor(v * 6)];
      c.save(); c.clip(b); c.globalAlpha = a; c.fillStyle = fond; c.fillRect(x, y, L_BAIE, 340);
      ombre(c, b, "#7a1fa0", x + 140, y + 350, 260, 190, 0.55);
      if (k * u > 0.16) {
        const w = VOISINS[(i * 2 + e * 3 + (i > 1 ? 1 : 0) + m.n * 1 + 1) % 6], z = 0.52, s = elastique((t - fete - q * 2.3 - 0.1) / 0.7);
        c.save(); c.translate(x + (L_BAIE - 50) / 2, y + 412 + 420 * (1 - s)); c.scale(z * m.sens, z); personnage(c, w, { ...foule(t, n + 1, 0), buste: true }); c.restore();
      }
      c.restore();
    }
    for (let e = 1; e < 5; e++) { // balcons : dalle et garde-corps
      const y = -H_ETAGE * (e + 1) + 40;
      c.fillStyle = m.dalle; c.beginPath(); c.roundRect(-46, y + 330, l + 60, 26, 10); c.fill();
      c.strokeStyle = m.dalle; c.lineWidth = 9; c.beginPath(); c.moveTo(-40, y + 238); c.lineTo(l, y + 238); c.stroke();
      c.lineWidth = 5; c.beginPath(); for (let i = 0; i < 27; i++) { c.moveTo(-34 + i * 40, y + 238); c.lineTo(-34 + i * 40, y + 330); } c.stroke();
    }
    c.restore();
  }
}

/** Piste de danse en carreaux de lumière, en vraie perspective. */
export function piste(c, cam, t, temps, naissance) {
  const h = cam.p(0, 430, 6000)[1], g = c.createLinearGradient(0, h, 0, 1920);
  g.addColorStop(0, "#7a1f9e"); g.addColorStop(0.35, "#2b1288"); g.addColorStop(1, "#160a55"); c.fillStyle = g; c.fillRect(0, h, 1080, 1920 - h);
  const T = 250, b = t / temps, n = Math.floor(b), f = b - n;
  for (let j = 7; j >= -5; j--) for (let i = -8; i < 8; i++) {
    const z = j * T - 40, x = i * T; if (cam.D + z < 130) continue;
    const u = sortie((t - naissance - Math.hypot(i + 0.5, j) * 0.07) / 0.5); if (u <= 0) continue;
    const e = 9 + (1 - u) * 110, q = [cam.p(x + e, 430, z + e), cam.p(x + T - e, 430, z + e), cam.p(x + T - e, 430, z + T - e), cam.p(x + e, 430, z + T - e)];
    const al = (m) => hasard((i + 20) * 131 + (j + 20) * 17 + m * 977)(), v = al(n), av = al(n - 1);
    const fort = Math.max(v > 0.6 ? Math.min(1, f * 9) * (1 - 0.45 * f) : 0, av > 0.6 ? 0.55 * (1 - f) : 0);
    const coul = FLUO[Math.floor((v > 0.6 ? v - 0.6 : Math.max(0, av - 0.6)) * 12.49)] || FLUO[0];
    const p = new Path2D(); q.forEach((s, m) => (m ? p.lineTo(...s) : p.moveTo(...s))); p.closePath();
    c.globalAlpha = u; plein(c, p, (i + j) & 1 ? "#2a1a9c" : "#34209f"); c.globalAlpha = 1;
    if (fort > 0.02) { // le carreau s'allume plein, puis sa lumière se resserre
      const w = (T / 2 - e) * Math.min(1, fort * 1.25), r = [[-w, -w], [w, -w], [w, w], [-w, w]].map(([a, d]) => cam.p(x + T / 2 + a, 430, z + T / 2 + d));
      const o = new Path2D(); r.forEach((s) => o.lineTo(...s)); o.closePath(); c.globalAlpha = u; plein(c, o, coul); c.globalAlpha = 1;
    }
  }
}

/** Guirlandes d'ampoules tendues entre les immeubles. */
export function guirlandes(c, cam, t, naissance, coupT) {
  [[-1000, -1250, 1000, -1420, 560, 420], [-1000, -1560, 1000, -1330, 420, 380], [-760, -1010, 760, -960, 260, 300]].forEach(([x1, y1, x2, y2, d, creux], n) => {
    const u = sortie((t - naissance - 0.5 - n * 0.15) / 0.8); if (u <= 0) return;
    const k = cam.k(d), pt = (s) => cam.p(mele(x1, x2, s) + 14 * Math.sin(t * 1.3 + n + s * 4), mele(y1, y2, s) + creux * 4 * s * (1 - s) * mele(1.7, 1, u) - 500 * (1 - u), d);
    c.strokeStyle = "#1b0d55"; c.lineWidth = 7 * k; c.beginPath(); for (let i = 0; i <= 30; i++) c.lineTo(...pt(i / 30)); c.stroke();
    for (let i = 1; i < 19; i++) {
      const [x, y] = pt(i / 19), co = ["#ffd27a", "#ff5fa0", "#19e6d2", "#d9ff2e"][(i + n) % 4], a = u * ((i + Math.floor(t / 0.47244)) % 2 ? 1 : 0.62);
      c.fillStyle = co; c.beginPath(); c.ellipse(x, y + 26 * k, 19 * k, 24 * k, 0, 0, TAU); c.fill(); lueur(c, co, x, y + 26 * k, 105 * k, 0.75 * a);
      c.fillStyle = "#fff8e6"; c.globalAlpha = a; c.beginPath(); c.arc(x - 4 * k, y + 22 * k, 8 * k, 0, TAU); c.fill(); c.globalAlpha = 1;
    }
  });
}

/** Boule à facettes. */
export function boule(c, cam, t, naissance) {
  const u = elastique((t - naissance - 0.35) / 1.4); if (u <= 0) return;
  const d = 300, k = cam.k(d), [x, y] = cam.p(0, mele(-2300, -1010, u), d), R = 150 * k;
  c.strokeStyle = "#c9b8ff"; c.lineWidth = 6 * k; c.beginPath(); c.moveTo(x, y - R); c.lineTo(x, y - 3000 * k); c.stroke();
  lueur(c, "#c9a8ff", x, y, R * 3, 0.65);
  const s = new Path2D(); s.arc(x, y, R, 0, TAU); plein(c, s, "#6b4be0"); c.save(); c.clip(s);
  const M = 9;
  for (let j = 0; j < M; j++) {
    const a0 = (j / M - 0.5) * Math.PI, a1 = ((j + 1) / M - 0.5) * Math.PI, n = Math.max(6, Math.round(20 * Math.cos((a0 + a1) / 2)));
    for (let i = 0; i < n; i++) {
      const b0 = (i / n) * TAU + t * 0.8, b1 = b0 + TAU / n * 0.9; if (Math.cos((b0 + b1) / 2) < 0) continue;
      const f = Math.sin(i * 12.9 + j * 78.2 + Math.floor(t * 5 + i * 0.37)) * 0.5 + 0.5;
      c.fillStyle = f > 0.86 ? "#ffffff" : f > 0.68 ? "#d9ff2e" : f > 0.5 ? "#ff5fa0" : f > 0.32 ? "#19e6d2" : f > 0.16 ? "#a98bff" : "#4527b8";
      c.beginPath(); for (const [a, b] of [[a0, b0], [a0, b1], [a1 - 0.03, b1], [a1 - 0.03, b0]]) c.lineTo(x + R * Math.cos(a) * Math.sin(b), y + R * Math.sin(a)); c.fill();
    }
  }
  ombre(c, s, "#2a1490", x + R * 0.75, y + R * 0.75, R * 1.2, R * 1.2, 0.85); c.restore();
  for (let i = 0; i < 3; i++) { const a = t * 1.1 + i * 2.1, q = Math.max(0, Math.sin(a * 2)) ** 6, ex = x + Math.cos(i * 2.4) * R * 0.6, ey = y + Math.sin(i * 1.7 - 0.8) * R * 0.6, L = 95 * k * q; c.fillStyle = "#fff"; c.beginPath(); c.moveTo(ex, ey - L); c.quadraticCurveTo(ex, ey, ex + L, ey); c.quadraticCurveTo(ex, ey, ex, ey + L); c.quadraticCurveTo(ex, ey, ex - L, ey); c.quadraticCurveTo(ex, ey, ex, ey - L); c.fill(); }
}

export function confettis(c, t, debut) {
  if (t < debut) return;
  const h = hasard(21), u = t - debut;
  for (let i = 0; i < 230; i++) {
    const cote = i % 2 ? 1 : -1, x0 = 540 + cote * 600, y0 = 1250 + h() * 200, vx = -cote * (250 + h() * 900), vy = -(900 + h() * 1500), q = h(), r = h(), e = 11 + h() * 17, f = 1.7;
    const a = (1 - Math.exp(-f * u)) / f, x = x0 + vx * a + 34 * Math.sin(u * 3 + i), y = y0 + vy * a + 235 * (u - a) * (0.8 + q * 0.7), s = Math.cos(u * (5 + 6 * q) + i);
    if (y > 1960) continue;
    c.save(); c.translate(x, y); c.rotate(r * 6 + u * (q - 0.5) * 5); c.scale(1, s); c.fillStyle = [...FLUO, "#ffc21a", "#fff6e3"][i % 7];
    if (i % 3) c.fillRect(-e / 2, -e, e, e * 2); else { c.beginPath(); c.arc(0, 0, e * 0.7, 0, TAU); c.fill(); }
    c.restore();
  }
}
