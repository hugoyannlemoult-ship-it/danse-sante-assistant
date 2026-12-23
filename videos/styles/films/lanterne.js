// Style « Papier et lumière » : couches de papier découpé éclairées par l'arrière, lanternes et pleine lune.
import { vnoise, eio, mulberry, TAU } from '../moteurs/lib-decoupe.js';
import { TEXTES, chargerPolice } from '../charte.js';
import { sansTeinte, suivreTeinte } from '../variante.js';
import { L, H, DUREE, toile } from '../commun.js';
import { plan, SOLO, TRIO, uni, danser, ecrire, decor, grain, cercle } from '../base2d.js';

export async function creer(textes) {
  await chargerPolice(); suivreTeinte(262);
  const ecran = toile(), ctx = ecran.getContext('2d'), LARGE = L + 300;
  const ciel = decor(x => { const d = x.createLinearGradient(0, 0, 0, H); d.addColorStop(0, '#0f1f56'); d.addColorStop(0.6, '#3f64b8'); d.addColorStop(1, '#a9c0ea'); x.fillStyle = d; x.fillRect(0, 0, L, H); const r = mulberry(3); for (let i = 0; i < 90; i++) { x.fillStyle = `rgba(255,248,220,${0.3 + r() * 0.6})`; cercle(x, r() * L, r() * 1100, 1.5 + r() * 2.5); x.fill(); } });
  // Chaque couche porte une ombre douce sur celle du dessous et une tranche éclairée.
  const couche = (base, haut, g, couleur, sapins) => decor(x => {
    x.beginPath(); x.moveTo(-60, H + 60); for (let i = 0; i <= 70; i++) x.lineTo(i * 20 - 20, base - haut * vnoise(i / 14 + g)); x.lineTo(LARGE + 60, H + 60); x.closePath();
    const r = mulberry(g * 7 + 1);
    if (sapins) for (let i = 0; i < 26; i++) { const px = i * 54 + r() * 30, py = base - haut * vnoise((px + 20) / 20 / 14 + g) + 16, h = 70 + r() * 90; x.moveTo(px - h * 0.28, py); x.lineTo(px, py - h); x.lineTo(px + h * 0.28, py); x.closePath(); }
    x.shadowColor = 'rgba(5,10,45,.6)'; x.shadowBlur = 34; x.shadowOffsetY = -12; x.fillStyle = couleur; x.fill(); x.shadowColor = 'transparent'; x.strokeStyle = 'rgba(255,255,255,.28)'; x.lineWidth = 3; x.stroke();
  }, LARGE, H);
  const couches = [couche(1220, 340, 2, '#5c7fd0'), couche(1390, 270, 9, '#3f5fb4', true), couche(1540, 170, 17, '#28438f'), couche(1690, 60, 31, '#16276a')];
  const devant = couche(1900, 130, 44, '#0b1440', true), texture = grain(L, H, 0.05, 6, 2);
  const lueur = decor(x => { const d = x.createRadialGradient(200, 200, 0, 200, 200, 200); d.addColorStop(0, 'rgba(255,205,120,.9)'); d.addColorStop(0.3, 'rgba(255,170,80,.35)'); d.addColorStop(1, 'rgba(255,150,60,0)'); x.fillStyle = d; x.fillRect(0, 0, 400, 400); }, 400, 400);
  function lanterne(x, y, s, rouge) {
    ctx.drawImage(lueur, x - 200 * s, y - 200 * s, 400 * s, 400 * s);
    ctx.fillStyle = rouge ? '#ff7a66' : '#ffce7a'; ctx.beginPath(); ctx.moveTo(x - 30 * s, y - 46 * s); ctx.quadraticCurveTo(x, y - 66 * s, x + 30 * s, y - 46 * s); ctx.lineTo(x + 23 * s, y + 42 * s); ctx.lineTo(x - 23 * s, y + 42 * s); ctx.closePath(); ctx.fill();
    ctx.fillStyle = rouge ? '#ee2730' : '#ff9c45'; ctx.fillRect(x - 23 * s, y + 34 * s, 46 * s, 9 * s);
  }
  return function dessine(t) {
    const { n, u } = plan(t), derive = t / DUREE; ctx.drawImage(ciel, 0, 0);
    const ly = [1010, 960, 1060][n], lr = [430, 330, 380][n];
    const halo = ctx.createRadialGradient(540, ly, lr * 0.8, 540, ly, lr * 2); halo.addColorStop(0, 'rgba(255,240,200,.55)'); halo.addColorStop(1, 'rgba(255,240,200,0)'); ctx.fillStyle = halo; ctx.fillRect(0, 0, L, H);
    ctx.fillStyle = '#fff3cf'; cercle(ctx, 540, ly, lr); ctx.fill(); ctx.fillStyle = 'rgba(236,205,140,.35)'; for (const [a, b, c] of [[-0.4, -0.3, 0.2], [0.35, 0.1, 0.13], [-0.1, 0.45, 0.24], [0.2, -0.55, 0.1]]) { cercle(ctx, 540 + a * lr, ly + b * lr, c * lr); ctx.fill(); }
    couches.slice(0, 3).forEach((c, i) => ctx.drawImage(c, -20 - 90 * (i + 1) / 2 * derive * 1.6, 0));
    for (let i = 0; i < (n ? 9 : 5); i++) { const s = 0.5 + (i * 0.37 % 1) * 0.6, x = (i * 233 + 90) % L; if (Math.abs(x - 540) < 150) continue; const y = 1650 - ((t * 38 * s + i * 310) % 1050); sansTeinte(() => lanterne(x + 16 * Math.sin(t + i), y, s, i % 3 === 1)); }
    ctx.drawImage(couches[3], -40 - 150 * derive, 0);
    ctx.save(); ctx.shadowColor = 'rgba(255,214,140,.95)'; ctx.shadowBlur = 0;
    for (const d of n ? TRIO : SOLO) { const e = [d[0], d[1], d[2] + 70, d[3]]; ctx.save(); ctx.translate(-5, -4); danser(ctx, e, t, uni(ctx, '#ffd48c')); ctx.restore(); danser(ctx, e, t, uni(ctx, '#0b1440')); }
    ctx.restore(); ctx.drawImage(devant, -60 - 200 * derive, 30); ctx.drawImage(texture, 0, 0);
    ecrire(ctx, t, textes, TEXTES);
    return ecran;
  };
}
