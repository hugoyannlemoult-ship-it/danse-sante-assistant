// Style « Papier et lumière » : couches de papier découpé éclairées par l'arrière, lanternes et pleine lune.
import { vnoise, mulberry } from '../moteurs/lib-decoupe.js';
import { TEXTES, chargerPolice } from '../charte.js';
import { decorChoisi, sansTeinte, suivreTeinte } from '../variante.js';
import { L, H, DUREE, toile } from '../commun.js';
import { uni, danser, ecrire, decor, grain, cercle } from '../base2d.js';
import { scene, visible, poserCouche } from '../mise-en-scene.js';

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
    const { camera: c, qui } = scene(t), derive = t / DUREE, zoom = (c.zoom / 330) ** 0.3; ctx.drawImage(ciel, 0, 0);
    // La lune : derrière les danseurs, sur le côté, ou petite et haute avec beaucoup de lanternes.
    const [mx, my, mr, nombre] = [[540, 1000, 390, 9], [800, 900, 230, 9], [270, 800, 130, 18]][decorChoisi], lr = mr * zoom, lx = 540 + (mx - 540) * zoom - c.x * 50, ly = my - 40 * derive;
    const halo = ctx.createRadialGradient(lx, ly, lr * 0.8, lx, ly, lr * 2); halo.addColorStop(0, 'rgba(255,240,200,.55)'); halo.addColorStop(1, 'rgba(255,240,200,0)'); ctx.fillStyle = halo; ctx.fillRect(0, 0, L, H);
    ctx.fillStyle = '#fff3cf'; cercle(ctx, lx, ly, lr); ctx.fill(); ctx.fillStyle = 'rgba(236,205,140,.35)'; for (const [a, b, r] of [[-0.4, -0.3, 0.2], [0.35, 0.1, 0.13], [-0.1, 0.45, 0.24], [0.2, -0.55, 0.1]]) { cercle(ctx, lx + a * lr, ly + b * lr, r * lr); ctx.fill(); }
    couches.slice(0, 3).forEach((image, i) => poserCouche(ctx, image, c, 14 - 5 * i, -150 - 60 * (i + 1) * derive));
    const envol = nombre === 18 ? 70 : 38;
    for (let i = 0; i < nombre; i++) { const s = 0.5 + (i * 0.37 % 1) * 0.6, x = (i * 233 + 90) % L; if (nombre < 18 && Math.abs(x - lx) < 150) continue; const y = 1650 - ((t * envol * s + i * 310) % 1050); sansTeinte(() => lanterne(x + 16 * Math.sin(t + i) - c.x * 90 * s, y, s, i % 3 === 1)); }
    poserCouche(ctx, couches[3], c, 2, -150 - 60 * derive);
    for (const d of qui) {
      if (!visible(d)) continue;
      const e = [d[0], d[1], d[2] + 50, d[3]], b = Math.max(3, d[3] / 90);
      ctx.save(); ctx.translate(-b, -b * 0.8); danser(ctx, e, t, uni(ctx, '#ffd48c')); ctx.restore(); danser(ctx, e, t, uni(ctx, '#0b1440'));
    }
    // Les sapins du premier plan sortent du cadre quand la caméra s'approche.
    ctx.drawImage(devant, -150 - 70 * derive - c.x * 40, 30 + Math.max(0, c.zoom - 330) * 0.5); ctx.drawImage(texture, 0, 0);
    ecrire(ctx, t, textes, TEXTES);
    return ecran;
  };
}
