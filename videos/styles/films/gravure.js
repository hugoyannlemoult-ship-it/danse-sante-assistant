// Style « Gravure sur bois » : noir et blanc taillé à la gouge, un seul rouge, défilé latéral.
import { mulberry, vnoise, eo, TAU } from '../moteurs/lib-decoupe.js';
import { L, H, police, toile } from '../commun.js';
import { plan, SOLO, TRIO, danser, ecrire, decor, grain, cercle } from '../base2d.js';

const ENCRE = '#15120f', PAPIER = '#f2ead8', ROUGE = '#c8321f';

export async function creer(textes) {
  await police('Alfa Slab One', 'AlfaSlabOne.ttf', '400');
  const ecran = toile(), ctx = ecran.getContext('2d'), usure = grain(L, H, 0.13, 7, 2);
  // Coup de gouge : un trait effilé aux deux bouts.
  const gouge = (x, x0, y0, a, l, e) => { const c = Math.cos(a), s = Math.sin(a); x.beginPath(); x.moveTo(x0, y0); x.quadraticCurveTo(x0 + c * l / 2 - s * e, y0 + s * l / 2 + c * e, x0 + c * l, y0 + s * l); x.quadraticCurveTo(x0 + c * l / 2 + s * e, y0 + s * l / 2 - c * e, x0, y0); x.fill(); };
  const ciel = (cx, cy, r0, g) => decor(x => {
    x.fillStyle = ENCRE; x.fillRect(0, 0, L, H); x.fillStyle = PAPIER; const r = mulberry(g);
    for (let i = 0; i < 150; i++) { const a = i / 150 * TAU + r() * 0.02; let d = r0 + 24 + r() * 30; while (d < 1500) { const l = 70 + r() * 210; gouge(x, cx + Math.cos(a) * d, cy + Math.sin(a) * d, a, l, 2 + d / 170); d += l + 16 + r() * 34; } }
  });
  const ciels = [ciel(540, 1010, 420, 1), ciel(540, 1010, 270, 2), ciel(540, 1130, 330, 3)];
  const sol = decor(x => {
    x.fillStyle = ENCRE; x.beginPath(); x.moveTo(0, H); for (let i = 0; i <= 140; i++) x.lineTo(i * 20, 1590 - 26 * vnoise(i / 9)); x.lineTo(2800, H); x.fill(); x.fillStyle = PAPIER; const r = mulberry(8);
    for (let y = 1612; y < H; y += 17) for (let p = r() * 60; p < 2800; p += 80 + r() * 130) gouge(x, p, y + r() * 8, (r() - 0.5) * 0.08, 50 + r() * 110, 3.4);
  }, 2800, H);
  const cartouche = (y, h) => { ctx.fillStyle = PAPIER; ctx.fillRect(70, y, 940, h); ctx.strokeStyle = ENCRE; ctx.lineWidth = 10; ctx.strokeRect(70, y, 940, h); ctx.lineWidth = 3; ctx.strokeRect(86, y + 16, 908, h - 32); };
  function graver(d, t) {
    danser(ctx, d, t, (partie, regle) => {
      if (partie === 'visage') return;
      const sombre = ['cheveux', 'chaise', 'chaussure'].includes(partie);
      ctx.fillStyle = sombre ? ENCRE : PAPIER; ctx.fill(regle); ctx.strokeStyle = sombre ? PAPIER : ENCRE; ctx.lineWidth = sombre ? 0.008 : 0.017; ctx.lineJoin = 'round'; ctx.stroke();
      if (sombre || partie === 'peau') return;
      // Hachures d'ombre, taillées dans la forme.
      ctx.save(); ctx.clip(regle); ctx.fillStyle = ENCRE;
      for (let i = 0; i < 42; i++) gouge(ctx, 0.62, i * 0.045 - 0.05, Math.PI - 0.22, 0.62 + 0.14 * Math.sin(i * 2.4), partie === 'robe' ? 0.011 : 0.009);
      ctx.restore();
    }, 12);
  }
  return function dessine(t) {
    const { n, u } = plan(t); ctx.drawImage(ciels[n], 0, 0);
    const [cy, r] = [[1010, 420], [1010, 270], [1130, 330]][n];
    ctx.fillStyle = ROUGE; cercle(ctx, 540, cy, r); ctx.fill();
    const pas = n === 1 ? u * 70 : 0; ctx.drawImage(sol, -t * (n === 1 ? 70 : 8), 0);
    if (n === 1) {
      // Le cortège traverse l'image, chacun à son allure.
      [['claire', 230, 1660, 330], ['marc', 650, 1640, 330], ['nadia', 1040, 1665, 330], ['paul', 1400, 1640, 330]].forEach(d => graver([d[0], d[1] - pas, d[2], d[3]], t));
    } else (n ? TRIO : SOLO).forEach(d => graver([d[0], d[1], d[2] + 40, d[3]], t));
    cartouche(180, [370, 420, 420][n]);
    ecrire(ctx, t, textes, { titre: s => `${s}px "Alfa Slab One"`, petit: s => `${s}px "Alfa Slab One"`, couleur: ENCRE, mode: 'coupe', y: [330, 300, 330], largeur: 830, max: [110, 88, 112], petite: 54, interligne: 1.2 });
    ctx.save(); ctx.globalCompositeOperation = 'soft-light'; ctx.drawImage(usure, 0, 0); ctx.restore();
    return ecran;
  };
}
