// Un personnage dessiné, assis ou debout. Origine : milieu du bassin, sol à y = 430 ; 1 unité = 1 pixel à l'échelle 1.
import { TAU, bord, borne, galbe, membre, mele, ombre, plein, plier } from "./dessin.js";

const ENCRE = "#1c1147";

function main(c, x, y, angle, cote, eventail, peau, ombrePeau, eclat) {
  c.save(); c.translate(x, y); c.rotate(angle); c.scale(1, cote);
  // Doigts d'abord, paume ensuite. L'axe x va du poignet vers le bout des doigts.
  const doigt = (bx, by, a, l, e) => {
    const p = [bx + Math.cos(a) * l * 0.55, by + Math.sin(a) * l * 0.55], q = a + 0.28 * (1 - eventail);
    const f = membre([bx, by], p, [p[0] + Math.cos(q) * l * 0.5, p[1] + Math.sin(q) * l * 0.5], e, e, e * 0.82);
    c.lineWidth = 4; c.strokeStyle = ombrePeau; c.stroke(f); plein(c, f, peau);
  };
  const o = mele(0.05, 0.2, eventail);
  doigt(14, -20, -0.95 - 0.45 * eventail, 58, 21);
  doigt(54, 21, 1.75 * o, 46, 17); doigt(61, 8, 0.6 * o, 57, 18.5); doigt(62, -7, -0.6 * o, 61, 19); doigt(57, -21, -1.8 * o, 54, 18.5);
  const paume = galbe([[-14, -19], [10, -28], [48, -31], [68, -16], [70, 10], [54, 29], [14, 27], [-14, 18]]);
  plein(c, paume, peau); ombre(c, paume, ombrePeau, 14, 32, 58, 36, 0.8);
  c.restore();
}

function chaussure(c, x, y, sens, talon, L) {
  c.save(); c.translate(x, y); c.scale(sens, 1); c.rotate(-talon * 0.32); c.translate(0, -talon * 9);
  const semelle = new Path2D(); semelle.roundRect(-46, -20, 178, 27, [8, 16, 14, 10]);
  const haut = galbe([[-44, -18], [-46, -66], [-28, -92], [22, -92], [44, -66], [92, -52], [126, -34], [130, -16], [40, -14]], 0.9);
  plein(c, haut, L.chaussure); ombre(c, haut, L.chaussureO, -30, -12, 120, 62, 0.8);
  c.strokeStyle = L.lacet; c.lineWidth = 7; c.lineCap = "round";
  for (let i = 0; i < 3; i++) { c.beginPath(); c.moveTo(30 + i * 19, -76 + i * 9); c.lineTo(48 + i * 19, -48 + i * 6); c.stroke(); }
  plein(c, semelle, L.semelle);
  c.restore();
}

function chaise(c, L, derriere) {
  c.lineCap = "round"; c.lineJoin = "round";
  if (derriere) {
    const d = new Path2D(); d.roundRect(-178, -330, 356, 250, 84);
    c.strokeStyle = L.chaiseO; c.lineWidth = 25;
    for (const s of [-1, 1]) { c.beginPath(); c.moveTo(s * 118, 20); c.lineTo(s * 132, 418); c.stroke(); c.beginPath(); c.moveTo(s * 128, -110); c.lineTo(s * 118, 20); c.stroke(); }
    plein(c, d, L.chaise); ombre(c, d, L.chaiseO, 90, -90, 260, 200, 0.9); bord(c, d, "#ffffff", 7, 8, 0.35);
    return;
  }
  const s = new Path2D(); s.roundRect(-186, 14, 372, 48, 24);
  c.strokeStyle = L.chaise; c.lineWidth = 27;
  for (const k of [-1, 1]) { c.beginPath(); c.moveTo(k * 158, 40); c.lineTo(k * 186, 424); c.stroke(); }
  plein(c, s, L.chaise); ombre(c, s, L.chaiseO, 0, 70, 260, 50, 0.9);
}

function tete(c, L, P) {
  const k = P.tourne || 0; // le visage glisse un peu quand la tête tourne
  const dx = k * 16, crane = galbe([[-74, -40], [-58, -96], [0, -116], [58, -96], [74, -40], [72, 14], [50, 66], [0, 92], [-50, 66], [-72, 14]]);
  if (L.coiffure === "carre") {
    const h = galbe([[-104, 40], [-108, -40], [-84, -122], [0, -154], [84, -122], [108, -40], [104, 40], [78, 74], [-78, 74]], 0.95);
    plein(c, h, L.cheveux); ombre(c, h, L.cheveuxO, 40, 70, 150, 130, 0.9);
  } else if (L.coiffure === "afro") {
    const h = new Path2D(); h.arc(0, -62, 124, 0, TAU); plein(c, h, L.cheveux); ombre(c, h, L.cheveuxO, 50, 10, 150, 140, 0.9);
  } else if (L.coiffure === "chignon") {
    const h = new Path2D(); h.arc(4, -146, 44, 0, TAU); plein(c, h, L.cheveux); ombre(c, h, L.cheveuxO, 22, -128, 50, 50, 0.9);
  }
  for (const s of [-1, 1]) if (L.coiffure !== "carre") {
    const o = new Path2D(); o.ellipse(s * 76 - dx * 0.5, -8, 17, 25, 0, 0, TAU); plein(c, o, L.peau); ombre(c, o, L.peauO, s * 76, 0, 18, 26, 0.9);
    if (L.boucles) { c.fillStyle = L.boucles; c.beginPath(); c.arc(s * 80 - dx * 0.5, 34, 13, 0, TAU); c.fill(); }
  }
  plein(c, crane, L.peau); ombre(c, crane, L.peauO, 74, 60, 130, 150, 0.85);
  for (const s of [-1, 1]) ombre(c, crane, L.joue, dx + s * 47, 24, 34, 30, 0.75);
  if (L.barbe) {
    const b = galbe([[-76, -26], [-60, -6], [-52, 24], [-26 + dx, 20], [dx, 14], [26 + dx, 20], [52, 24], [60, -6], [76, -26], [80, 24], [58, 84], [0, 116], [-58, 84], [-80, 24]], 0.9);
    plein(c, b, L.cheveux); ombre(c, b, L.cheveuxO, 46, 104, 130, 80, 0.95);
  }
  // Bouche : grand sourire ouvert.
  const r = mele(0.55, 1, P.rire ?? 0.6), by = L.barbe ? 38 : 36, bouche = new Path2D();
  bouche.moveTo(dx - 33 * r, by); bouche.quadraticCurveTo(dx, by + 9, dx + 33 * r, by); bouche.bezierCurveTo(dx + 28 * r, by + 44 * r, dx - 28 * r, by + 44 * r, dx - 33 * r, by); bouche.closePath();
  plein(c, bouche, "#5b0f36"); c.save(); c.clip(bouche); c.fillStyle = "#ff6a7d"; c.beginPath(); c.ellipse(dx, by + 36 * r, 22 * r, 13 * r, 0, 0, TAU); c.fill(); c.fillStyle = "#fffaf0"; c.fillRect(dx - 40, by - 6, 80, 15 * r); c.restore();
  if (L.barbe) {
    const m = galbe([[dx, 13], [dx + 24, 12], [dx + 50, 26], [dx + 60, 24], [dx + 44, 43], [dx + 18, 41], [dx, 32], [dx - 18, 41], [dx - 44, 43], [dx - 60, 24], [dx - 50, 26], [dx - 24, 12]]);
    plein(c, m, L.cheveux); ombre(c, m, L.cheveuxO, dx + 20, 46, 60, 18, 0.7);
  }
  // Yeux rieurs, sourcils.
  c.lineCap = "round"; c.strokeStyle = ENCRE;
  const ouvert = P.yeux ?? 0;
  for (const s of [-1, 1]) {
    const x = dx * 1.2 + s * 32;
    if (ouvert > 0.5) { c.fillStyle = ENCRE; c.beginPath(); c.ellipse(x, -24, 8, 10.5, 0, 0, TAU); c.fill(); c.fillStyle = "#fff"; c.beginPath(); c.arc(x + 3, -28, 3, 0, TAU); c.fill(); }
    else { c.lineWidth = 7.5; c.beginPath(); c.arc(x, -15, 13, Math.PI * 1.13, Math.PI * 1.87); c.stroke(); }
    c.save(); c.strokeStyle = L.sourcil || L.cheveuxO; c.lineWidth = 10; c.beginPath(); c.moveTo(x - 17, -58 - 5 * r + (s < 0 ? 4 : 0)); c.quadraticCurveTo(x, -70 - 5 * r, x + 17, -58 - 5 * r + (s > 0 ? 4 : 0)); c.stroke(); c.restore();
  }
  if (L.lunettes) {
    for (const s of [-1, 1]) {
      const x = dx * 1.2 + s * 33, v = new Path2D(); v.arc(x, -22, 29, 0, TAU);
      c.save(); c.globalAlpha *= 0.1; c.fillStyle = "#fff"; c.fill(v); c.clip(v); c.globalAlpha *= 3; c.beginPath(); c.moveTo(x - 24, 8); c.lineTo(x + 6, -52); c.lineTo(x + 20, -52); c.lineTo(x - 10, 8); c.fill(); c.restore();
      c.strokeStyle = L.lunettes; c.lineWidth = 8; c.stroke(v);
      c.beginPath(); c.moveTo(x + s * 29, -26); c.lineTo(s * 74 - dx * 0.3, -28); c.stroke();
    }
    c.beginPath(); c.moveTo(dx * 1.2 - 5, -26); c.quadraticCurveTo(dx * 1.2, -32, dx * 1.2 + 5, -26); c.stroke();
  }
  // Nez.
  const n = galbe([[dx * 1.6 - 7, -20], [dx * 1.6 + 7, -20], [dx * 1.6 + 19, 6], [dx * 1.6 + 10, 18], [dx * 1.6 - 10, 18], [dx * 1.6 - 18, 6]]);
  plein(c, n, L.nez || L.peau); ombre(c, n, L.peauO, dx * 1.6 + 14, 16, 26, 26, 0.95);
  // Cheveux de devant.
  if (L.coiffure === "meche") {
    const h = galbe([[-80, -30], [-92, -84], [-70, -134], [-20, -160], [44, -166], [92, -136], [98, -92], [80, -30], [70, -66], [40, -92], [-10, -84], [-56, -92], [-68, -62]], 0.95);
    plein(c, h, L.cheveux); ombre(c, h, L.cheveuxO, 84, -80, 110, 80, 0.9);
    c.strokeStyle = L.cheveuxO; c.lineWidth = 5; c.globalAlpha *= 0.65;
    for (const [a, b, d] of [[-66, -104, 56], [-46, -122, 66], [-20, -140, 74]]) { c.beginPath(); c.moveTo(a, b + 10); c.quadraticCurveTo(a + 40, b - 16, a + d + 30, b - 4); c.stroke(); }
    c.globalAlpha /= 0.65;
  } else if (L.coiffure === "carre") {
    const h = galbe([[-80, -8], [-86, -70], [-50, -122], [10, -132], [70, -112], [88, -62], [82, -8], [66, -54], [30, -78], [-30, -58], [-62, -36]], 0.95);
    plein(c, h, L.cheveux); ombre(c, h, L.cheveuxO, 70, -60, 90, 70, 0.8);
  } else if (L.coiffure === "chignon" || L.coiffure === "court") {
    const h = galbe([[-78, -26], [-84, -80], [-50, -122], [0, -132], [50, -122], [84, -80], [78, -26], [62, -72], [0, -96], [-62, -72]], 0.95);
    plein(c, h, L.cheveux); ombre(c, h, L.cheveuxO, 70, -70, 80, 70, 0.9);
  }
}

/** Position des mains et du corps, partagée avec les rubans de lumière. */
export function squelette(P) {
  const debout = P.debout || 0, H = 440, bassin = [(P.hanche || 0), -debout * 215 + (P.rebond || 0)];
  const plie = (x, y) => { const u = -y / H, a = (P.penche || 0) * u; return [bassin[0] + (P.glisse || 0) * u * u + x * Math.cos(a) - y * Math.sin(a) * 0.5, bassin[1] + y * (1 + (P.etire || 0)) + x * Math.sin(a)]; };
  const bras = [-1, 1].map((s) => {
    const e = plie(s * 128, -372), m = s < 0 ? P.g : P.d;
    const but = [bassin[0] + m[0], bassin[1] + m[1]];
    // Le coude reste vers l'extérieur, main en haut comme main en bas ; entre les deux il pointe vers nous.
    const bas = (but[1] - e[1]) / (Math.hypot(but[0] - e[0], but[1] - e[1]) || 1);
    const { b, d } = plier(e, but, 205, 200, -s * borne((bas - 0.25) * 2.4, -1, 1));
    return { e, b, d, a: Math.atan2(d[1] - b[1], d[0] - b[0]) + (m[2] || 0) };
  });
  return { bassin, plie, bras };
}

export function personnage(c, L, P, lum = {}) {
  const { bassin, plie, bras } = squelette(P), debout = P.debout || 0;
  const g = lum?.gauche, dr = lum?.droite, force = lum?.force ?? 1;
  const eclairer = (f, e = 9) => { if (g) bord(c, f, g, e, 3, force); if (dr) bord(c, f, dr, -e, 3, force); };
  c.save(); c.lineJoin = "round";
  if (!P.buste) {
    if (!debout) { chaise(c, L, true); chaise(c, L, false); }
    // Jambes.
    for (const s of [-1, 1]) {
      const talon = (s < 0 ? P.tg : P.td) || 0, ecart = debout ? 74 + (P.ecart || 0) : 208 + (s < 0 ? P.gg || 0 : P.gd || 0);
      const h = [bassin[0] + s * 66, bassin[1] - 26], pied = [s * (debout ? ecart + 20 : 214), 430];
      const gen = debout ? [mele(h[0], pied[0], 0.5) + s * (12 + Math.max(0, bassin[1] + 215) * 1.1), mele(h[1], pied[1], 0.5)] : [s * ecart, 18 - talon * 24];
      const chev = [pied[0] - s * talon * 5, pied[1] - 92 - talon * 24];
      const jambe = (la, lb, ld, fin) => membre(gen, [mele(gen[0], fin[0], 0.5) + s * 5, mele(gen[1], fin[1], 0.5)], fin, la, lb, ld, 0.42, false);
      const nu = L.robe && !debout, mollet = jambe(nu ? 92 : 64, nu ? 78 : 56, 46, [chev[0], chev[1] + 18]);
      plein(c, mollet, L.robe ? L.peau : L.chaussette); ombre(c, mollet, L.robe ? L.peauO : L.chaussetteO, pied[0] + 30, 330, 60, 130, 0.8);
      if (L.robe) { eclairer(mollet, 6); }
      chaussure(c, pied[0], pied[1], s, talon, L);
      if (!L.robe) {
        const cuisse = membre(h, [mele(h[0], gen[0], 0.5), mele(h[1], gen[1], 0.5) - (debout ? 0 : 8)], gen, 158, 152, 138);
        const bas = [mele(gen[0], chev[0], 0.86), mele(gen[1], chev[1], 0.86)];
        const tibia = membre(gen, [mele(gen[0], bas[0], 0.5) + s * 6, mele(gen[1], bas[1], 0.5)], bas, 136, 116, 122, 0.42, false);
        if (debout) { const j = new Path2D(); j.addPath(cuisse); j.addPath(tibia); plein(c, j, L.pantalon); ombre(c, j, L.pantalonO, gen[0] + 50, gen[1] + 60, 100, 330, 0.85); eclairer(cuisse); eclairer(tibia); }
        else {
          plein(c, tibia, L.pantalon); ombre(c, tibia, L.pantalonO, gen[0] + 14, gen[1] + 78, 130, 92, 1); ombre(c, tibia, L.pantalonO, gen[0] + 66, 240, 62, 240, 0.8); eclairer(tibia);
          plein(c, cuisse, L.pantalon); ombre(c, cuisse, L.pantalonO, h[0], h[1] - 20, 150, 110, 0.9); ombre(c, cuisse, L.pantalonC, gen[0] - 10, gen[1] - 34, 92, 58, 0.9); eclairer(cuisse, 7);
        }
      }
    }
    if (L.robe) {
      const b = bassin, o = (P.glisse || 0) * 0.12;
      const j = debout ? galbe([[b[0] - 92, b[1] - 60], [b[0] + 92, b[1] - 60], [150, 60], [206 + o, 210], [70 + o, 232], [-70 + o, 232], [-206 + o, 210], [-150, 60]], 0.9)
        : galbe([[b[0] - 96, b[1] - 70], [b[0] + 96, b[1] - 70], [222, -46], [276, 30], [272 + o, 176], [150 + o, 196], [0 + o, 158], [-150 + o, 196], [-272 + o, 176], [-276, 30], [-222, -46]], 0.95);
      plein(c, j, L.robe); ombre(c, j, L.robeO, 60, 210, 330, 170, 0.95); ombre(c, j, L.robeO, 0, b[1] + 30, 70, 150, 0.6);
      c.save(); c.clip(j); c.fillStyle = L.pois; for (let i = -5; i <= 5; i++) for (let k = -2; k < 7; k++) { c.beginPath(); c.arc(i * 62 + (k & 1) * 31 + o, k * 46 + (debout ? -110 : -20) , 8.5, 0, TAU); c.fill(); } c.restore();
      eclairer(j, 10);
    }
  }
  // Cou, puis tronc.
  const T = (pts) => pts.map(([x, y]) => plie(x, y)), cb = plie(0, -400), ta = (P.penche || 0) * 0.9 + (P.tete || 0);
  const ct = [plie(0, -548)[0] + (P.tete || 0) * 34, plie(0, -548)[1] + (P.hoche || 0)];
  const cou = membre(cb, [mele(cb[0], ct[0], 0.5), mele(cb[1], ct[1], 0.5)], [ct[0], ct[1] + 40], 84, 74, 74);
  const tronc = galbe(T([[-98, 34], [-104, -110], [-124, -250], [-158, -350], [-118, -404], [-46, -424], [46, -424], [118, -404], [158, -350], [124, -250], [104, -110], [98, 34], [0, 46]]), 0.9);
  const haut = L.robe || L.haut, hautO = L.robeO || L.hautO;
  if (L.veste) {
    plein(c, tronc, L.haut); ombre(c, tronc, L.hautO, cb[0] + 14, cb[1] + 20, 96, 96, 0.8);
    if (L.rayures) { c.save(); c.clip(tronc); c.strokeStyle = L.rayures; c.lineWidth = 17; for (let y = -350; y < 40; y += 46) { const a = plie(-150, y), b = plie(0, y + 7), d = plie(150, y); c.beginPath(); c.moveTo(...a); c.quadraticCurveTo(...b, ...d); c.stroke(); } c.restore(); }
    for (const s of [-1, 1]) {
      const v = galbe(T([[s * 38, -432], [s * 118, -406], [s * 162, -350], [s * 130, -250], [s * 118, -110], [s * 126, 42], [s * 66, 58], [s * 40, 30], [s * 48, -120], [s * 66, -250]]), 0.85);
      plein(c, v, L.veste); ombre(c, v, L.vesteO, plie(s < 0 ? -52 : 150, -90)[0], plie(0, -90)[1], 78, 300, 0.85); eclairer(v, 8);
      const r = galbe(T([[s * 36, -436], [s * 78, -420], [s * 112, -300], [s * 82, -276], [s * 88, -248], [s * 52, -150], [s * 50, -260]]), 0.55);
      plein(c, r, L.revers); ombre(c, r, L.vesteO, plie(s * 60, -170)[0], plie(0, -170)[1], 70, 110, 0.7);
    }
  } else {
    plein(c, tronc, haut); ombre(c, tronc, hautO, plie(90, -110)[0], plie(0, -110)[1], 150, 330, 0.85);
    c.save(); c.clip(tronc);
    if (L.robe) { c.fillStyle = L.pois; for (let i = -3; i <= 3; i++) for (let k = 0; k < 11; k++) { const q = plie(i * 62 + (k & 1) * 31, -k * 46); c.beginPath(); c.arc(...q, 8.5, 0, TAU); c.fill(); } }
    else if (L.rayures) { c.strokeStyle = L.rayures; c.lineWidth = 20; for (const y of [-300, -262, -224]) { c.beginPath(); c.moveTo(...plie(-170, y)); c.quadraticCurveTo(...plie(0, y + 10), ...plie(170, y)); c.stroke(); } }
    c.restore(); eclairer(tronc, 9);
  }
  plein(c, cou, L.peau); ombre(c, cou, L.peauO, ct[0], ct[1] + 76, 70, 58, 1);
  if (L.col) { const h = plie(0, -462), k = membre(plie(0, -402), plie(0, -430), h, 116, 108, 100, 0.4, false); plein(c, k, L.col); ombre(c, k, hautO, h[0] + 30, h[1] + 30, 80, 60, 0.9); }
  if (L.collier) { c.fillStyle = L.collier; for (let i = -4; i <= 4; i++) { const q = plie(i * 14, -404 + 34 * (1 - (i / 4) ** 2)); c.beginPath(); c.arc(...q, 10, 0, TAU); c.fill(); } }
  c.save(); c.translate(...ct); c.rotate(ta); c.scale(1.14, 1.14); tete(c, L, P); c.restore();
  // Bras devant le corps.
  bras.forEach((b, i) => {
    const s = i ? 1 : -1, ux = Math.cos(b.a), uy = Math.sin(b.a), dir = Math.atan2(b.d[1] - b.b[1], b.d[0] - b.b[0]);
    const manche = L.veste || haut, mancheO = L.vesteO || hautO;
    main(c, b.d[0] + ux * 8, b.d[1] + uy * 8, b.a, s < 0 ? -1 : 1, s < 0 ? P.evg ?? 0.8 : P.evd ?? 0.8, L.peau, L.peauO);
    if (L.veste) { const p = membre([b.d[0] - Math.cos(dir) * 34, b.d[1] - Math.sin(dir) * 34], [b.d[0] - Math.cos(dir) * 15, b.d[1] - Math.sin(dir) * 15], b.d, 72, 72, 70, 0.4, false); plein(c, p, L.haut); }
    const fin = [b.d[0] - Math.cos(dir) * (L.veste ? 14 : 2), b.d[1] - Math.sin(dir) * (L.veste ? 14 : 2)];
    const f = membre(b.e, b.b, fin, 114, 98, 84, 0.4, false);
    plein(c, f, manche); ombre(c, f, mancheO, b.b[0] + 18, b.b[1] + 34, 110, 96, 0.9); ombre(c, f, mancheO, b.e[0] - s * 40, b.e[1] + 62, 60, 52, 0.45);
    eclairer(f, 8);
    if (L.robe) { c.strokeStyle = L.boucles; c.lineWidth = 12; const q = [b.d[0] - Math.cos(dir) * 6, b.d[1] - Math.sin(dir) * 6]; c.beginPath(); c.moveTo(q[0] - Math.sin(dir) * 40, q[1] + Math.cos(dir) * 40); c.lineTo(q[0] + Math.sin(dir) * 40, q[1] - Math.cos(dir) * 40); c.stroke(); }
  });
  c.restore();
}

export const TENUES = {
  andre: { peau: "#f2a97e", peauO: "#c9593f", joue: "#ff6f61", cheveux: "#fffaf0", cheveuxO: "#b9a8e8", sourcil: "#efe6ff", coiffure: "meche", barbe: true, lunettes: "#d9ff2e",
    veste: "#ffc21a", vesteO: "#f0641e", revers: "#ffd95a", haut: "#fff6e3", hautO: "#c9a7e8", rayures: "#ff3f78", pantalon: "#3148ff", pantalonO: "#1a1690", pantalonC: "#6f8bff",
    chaussette: "#d9ff2e", chaussetteO: "#4fc56a", chaussure: "#fffaf0", chaussureO: "#a99be6", semelle: "#ff3f78", lacet: "#3148ff", chaise: "#19d6c4", chaiseO: "#0a6f9e" },
  odette: { peau: "#8a4a35", peauO: "#4a1c33", joue: "#d9534f", cheveux: "#e9e4ff", cheveuxO: "#8f7fe0", sourcil: "#d9d0ff", coiffure: "carre", boucles: "#d9ff2e", collier: "#d9ff2e",
    robe: "#ff3f78", robeO: "#a3125f", pois: "#ffd0b8", chaussure: "#19d6c4", chaussureO: "#0a6f9e", semelle: "#fff6e3", lacet: "#fff6e3", chaise: "#ffc21a", chaiseO: "#f0641e" },
  marcel: { peau: "#5f3428", peauO: "#2f1230", joue: "#a8433f", cheveux: "#f4efff", cheveuxO: "#9a8ce0", coiffure: "court", barbe: true,
    haut: "#19d6c4", hautO: "#0a6f9e", rayures: "#fff6e3", col: "#19d6c4", pantalon: "#ff7a2f", pantalonO: "#b22a4a", pantalonC: "#ffb070", chaussette: "#fff6e3", chaussetteO: "#a99be6",
    chaussure: "#3148ff", chaussureO: "#1a1690", semelle: "#d9ff2e", lacet: "#fff6e3", chaise: "#ff3f78", chaiseO: "#a3125f" },
};
