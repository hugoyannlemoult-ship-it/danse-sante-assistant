// Style « Craie » : tableau vert, traits de craie qui se dessinent puis dansent.
import { clamp, eo, vnoise, mulberry, TAU } from '../moteurs/lib-decoupe.js';
import { L, H, police, toile } from '../commun.js';
import { plan, SOLO, DIAGONALE, TRIO, danser, contour, tracer, ecrire, decor, nuages, grain, effacer } from '../base2d.js';

const CRAIES = { claire: '#ffd9ec', marc: '#a9dcff', odile: '#ffe48a' };

export async function creer(textes) {
  await police('Cabin Sketch', 'CabinSketch.ttf', '700');
  const ecran = toile(), ctx = ecran.getContext('2d'), a = toile(), usure = grain(L, H, 0.95, 4, 3), fin = grain(L, H, 0.8, 6, 2);
  // La craie ne marque que les bosses du tableau : on perce le trait avec un grain.
  const creux = decor(x => { x.globalAlpha = 0.24; x.drawImage(usure, 0, 0); x.drawImage(fin, 0, 0); });
  const tableau = decor(x => {
    x.fillStyle = '#8a5a34'; x.fillRect(0, 0, L, H); for (let i = 0; i < 60; i++) { x.fillStyle = `rgba(60,30,10,${0.05 + (i % 5) * 0.02})`; x.fillRect(0, i * 34, L, 6 + i % 9); }
    x.fillStyle = '#27483d'; x.fillRect(38, 38, L - 76, H - 96); x.save(); x.beginPath(); x.rect(38, 38, L - 76, H - 96); x.clip(); x.globalAlpha = 0.16; x.drawImage(nuages(L, H, 5, [4, 9]), 0, 0); x.globalAlpha = 0.07; x.fillStyle = '#fff'; const r = mulberry(4);
    for (let i = 0; i < 16; i++) { x.save(); x.translate(r() * L, r() * H); x.rotate(-0.4 + r() * 0.5); x.filter = 'blur(22px)'; x.fillRect(-300, -40, 600, 80 + r() * 50); x.restore(); } x.restore();
    x.strokeStyle = 'rgba(0,0,0,.35)'; x.lineWidth = 8; x.strokeRect(38, 38, L - 76, H - 96);
  });
  return function dessine(t) {
    const { n, u } = plan(t), A = effacer(a), cran = Math.floor(t * 8), tremble = i => (vnoise(i / 7 + cran * 13.7) - 0.5) * 3.4; ctx.drawImage(tableau, 0, 0);
    const qui = [SOLO, DIAGONALE, TRIO][n]; A.lineCap = A.lineJoin = 'round';
    qui.forEach((d, i) => {
      const f = n === 1 ? eo((u - i * 0.6) / 1.1) : n === 0 ? 0.8 + 0.2 * eo(u / 0.8) : 1; if (f <= 0) return;
      const pts = contour(d, t, 12).map(([x, y], j) => [x + tremble(j), y + tremble(j + 400)]); A.strokeStyle = CRAIES[d[0]]; A.lineWidth = n ? 12 : 16; tracer(A, pts, 0, pts.length * f); A.stroke();
      // Vêtement hachuré à plat de craie.
      A.save(); A.globalAlpha = 0.75 * clamp(f * 2 - 1); danser(A, d, t, (p, r) => { if (!['robe', 'haut'].includes(p)) return; A.save(); A.clip(r); A.strokeStyle = CRAIES[d[0]]; A.lineWidth = 0.022; for (let k = -30; k < 40; k++) { A.beginPath(); A.moveTo(-0.7, k * 0.045); A.lineTo(0.7, k * 0.045 + 0.75); A.stroke(); } A.restore(); }, 12); A.restore();
      A.strokeStyle = '#f4f1e6'; A.lineWidth = 7; A.beginPath(); for (let k = 0; k <= 20; k++) A.lineTo(d[1] - d[3] * 0.6 * f + k / 20 * d[3] * 1.2 * f, d[2] + 14 + tremble(k * 9)); A.stroke();
    });
    // Notes de musique et flèches de pas.
    A.fillStyle = A.strokeStyle = '#fff3c4'; const notes = n === 1 ? [[770, 800, 1], [150, 1400, 0.8], [900, 1640, 0.9]] : [[150, 760, 1], [930, 850, 1.1], [905, 1240, 0.8]];
    notes.forEach(([x, y, s], i) => { const b = 12 * Math.sin(t * 4.19 + i * 2); A.save(); A.translate(x, y + b); A.scale(s, s); A.rotate(0.1 * Math.sin(t * 2 + i)); A.lineWidth = 8; A.beginPath(); A.ellipse(0, 0, 24, 17, -0.4, 0, TAU); A.fill(); A.beginPath(); A.moveTo(21, -6); A.lineTo(21, -98); A.quadraticCurveTo(60, -80, 54, -44); A.stroke(); A.restore(); });
    ecrire(A, t, textes, { titre: s => `700 ${s}px "Cabin Sketch"`, petit: s => `700 ${s}px "Cabin Sketch"`, couleur: '#fbf8ec', mode: 'trace', ligne: (c, l, x, y) => { c.strokeStyle = '#fbf8ec'; c.lineWidth = 3; c.strokeText(l, x, y); c.fillText(l, x, y); }, y: [310, 270, 330], largeur: 880, max: [146, 112, 152], petite: 70 });
    A.globalAlpha = 1; A.globalCompositeOperation = 'destination-out'; A.drawImage(creux, 0, 0); ctx.drawImage(a, 0, 0);
    return ecran;
  };
}
