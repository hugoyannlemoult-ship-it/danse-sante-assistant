// Style « Fête de quartier » : une place de ville moderne en papier découpé, la nuit, avec des
// guirlandes, des néons et des spots de fête aux couleurs fluo. Les danseurs sont des ombres bleu
// nuit entourées d'un halo clair. Décors : rue en fête, marché de Noël, place avec grande roue.
import { hash, mulberry, TAU } from '../moteurs/lib-decoupe.js';
import { TEXTES, chargerPolice } from '../charte.js';
import { decorChoisi, sansTeinte, suivreTeinte } from '../variante.js';
import { L, H, DUREE, TEMPS, toile } from '../commun.js';
import { danser, ecrire, decor, grain, cercle, effacer } from '../base2d.js';
import { scene, visible, poserCouche } from '../mise-en-scene.js';

const CYAN = '#35e8ff', ROSE = '#ff4fcb', VERT = '#8dff6b', JAUNE = '#ffe45c', ORANGE = '#ff9a3d', ROUGE = '#ff4a55';
const NOEL = decorChoisi === 1, ROUE = decorChoisi === 2;
const FLUO = NOEL ? [ROUGE, JAUNE, VERT, CYAN] : [CYAN, ROSE, JAUNE, VERT];
const OMBRE = '#0a1238', HALO = '#dcecff', SOL = 1550; // SOL : où la place rejoint les stands
const LARGE = L + 300;

// --- Dessins au trait lumineux : enseignes des immeubles --------------------------------------
const ENSEIGNES = {
  note: x => { x.moveTo(-14, 26); x.lineTo(-14, -34); x.lineTo(30, -44); x.lineTo(30, 16); x.moveTo(-14, 26); x.ellipse(-26, 28, 13, 10, -0.3, 0, TAU); x.moveTo(30, 16); x.ellipse(18, 18, 13, 10, -0.3, 0, TAU); },
  coeur: x => { x.moveTo(0, 34); x.bezierCurveTo(-60, -6, -34, -48, 0, -18); x.bezierCurveTo(34, -48, 60, -6, 0, 34); },
  etoile: x => { for (let i = 0; i <= 10; i++) { const a = i / 10 * TAU - TAU / 4, r = i % 2 ? 17 : 40; x.lineTo(Math.cos(a) * r, Math.sin(a) * r); } },
  eclair: x => { x.moveTo(10, -42); x.lineTo(-20, 6); x.lineTo(2, 6); x.lineTo(-10, 42); x.lineTo(22, -10); x.lineTo(0, -10); x.closePath(); },
  flocon: x => { for (let i = 0; i < 6; i++) { const a = i / 6 * TAU, c = Math.cos(a), s = Math.sin(a); x.moveTo(0, 0); x.lineTo(c * 40, s * 40); for (const d of [-0.5, 0.5]) { x.moveTo(c * 24, s * 24); x.lineTo(c * 24 + Math.cos(a + d) * 15, s * 24 + Math.sin(a + d) * 15); } } },
};
function tube(x, couleur, e) { // un tube allumé, chemin déjà tracé
  x.lineCap = x.lineJoin = 'round'; x.shadowColor = couleur; x.shadowBlur = e * 5; x.strokeStyle = couleur; x.lineWidth = e; x.stroke(); x.stroke();
  x.shadowColor = 'transparent'; x.strokeStyle = 'rgba(255,255,255,.85)'; x.lineWidth = e * 0.35; x.stroke();
}
function enseigne(x, nom, cx, cy, s, couleur) { x.save(); x.translate(cx, cy); x.scale(s, s); x.beginPath(); ENSEIGNES[nom](x); tube(x, couleur, 6 / Math.sqrt(s)); x.restore(); }

// --- Couches de papier --------------------------------------------------------------------------
const ombrePortee = x => { x.shadowColor = 'rgba(5,10,45,.55)'; x.shadowBlur = 34; x.shadowOffsetY = -10; };
const sansOmbre = x => { x.shadowColor = 'transparent'; x.shadowBlur = x.shadowOffsetY = 0; };
// Une rangée d'immeubles modernes : toits plats, en pente ou en terrasse, façades vitrées.
function immeubles({ graine, base, haut, large, couleur, fenetres, enseignes = [] }) {
  return decor(x => {
    const r = mulberry(graine), tours = [];
    for (let g = -40; g < LARGE + 40;) { const l = large * (0.7 + 0.7 * r()); tours.push({ g, l, y: base - haut * (0.35 + 0.65 * r()), toit: Math.floor(r() * 4) }); g += l + 6; }
    x.beginPath();
    for (const { g, l, y, toit } of tours) {
      const p = [[0, 0], [0, l * 0.32], [-l * 0.2, 0], [0, 0]][toit];
      x.moveTo(g, H + 60); x.lineTo(g, y + p[0]); x.lineTo(g + l, y + p[1]); x.lineTo(g + l, H + 60); x.closePath();
      if (toit === 3) x.rect(g + l * 0.25, y - 46, l * 0.5, 60);
      if (toit === 0) x.rect(g + l * 0.7, y - 90, 5, 100);
    }
    ombrePortee(x); x.fillStyle = couleur; x.fill(); sansOmbre(x); x.strokeStyle = 'rgba(255,255,255,.22)'; x.lineWidth = 2.5; x.stroke();
    if (NOEL) for (const { g, l, y, toit } of tours) if (toit === 0 || toit === 3) { x.fillStyle = 'rgba(236,244,255,.9)'; x.beginPath(); x.roundRect(g - 4, y - 12, l + 8, 20, 10); x.fill(); }
    if (fenetres) for (const { g, l, y } of tours) {
      const n = Math.max(2, Math.floor(l / fenetres.pas)), e = l / n;
      for (let j = 0; y + 90 + j * fenetres.pas * 1.25 < base + 60; j++) for (let i = 0; i < n; i++) {
        const v = r(); if (v > fenetres.part) continue;
        sansTeinte(() => { x.fillStyle = v < 0.04 ? CYAN : v < 0.07 ? ROSE : '#ffd98a'; });
        x.globalAlpha = 0.45 + 0.5 * r(); x.fillRect(g + i * e + e * 0.24, y + 90 + j * fenetres.pas * 1.25, e * 0.52, fenetres.pas * 0.62);
      }
      x.globalAlpha = 1;
    }
    sansTeinte(() => enseignes.forEach(([nom, cx, cy, s, c]) => enseigne(x, nom, cx, cy, s, c)));
  }, LARGE, H);
}
// La place : stands à auvent rayé (ou chalets enneigés), puis le sol.
const place = () => decor(x => {
  const r = mulberry(5), l = 250;
  for (let i = 0; i < 5; i++) {
    const g = 10 + i * 278, y = SOL - 300 - 30 * r(), c = FLUO[i % FLUO.length];
    ombrePortee(x); x.fillStyle = '#172a78'; x.fillRect(g, y, l, SOL - y + 10); sansOmbre(x);
    sansTeinte(() => {
      const d = x.createLinearGradient(0, y + 60, 0, SOL - 90); d.addColorStop(0, '#fff0b8'); d.addColorStop(1, '#ff9d4a'); x.fillStyle = d; x.shadowColor = '#ffb860'; x.shadowBlur = 50; x.fillRect(g + 20, y + 70, l - 40, SOL - y - 165); sansOmbre(x);
      x.fillStyle = 'rgba(96,40,30,.55)'; for (let k = 0; k < 6; k++) { const h = 22 + 26 * r(); x.beginPath(); x.roundRect(g + 34 + k * 31, SOL - 95 - h, 20, h, 6); x.fill(); } // ce qui est à vendre
    });
    x.fillStyle = '#1d3390'; x.fillRect(g - 8, SOL - 96, l + 16, 16);
    if (NOEL) { // toit pointu enneigé
      ombrePortee(x); x.fillStyle = '#22388f'; x.beginPath(); x.moveTo(g - 26, y + 62); x.lineTo(g + l / 2, y - 95); x.lineTo(g + l + 26, y + 62); x.closePath(); x.fill(); sansOmbre(x);
      x.strokeStyle = '#eef5ff'; x.lineWidth = 26; x.lineCap = x.lineJoin = 'round'; x.beginPath(); x.moveTo(g - 20, y + 56); x.lineTo(g + l / 2, y - 92); x.lineTo(g + l + 20, y + 56); x.stroke();
      sansTeinte(() => { for (let k = 0; k < 9; k++) { const u = k / 8; x.fillStyle = x.shadowColor = FLUO[k % 4]; x.shadowBlur = 22; cercle(x, g - 6 + u * (l + 12), y + 78 + 10 * Math.sin(u * Math.PI * 4) ** 2, 7); x.fill(); } sansOmbre(x); });
    } else sansTeinte(() => { // auvent rayé fluo
      const n = 7, e = (l + 40) / n; x.shadowColor = c; x.shadowBlur = 26;
      for (let k = 0; k < n; k++) { x.fillStyle = k % 2 ? '#fdf6ff' : c; x.beginPath(); x.moveTo(g + 8 + k * (l - 16) / n, y); x.lineTo(g + 8 + (k + 1) * (l - 16) / n, y); x.lineTo(g - 20 + (k + 1) * e, y + 74); x.arc(g - 20 + (k + 0.5) * e, y + 74, e / 2, 0, Math.PI); x.closePath(); x.fill(); }
      sansOmbre(x); x.fillStyle = 'rgba(10,18,70,.28)'; x.fillRect(g - 20, y, l + 40, 96);
    });
  }
  const d = x.createLinearGradient(0, SOL, 0, H); d.addColorStop(0, NOEL ? '#8fa6e6' : '#3d55b8'); d.addColorStop(0.35, NOEL ? '#4d66bd' : '#22398f'); d.addColorStop(1, '#0c1850'); ombrePortee(x); x.fillStyle = d; x.fillRect(0, SOL, LARGE, H); sansOmbre(x);
  x.strokeStyle = 'rgba(255,255,255,.09)'; x.lineWidth = 3; // dallage en perspective
  for (let i = -14; i <= 14; i++) { x.beginPath(); x.moveTo(LARGE / 2 + i * 70, SOL); x.lineTo(LARGE / 2 + i * 260, H); x.stroke(); }
  for (const y of [1572, 1604, 1652, 1722, 1826]) { x.beginPath(); x.moveTo(0, y); x.lineTo(LARGE, y); x.stroke(); }
}, LARGE, H);
const sapin = () => sansTeinte(() => decor(x => {
  ombrePortee(x); x.fillStyle = '#12256b'; x.fillRect(185, 700, 30, 70);
  for (let k = 0; k < 6; k++) { const y = 60 + k * 105, l = 55 + k * 27; x.fillStyle = k % 2 ? '#17695f' : '#125a55'; x.beginPath(); x.moveTo(200, y - 20); x.quadraticCurveTo(200 + l * 0.4, y + 90, 200 + l, y + 135); x.quadraticCurveTo(200, y + 165, 200 - l, y + 135); x.quadraticCurveTo(200 - l * 0.4, y + 90, 200, y - 20); x.fill(); x.strokeStyle = 'rgba(238,245,255,.8)'; x.lineWidth = 7; x.beginPath(); x.moveTo(200 - l, y + 135); x.quadraticCurveTo(200, y + 165, 200 + l, y + 135); x.stroke(); }
  sansOmbre(x); sansTeinte(() => enseigne(x, 'etoile', 200, 42, 1, JAUNE));
}, 400, 780));
const point = couleur => sansTeinte(() => decor(x => { const d = x.createRadialGradient(50, 50, 0, 50, 50, 50); d.addColorStop(0, '#fff'); d.addColorStop(0.14, '#fff'); d.addColorStop(0.2, couleur); d.addColorStop(0.32, couleur + '66'); d.addColorStop(1, couleur + '00'); x.fillStyle = d; x.fillRect(0, 0, 100, 100); }, 100, 100));

export async function creer(textes) {
  await chargerPolice(); suivreTeinte(268);
  const ecran = toile(), ctx = ecran.getContext('2d'), petit = toile(L / 4, H / 4);
  const ciel = decor(x => { const d = x.createLinearGradient(0, 0, 0, H); d.addColorStop(0, '#0b1547'); d.addColorStop(0.45, '#2b3f9e'); d.addColorStop(0.8, '#7f86da'); x.fillStyle = d; x.fillRect(0, 0, L, H); const r = mulberry(3); for (let i = 0; i < 80; i++) { x.fillStyle = `rgba(255,248,220,${0.25 + r() * 0.55})`; cercle(x, r() * L, r() * 900, 1.5 + r() * 2.3); x.fill(); } });
  const loin = immeubles({ graine: 11, base: 1480, haut: 760, large: 125, couleur: '#5468c4', fenetres: { pas: 32, part: 0.3 } });
  const pres = immeubles({ graine: 23, base: 1500, haut: 640, large: 200, couleur: '#2c409b', fenetres: { pas: 44, part: 0.42 },
    enseignes: NOEL ? [['flocon', 640, 1175, 1.2, CYAN], ['flocon', 1190, 1165, 1, ROSE]] : [['note', 205, 1180, 1.35, ROSE], ['coeur', 660, 1200, 1.1, ROUGE], ['eclair', 1050, 1165, 1.3, CYAN], ['etoile', 1270, 1210, 1, JAUNE]] });
  const stands = place(), arbre = NOEL && sapin(), texture = grain(L, H, 0.045, 6, 2), points = FLUO.map(point), or = point('#ffc46b');

  // Deux guirlandes tendues entre les immeubles ; les ampoules s'allument à tour de rôle, en mesure.
  function guirlandes(c, t) {
    const dx = -c.x * 60, dy = (c.sol - 1650) * 0.12;
    for (const [k, y, creux, n] of [[0, 690, 150, 13], [1, 860, 190, 15]]) {
      const bord = i => { const u = i / (n - 1), pente = k ? 60 : -50; return [-80 + dx + u * (L + 160), y + dy + pente * (u - 0.5) + creux * 4 * u * (1 - u) * (1 + 0.03 * Math.sin(t * 0.9 + k))]; };
      ctx.strokeStyle = 'rgba(8,14,50,.85)'; ctx.lineWidth = 4; ctx.beginPath(); for (let i = 0; i < n; i += 0.25) ctx.lineTo(...bord(i)); ctx.stroke();
      for (let i = 0; i < n; i++) { const [x, h] = bord(i), vif = 0.62 + 0.38 * Math.max(0, Math.cos((t / TEMPS - i) * TAU / 3)), s = 92 * (0.8 + 0.35 * vif); ctx.globalAlpha = vif; ctx.drawImage(points[(i + k) % points.length], x - s / 2, h + 12 - s / 2, s, s); }
      ctx.globalAlpha = 1;
    }
  }
  // Spots de fête : faisceaux qui balaient la place, taches de couleur au sol.
  function spots(c, t) {
    ctx.save(); ctx.globalCompositeOperation = 'screen';
    const sol = Math.min(H + 100, c.sol + 20);
    [[-40, 0, 0], [L + 40, 1, 1.7], [260, 2, 3.1], [820, 3, 4.4]].forEach(([x, i, phase]) => {
      const vise = L / 2 + 430 * Math.sin(t * 0.55 + phase), y = 560, couleur = FLUO[i % FLUO.length];
      const d = ctx.createLinearGradient(x, y, vise, sol); d.addColorStop(0, couleur + '00'); d.addColorStop(0.25, couleur + '4c'); d.addColorStop(1, couleur + '0a'); ctx.fillStyle = d;
      ctx.beginPath(); ctx.moveTo(x - 8, y); ctx.lineTo(x + 8, y); ctx.lineTo(vise + 190, sol); ctx.lineTo(vise - 190, sol); ctx.closePath(); ctx.fill();
      ctx.save(); ctx.translate(vise, sol); ctx.scale(1, 0.24); const o = ctx.createRadialGradient(0, 0, 0, 0, 0, 270); o.addColorStop(0, couleur + '88'); o.addColorStop(0.6, couleur + '44'); o.addColorStop(1, couleur + '00'); ctx.fillStyle = o; cercle(ctx, 0, 0, 270); ctx.fill(); ctx.restore();
    });
    // Petits reflets de boule à facettes, sur le sol.
    for (let i = 0; i < 26; i++) { const x = ((hash(i) * 1300 + t * 46 * (i % 2 ? 1 : -1)) % 1300 + 1300) % 1300 - 110, u = hash(i + 50), y = SOL + 40 + u * 300 + (c.sol - 1650) * 0.5; ctx.fillStyle = FLUO[i % FLUO.length] + '66'; ctx.beginPath(); ctx.ellipse(x, y, 13 + 15 * u, 4 + 5 * u, 0, 0, TAU); ctx.fill(); }
    ctx.restore();
  }
  function grandeRoue(c, t) {
    const x = 760 - c.x * 60, y = 1010 + (c.sol - 1650) * 0.12, R = 330;
    ctx.strokeStyle = '#1b2c7c'; ctx.lineWidth = 16; ctx.beginPath(); ctx.moveTo(x - 170, 1560); ctx.lineTo(x, y); ctx.lineTo(x + 170, 1560); ctx.stroke();
    sansTeinte(() => {
      for (const [r, coul] of [[R, ROSE], [R * 0.82, CYAN]]) { cercle(ctx, x, y, r); ctx.strokeStyle = coul + '40'; ctx.lineWidth = 26; ctx.stroke(); ctx.strokeStyle = coul; ctx.lineWidth = 6; ctx.stroke(); }
      for (let i = 0; i < 12; i++) {
        const a = i / 12 * TAU + t * 0.16, cx = x + R * Math.cos(a), cy = y + R * Math.sin(a);
        ctx.strokeStyle = 'rgba(190,210,255,.5)'; ctx.lineWidth = 4; ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(cx, cy); ctx.stroke();
        ctx.fillStyle = FLUO[i % 4]; ctx.beginPath(); ctx.roundRect(cx - 24, cy + 4, 48, 40, [6, 6, 18, 18]); ctx.fill(); ctx.fillStyle = 'rgba(255,255,255,.75)'; ctx.fillRect(cx - 16, cy + 10, 32, 13);
        for (const f of [0.4, 0.62]) ctx.drawImage(points[(i + Math.floor(t / TEMPS)) % 4], x + R * f * Math.cos(a) - 22, y + R * f * Math.sin(a) - 22, 44, 44);
      }
    });
  }
  function neige(t, n, vite, taille, alpha) {
    ctx.fillStyle = `rgba(245,250,255,${alpha})`; ctx.beginPath();
    for (let i = 0; i < n; i++) { const v = 0.6 + 0.8 * hash(i + n), x = (hash(i * 3 + n) * 1180 + 40 * Math.sin(t * 0.7 + i)) - 50, y = (hash(i * 7 + n) * H + t * vite * v) % (H + 40) - 20, r = taille * v; ctx.moveTo(x + r, y); ctx.arc(x, y, r, 0, TAU); }
    ctx.fill();
  }
  // Les danseurs : un large halo clair, un liseré net, puis l'ombre bleu nuit.
  const contourner = k => () => { ctx.lineJoin = 'round'; ctx.strokeStyle = HALO; ctx.lineWidth = Math.min(0.034, 16 / k); ctx.stroke(); };
  const remplir = (x, couleur) => (partie, regle) => { x.fillStyle = couleur; x.fill(regle); };
  function danseurs(qui, t) {
    const presents = qui.filter(visible).map(([nom, x, y, k]) => [nom, x, y + 40, k]), p = effacer(petit);
    p.setTransform(0.25, 0, 0, 0.25, 0, 0); for (const d of presents) danser(p, d, t, remplir(p, HALO));
    ctx.save(); ctx.filter = 'blur(26px)'; ctx.globalAlpha = 0.95; ctx.drawImage(petit, 0, 0, L, H); ctx.filter = 'blur(9px)'; ctx.globalAlpha = 0.8; ctx.drawImage(petit, 0, 0, L, H); ctx.restore();
    for (const d of presents) {
      ctx.fillStyle = 'rgba(6,10,40,.45)'; ctx.beginPath(); ctx.ellipse(d[1], d[2] + 4, d[3] * 0.36, d[3] * 0.05, 0, 0, TAU); ctx.fill();
      danser(ctx, d, t, contourner(d[3])); danser(ctx, d, t, remplir(ctx, OMBRE));
    }
  }
  return function dessine(t) {
    const { camera: c, qui } = scene(t), avance = t / DUREE; ctx.drawImage(ciel, 0, 0);
    const [lx, ly, lr] = ROUE ? [235, 800, 120] : NOEL ? [760, 880, 230] : [540, 960, 330], x = lx - c.x * 40, y = ly - 30 * avance;
    const halo = ctx.createRadialGradient(x, y, lr * 0.8, x, y, lr * 2); halo.addColorStop(0, 'rgba(255,240,200,.5)'); halo.addColorStop(1, 'rgba(255,240,200,0)'); ctx.fillStyle = halo; ctx.fillRect(0, 0, L, H);
    ctx.fillStyle = '#fff3cf'; cercle(ctx, x, y, lr); ctx.fill(); ctx.fillStyle = 'rgba(236,205,140,.35)'; for (const [a, b, r] of [[-0.4, -0.3, 0.2], [0.35, 0.1, 0.13], [-0.1, 0.45, 0.24], [0.2, -0.55, 0.1]]) { cercle(ctx, x + a * lr, y + b * lr, r * lr); ctx.fill(); }
    poserCouche(ctx, loin, c, 14, -150);
    // Quelques lanternes montent, comme dans « Papier et lumière ».
    for (let i = 0; i < 8; i++) { const s = 0.5 + (i * 0.37 % 1) * 0.5, px = (i * 233 + 90) % L + 16 * Math.sin(t + i) - c.x * 60 * s, py = 1500 - ((t * 38 * s + i * 310) % 900); sansTeinte(() => { ctx.globalAlpha = 0.85; ctx.drawImage(or, px - 130 * s, py - 130 * s, 260 * s, 260 * s); ctx.globalAlpha = 1; ctx.fillStyle = i % 3 === 1 ? '#ff8a76' : '#ffd488'; ctx.beginPath(); ctx.roundRect(px - 24 * s, py - 36 * s, 48 * s, 72 * s, 14 * s); ctx.fill(); }); }
    if (ROUE) grandeRoue(c, t);
    poserCouche(ctx, pres, c, 7, -150);
    if (NOEL) neige(t, 90, 90, 4, 0.7);
    poserCouche(ctx, stands, c, 3, -150, SOL);
    sansTeinte(() => spots(c, t));
    if (NOEL) { const g = 60 - c.x * 130, h = 830 + (c.sol - 1650) * 0.2; ctx.drawImage(arbre, g, h); for (let i = 0; i < 34; i++) { const u = 0.12 + 0.85 * hash(i * 5), l = 25 + 150 * u, px = g + 200 + (hash(i * 9 + 2) * 2 - 1) * l * 0.85, py = h + 40 + u * 640, s = 46 * (0.7 + 0.45 * Math.max(0, Math.sin(t * 2.6 + i * 1.7))); ctx.drawImage(points[i % 4], px - s / 2, py - s / 2, s, s); } }
    sansTeinte(() => guirlandes(c, t));
    sansTeinte(() => danseurs(qui, t)); // l'ombre reste bleu nuit, quelle que soit la teinte
    if (NOEL) neige(t, 34, 190, 9, 0.8);
    ctx.drawImage(texture, 0, 0);
    ecrire(ctx, t, textes, { ...TEXTES, ligne: (x, l, px, py) => { x.shadowColor = 'rgba(8,14,60,.8)'; x.shadowBlur = 24; x.fillText(l, px, py); x.shadowColor = 'transparent'; } });
    return ecran;
  };
}
