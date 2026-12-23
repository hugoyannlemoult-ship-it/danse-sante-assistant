// Style « Lucioles » : des points de lumière se rassemblent et deviennent des danseurs.
import { eio, mulberry, lerp, TAU } from '../moteurs/lib-decoupe.js';
import { TEXTES, chargerPolice } from '../charte.js';
import { decorChoisi, sansTeinte, suivreTeinte } from '../variante.js';
import { L, H, toile } from '../commun.js';
import { grandsContours, danser, ecrire, decor, cercle } from '../base2d.js';
import { scene, visible, poserCouche } from '../mise-en-scene.js';

const NOMBRE = 1700, COULEURS = ['#ffe9a3', '#ffb3a6', '#c6bfff'] // dorées, et les deux couleurs du logo en clair;

export async function creer(textes) {
  await chargerPolice(); suivreTeinte(262);
  const ecran = toile(), ctx = ecran.getContext('2d'), r = mulberry(17);
  const nuit = decor(x => { const d = x.createLinearGradient(0, 0, 0, H); d.addColorStop(0, '#0b0f36'); d.addColorStop(0.6, '#1d2a6b'); d.addColorStop(1, '#141c4a'); x.fillStyle = d; x.fillRect(0, 0, L, H); for (let i = 0; i < 260; i++) { x.fillStyle = `rgba(225,235,255,${0.15 + r() * 0.5})`; cercle(x, r() * L, r() * 1300, 0.8 + r() * 1.7); x.fill(); } });
  const herbe = decor(x => { for (let k = 0; k < 3; k++) { x.fillStyle = ['#131a4a', '#0d1238', '#080b26'][k]; x.beginPath(); x.moveTo(0, H); for (let i = 0; i <= 54; i++) x.lineTo(i * 20, 1650 + k * 60 - 60 * Math.sin(i / 54 * Math.PI + k * 0.5)); x.lineTo(L, H); x.fill(); for (let i = 0; i < 240; i++) { const p = r() * L, y = 1660 + k * 60 - 60 * Math.sin(p / L * Math.PI + k * 0.5), h = 24 + r() * 56; x.beginPath(); x.moveTo(p - 4, y + 12); x.quadraticCurveTo(p, y - h / 2, p + (r() - 0.5) * 34, y - h); x.quadraticCurveTo(p + 4, y - h / 2, p + 5, y + 12); x.fill(); } } });
  // Le ciel : étoiles seules, croissant de lune, ou étoiles filantes.
  const astre = [null, (x, c) => { const px = 850 - c.x * 40, py = 750, d = x.createRadialGradient(px, py, 60, px, py, 420); d.addColorStop(0, 'rgba(255,236,190,.3)'); d.addColorStop(1, 'rgba(255,236,190,0)'); x.fillStyle = d; x.fillRect(0, 0, L, H); x.fillStyle = '#ffe9b8'; x.beginPath(); x.arc(px, py, 92, 0.9, 5.1); x.arc(px + 48, py - 26, 84, 4.75, 1.25, true); x.fill(); },
    (x, c, t) => { for (let i = 0; i < 6; i++) { const v = (t - i * 2.1 - 0.4) / 0.9; if (v < 0 || v > 1) continue; const px = 150 + (i * 397) % 700 + 460 * v, py = 640 + (i * 211) % 260 + 170 * v, g = x.createLinearGradient(px, py, px - 260, py - 96); g.addColorStop(0, `rgba(255,248,225,${Math.sin(Math.PI * v)})`); g.addColorStop(1, 'rgba(255,248,225,0)'); x.strokeStyle = g; x.lineWidth = 5; x.lineCap = 'round'; x.beginPath(); x.moveTo(px, py); x.lineTo(px - 260, py - 96); x.stroke(); } }][decorChoisi];
  const lueurs = sansTeinte(() => COULEURS.map(c => decor(x => { const d = x.createRadialGradient(32, 32, 0, 32, 32, 32); d.addColorStop(0, '#fff'); d.addColorStop(0.13, c); d.addColorStop(0.3, c + '55'); d.addColorStop(1, c + '00'); x.fillStyle = d; x.fillRect(0, 0, 64, 64); }, 64, 64)));
  const mouches = Array.from({ length: NOMBRE }, (_, i) => ({ v: r(), f: r() * TAU, s: 0.6 + r() * 0.8, x: r() * L, y: 640 + r() * 1080, c: i % 3, d: r() }));
  const libre = (m, t) => [m.x + 90 * Math.sin(t * 0.7 * m.s + m.f), m.y + 70 * Math.cos(t * 0.9 * m.s + m.f * 2)];
  // Les danseurs d'un plan et leurs contours ; chaque luciole y garde sa place d'une image à l'autre.
  const troupe = s => s.qui.map(d => ({ d, points: visible(d) ? grandsContours(d, s.t).flat() : null }));
  const cible = (danseurs, m, i) => {
    const { d, points } = danseurs[i % danseurs.length]; if (!points) return null;
    const p = points[Math.floor(points.length * ((Math.floor(i / danseurs.length) + 0.5) / Math.ceil(NOMBRE / danseurs.length)))], flou = 0.012 * d[3];
    return [p[0] + flou * Math.cos(m.f), p[1] + flou * Math.sin(m.f), d[3]];
  };
  return function dessine(t) {
    const s = { ...scene(t, 20), t }, ici = troupe(s), c = s.camera;
    // À une coupe, les lucioles quittent les danseurs du plan d'avant pour dessiner les suivants.
    const vol = Math.min(0.75, s.duree * 0.3), passage = s.plan && s.u < vol * 1.4, avant = passage ? troupe({ ...scene(t, 20, s.plan - 1), t }) : null;
    ctx.drawImage(nuit, 0, 0); if (astre) astre(ctx, c, t);
    ctx.fillStyle = 'rgba(255,214,130,.07)'; if (!passage) for (const { d } of ici) if (visible(d)) danser(ctx, d, t, (partie, regle) => ctx.fill(regle));
    poserCouche(ctx, herbe, c, 1.5); ctx.save(); ctx.globalCompositeOperation = 'lighter';
    mouches.forEach((m, i) => {
      const a = libre(m, t), seule = i % 11 === 0, b = seule ? null : cible(ici, m, i);
      let k = b ? 1 : 0, [x, y] = b ?? a, taille = b ? b[2] * 0.05 : 15;
      if (passage && !seule) {
        const p = eio((s.u / vol - m.d * 0.4)), de = cible(avant, m, i) ?? a, ecart = Math.sin(Math.PI * p);
        // En chemin, elles s'éparpillent un peu, comme un essaim.
        x = lerp(de[0], x, p) + (a[0] - x) * 0.35 * ecart; y = lerp(de[1], y, p) + (a[1] - y) * 0.35 * ecart; k = 1 - 0.5 * ecart; taille = lerp((de[2] ?? 300) * 0.05, taille, p);
      }
      taille = Math.min(21, Math.max(10, taille)) * m.s * (0.75 + 0.35 * Math.sin(t * 5 * m.s + m.f));
      ctx.globalAlpha = 0.45 + 0.55 * k; ctx.drawImage(lueurs[m.c], x - taille, y - taille, taille * 2, taille * 2);
    }); ctx.restore();
    ecrire(ctx, t, textes, { ...TEXTES,
      ligne: (c, l, x, y) => { c.shadowColor = 'rgba(255,205,110,.8)'; c.shadowBlur = 26; c.fillText(l, x, y); } });
    return ecran;
  };
}
