// Style « Peinture à l'huile » : la scène est repeinte touche par touche, au couteau.
import { mulberry, vnoise, TAU } from '../moteurs/lib-decoupe.js';
import { L, H, police, toile } from '../commun.js';
import { plan, SOLO, TRIO, habiller, colore, danser, ecrire, grain, decor } from '../base2d.js';

const E = 4, l = L / E, h = H / E; // la scène de référence est quatre fois plus petite
const TEINTES = habiller({ claire: '#c23a6b', marc: '#2c6fb0', odile: '#e5a32a' }, { jambe: '#33406b', chaise: '#7a4a28', chaussure: '#4a2430' });
for (const n of ['claire', 'odile']) TEINTES[n].jambe = TEINTES[n].peau;
const LUMIERES = [['#f7c56a', '#ee8a5a', '#9a6fae', '#4c8a6a', '#e9b65a'], ['#a9d3e8', '#f3dfae', '#e9a48a', '#5a9a5c', '#c9c05a'], ['#38408a', '#b8588a', '#f29a5a', '#2f5a6a', '#8a6fa0']];

export async function creer(textes) {
  await police('Playfair', 'Playfair.ttf');
  const ecran = toile(), ctx = ecran.getContext('2d'), base = toile(l, h), x = base.getContext('2d', { willReadFrequently: true }), masque = toile(l, h), M = masque.getContext('2d', { willReadFrequently: true });
  // Touches : position, sens, taille et écart de couleur fixés une fois pour toutes.
  const r = mulberry(31), touches = [], fines = [];
  for (let y = 0; y < H + 20; y += 25) for (let X = 0; X < L + 20; X += 30) touches.push([X + (r() - 0.5) * 26, y + (r() - 0.5) * 22, (vnoise(X / 260 + y / 700) - 0.5) * 2.6, 24 + r() * 20, 8 + r() * 6, (r() - 0.5) * 34]);
  touches.sort(() => r() - 0.5);
  for (let y = 560; y < 1780; y += 9) for (let X = 0; X < L; X += 13) fines.push([X + (r() - 0.5) * 10, y + (r() - 0.5) * 8, (r() - 0.5) * 0.9, 11 + r() * 8, 5 + r() * 3.5, (r() - 0.5) * 26]);
  const toileLin = decor(c => { c.drawImage(grain(L, H, 0.1, 5, 2), 0, 0); });
  function touche([X, y, a, long, large, ecart], d, sens = 0) {
    const i = (Math.min(h - 1, Math.max(0, y / E | 0)) * l + Math.min(l - 1, Math.max(0, X / E | 0))) * 4, c = [d[i] + ecart, d[i + 1] + ecart, d[i + 2] + ecart * 0.7], co = Math.cos(a + sens), si = Math.sin(a + sens);
    ctx.setTransform(co, si, -si, co, X, y);
    ctx.fillStyle = `rgb(${c[0] * 0.8 | 0},${c[1] * 0.78 | 0},${c[2] * 0.82 | 0})`; ctx.beginPath(); ctx.ellipse(1, 2.5, long, large, 0, 0, TAU); ctx.fill();
    ctx.fillStyle = `rgb(${c[0] | 0},${c[1] | 0},${c[2] | 0})`; ctx.beginPath(); ctx.ellipse(0, 0, long, large * 0.86, 0, 0, TAU); ctx.fill();
    ctx.fillStyle = `rgba(255,250,235,.17)`; ctx.fillRect(-long * 0.7, -large * 0.6, long * 1.3, 2);
  }
  return function dessine(t) {
    const { n } = plan(t), [c1, c2, c3, herbe, chemin] = LUMIERES[n], cran = Math.floor(t * 12) / 12;
    x.setTransform(1, 0, 0, 1, 0, 0); const d = x.createLinearGradient(0, 0, 0, 340); d.addColorStop(0, c1); d.addColorStop(0.62, c2); d.addColorStop(1, c3); x.fillStyle = d; x.fillRect(0, 0, l, h);
    x.fillStyle = '#fff2c4'; x.beginPath(); x.arc(n === 1 ? 210 : 135, 262 + t * 1.5, 34, 0, TAU); x.fill(); x.fillStyle = 'rgba(255,240,190,.35)'; x.beginPath(); x.arc(n === 1 ? 210 : 135, 262 + t * 1.5, 58, 0, TAU); x.fill();
    x.fillStyle = c3; x.beginPath(); x.moveTo(0, 345); for (let i = 0; i <= 27; i++) x.lineTo(i * 10, 318 - 26 * vnoise(i / 5 + 2)); x.lineTo(l, h); x.lineTo(0, h); x.fill(); x.fillStyle = herbe; x.fillRect(0, 345, l, h);
    x.fillStyle = chemin; x.beginPath(); x.ellipse(135, 420, 128, 44, 0, 0, TAU); x.fill();
    for (const [X, Y, R] of [[8, 270, 46], [262, 262, 42], [40, 300, 26], [238, 306, 22]]) { x.fillStyle = '#5a3a2c'; x.fillRect(X - 4, Y, 8, 100); x.fillStyle = n === 2 ? '#26485a' : '#5f9a4a'; x.beginPath(); x.arc(X, Y, R, 0, TAU); x.fill(); x.fillStyle = n === 1 ? '#a9c85a' : '#e0953a'; x.beginPath(); x.arc(X - R * 0.25, Y - R * 0.3, R * 0.55, 0, TAU); x.fill(); }
    M.setTransform(1, 0, 0, 1, 0, 0); M.clearRect(0, 0, l, h);
    for (const q of n ? TRIO : SOLO) { const e = [q[0], q[1] / E, (q[2] + 60) / E, q[3] / E]; x.fillStyle = 'rgba(50,35,60,.45)'; x.beginPath(); x.ellipse(e[1] + 8, e[2], e[3] * 0.55, e[3] * 0.06, 0, 0, TAU); x.fill(); danser(x, e, cran, colore(x, TEINTES)); danser(M, e, cran, (p, regle) => p !== 'visage' && M.fill(regle)); }
    const px = x.getImageData(0, 0, l, h).data, m = M.getImageData(0, 0, l, h).data;
    ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.drawImage(base, 0, 0, L, H); for (const q of touches) touche(q, px);
    for (const q of fines) { const i = (Math.min(h - 1, q[1] / E | 0) * l + Math.min(l - 1, Math.max(0, q[0] / E | 0))) * 4 + 3; if (m[i] > 120) touche(q, px, Math.PI / 2); }
    ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.save(); ctx.globalCompositeOperation = 'overlay'; ctx.drawImage(toileLin, 0, 0); ctx.restore();
    ecrire(ctx, t, textes, { titre: s => `800 ${s}px Playfair`, petit: s => `700 ${s}px Playfair`, couleur: ['#4a1d3a', '#23385e', '#fff1cf'], max: [140, 106, 150], y: [300, 260, 320], petite: 62,
      ligne: (c, tx, X, y, s, { n: k }) => { c.lineJoin = 'round'; c.lineWidth = 12; c.strokeStyle = ['rgba(255,226,160,.75)', 'rgba(255,248,224,.8)', 'rgba(40,36,96,.7)'][k]; c.strokeText(tx, X, y); c.fillText(tx, X, y); } });
    return ecran;
  };
}
