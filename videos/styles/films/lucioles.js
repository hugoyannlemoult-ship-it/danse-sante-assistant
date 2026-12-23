// Style « Lucioles » : des points de lumière se rassemblent et deviennent des danseurs.
import { eio, clamp, mulberry, lerp, vnoise, TAU } from '../moteurs/lib-decoupe.js';
import { TEXTES, chargerPolice } from '../charte.js';
import { sansTeinte, suivreTeinte } from '../variante.js';
import { L, H, COUPES, toile } from '../commun.js';
import { plan, SOLO, DIAGONALE, TRIO, contour, ecrire, decor, cercle } from '../base2d.js';

const NOMBRE = 1100, COULEURS = ['#ffe9a3', '#ffb3a6', '#c6bfff'] // dorées, et les deux couleurs du logo en clair;

export async function creer(textes) {
  await chargerPolice(); suivreTeinte(262);
  const ecran = toile(), ctx = ecran.getContext('2d'), r = mulberry(17);
  const nuit = decor(x => { const d = x.createLinearGradient(0, 0, 0, H); d.addColorStop(0, '#0b0f36'); d.addColorStop(0.6, '#1d2a6b'); d.addColorStop(1, '#141c4a'); x.fillStyle = d; x.fillRect(0, 0, L, H); for (let i = 0; i < 260; i++) { x.fillStyle = `rgba(225,235,255,${0.15 + r() * 0.5})`; cercle(x, r() * L, r() * 1300, 0.8 + r() * 1.7); x.fill(); } });
  const herbe = decor(x => { for (let k = 0; k < 3; k++) { x.fillStyle = ['#131a4a', '#0d1238', '#080b26'][k]; x.beginPath(); x.moveTo(0, H); for (let i = 0; i <= 54; i++) x.lineTo(i * 20, 1650 + k * 60 - 60 * Math.sin(i / 54 * Math.PI + k * 0.5)); x.lineTo(L, H); x.fill(); for (let i = 0; i < 240; i++) { const p = r() * L, y = 1660 + k * 60 - 60 * Math.sin(p / L * Math.PI + k * 0.5), h = 24 + r() * 56; x.beginPath(); x.moveTo(p - 4, y + 12); x.quadraticCurveTo(p, y - h / 2, p + (r() - 0.5) * 34, y - h); x.quadraticCurveTo(p + 4, y - h / 2, p + 5, y + 12); x.fill(); } } });
  const lueurs = sansTeinte(() => COULEURS.map(c => decor(x => { const d = x.createRadialGradient(32, 32, 0, 32, 32, 32); d.addColorStop(0, '#fff'); d.addColorStop(0.13, c); d.addColorStop(0.3, c + '55'); d.addColorStop(1, c + '00'); x.fillStyle = d; x.fillRect(0, 0, 64, 64); }, 64, 64)));
  const mouches = Array.from({ length: NOMBRE }, (_, i) => ({ v: r(), f: r() * TAU, s: 0.6 + r() * 0.8, x: r() * L, y: 640 + r() * 1080, c: i % 3, d: r() }));
  const libre = (m, t) => [m.x + 90 * Math.sin(t * 0.7 * m.s + m.f), m.y + 70 * Math.cos(t * 0.9 * m.s + m.f * 2)];
  // Place d'une luciole sur les danseurs d'un plan : réparties le long des contours.
  const cible = (qui, traces, m, i) => { const pts = traces[i % qui.length], p = pts[Math.min(pts.length - 1, Math.floor((Math.floor(i / qui.length) + 0.5) / Math.ceil(NOMBRE / qui.length) * pts.length))]; return [p[0] + 5 * Math.cos(m.f), p[1] + 5 * Math.sin(m.f)]; };
  return function dessine(t) {
    const { n, u } = plan(t); ctx.drawImage(nuit, 0, 0);
    const qui = [SOLO, DIAGONALE, TRIO][n].map(d => [d[0], d[1], d[2] + (n === 1 ? -20 : 50), d[3]]), traces = qui.map(d => contour(d, t));
    ctx.fillStyle = 'rgba(255,214,130,.07)'; for (const p of traces) { ctx.beginPath(); p.forEach(q => ctx.lineTo(...q)); ctx.fill(); }
    ctx.drawImage(herbe, 0, 0); ctx.save(); ctx.globalCompositeOperation = 'lighter';
    const reste = (n === 0 ? COUPES.message : n === 1 ? COUPES.fin - COUPES.message : 99) - u;
    mouches.forEach((m, i) => {
      // Elles se posent en début de plan et s'envolent juste avant la coupe.
      const pose = n === 0 ? eio((u + 1.05 - m.d * 0.5) / 0.9) : eio((u - m.d * 0.5) / 0.9), envol = eio((0.55 - reste + m.d * 0.15) / 0.5), k = Math.min(pose, 1 - envol) * (i % 9 === 0 ? 0 : 1);
      const a = libre(m, t), b = cible(qui, traces, m, i), x = lerp(a[0], b[0], k), y = lerp(a[1], b[1], k), taille = (n ? 15 : 26) * m.s * (0.75 + 0.35 * Math.sin(t * 5 * m.s + m.f));
      ctx.globalAlpha = 0.45 + 0.55 * k; ctx.drawImage(lueurs[m.c], x - taille, y - taille, taille * 2, taille * 2);
    }); ctx.restore();
    ecrire(ctx, t, textes, { ...TEXTES,
      ligne: (c, l, x, y) => { c.shadowColor = 'rgba(255,205,110,.8)'; c.shadowBlur = 26; c.fillText(l, x, y); } });
    return ecran;
  };
}
