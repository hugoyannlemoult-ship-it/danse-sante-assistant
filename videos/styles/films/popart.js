// Style « Pop art » : quatre cases, trames de points et couleurs qui changent à chaque mesure.
import { back, clamp } from '../moteurs/lib-decoupe.js';
import { L, H, TEMPS, police, toile } from '../commun.js';
import { plan, SOLO, TRIO, habiller, colore, danser, ecrire, cercle, rayons, decor } from '../base2d.js';

const NOIR = '#141216', FONDS = ['#ffd500', '#18a8e0', '#ff4f9a', '#3ccf6e', '#ff6a2b'];
const TEINTES = habiller({ claire: '#ff3d6e', marc: '#ffd500', odile: '#18a8e0', nadia: '#ff6a2b', paul: '#3ccf6e' }, { chaussure: '#e6222e', jambe: '#2b4bd0', chaise: '#ffffff' });
for (const n of ['claire', 'odile', 'nadia']) TEINTES[n].jambe = TEINTES[n].peau;
TEINTES.claire.cheveux = '#fff';

export async function creer(textes) {
  await police('Bangers', 'Bangers.ttf', '400');
  const ecran = toile(), ctx = ecran.getContext('2d'), trait = { couleur: NOIR, largeur: 0.026, visage: true };
  const points = decor(x => { x.fillStyle = 'rgba(255,255,255,.85)'; for (let j = 0; j < 80; j++) for (let i = 0; i < 46; i++) { cercle(x, i * 24 + (j % 2) * 12, j * 24, 10.5 * clamp(1 - j / 58)); x.fill(); } });
  const ombre = (() => { const c = toile(18, 18), x = c.getContext('2d'); x.fillStyle = 'rgba(20,18,22,.4)'; for (const [a, b] of [[4.5, 4.5], [13.5, 13.5]]) { cercle(x, a, b, 3.4); x.fill(); } return c; })();
  const personnage = (d, t) => {
    ctx.save(); ctx.translate(16, 14); danser(ctx, d, t, (p, r) => { if (p !== 'visage') { ctx.fillStyle = NOIR; ctx.fill(r); } }, 12); ctx.restore();
    danser(ctx, d, t, colore(ctx, TEINTES, trait), 12);
    danser(ctx, d, t, (p, r) => { if (!['robe', 'haut'].includes(p)) return; ctx.save(); ctx.clip(r); ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.fillStyle = ctx.createPattern(ombre, 'repeat'); ctx.fillRect(d[1] + 6, 0, 400, H); ctx.restore(); }, 12);
  };
  // Bulle de texte inclinée, bord noir épais.
  const bulle = (y, h, couleur, a) => { ctx.save(); ctx.translate(540, y + h / 2); ctx.rotate(a); for (const [d, c] of [[16, NOIR], [0, couleur]]) { ctx.beginPath(); ctx.roundRect(-480 + d, -h / 2 + d, 960, h, 26); ctx.fillStyle = c; ctx.fill(); } ctx.lineWidth = 12; ctx.strokeStyle = NOIR; ctx.stroke(); ctx.restore(); };
  return function dessine(t) {
    const { n, u } = plan(t), mesure = Math.floor(t / (3 * TEMPS)), temps = Math.floor(t / TEMPS);
    if (n !== 1) {
      ctx.fillStyle = n ? '#ff4f9a' : FONDS[mesure % 2 ? 1 : 0]; ctx.fillRect(0, 0, L, H); ctx.fillStyle = n ? '#ffd500' : '#fff'; ctx.globalAlpha = n ? 1 : 0.55; rayons(ctx, 540, 1150, 1700, 18, t * 0.12); ctx.fill(); ctx.globalAlpha = 1;
      ctx.save(); ctx.translate(0, H); ctx.scale(1, -1); ctx.drawImage(points, 0, 0); ctx.restore();
      (n ? TRIO : SOLO).forEach(d => personnage([d[0], d[1], d[2] + 70, d[3]], t));
    } else {
      ctx.fillStyle = NOIR; ctx.fillRect(0, 0, L, H);
      [['claire', 0, 0], ['marc', 1, 0], ['nadia', 0, 1], ['odile', 1, 1]].forEach(([nom, i, j], k) => {
        const x = 24 + i * 524, y = 640 + j * 632, l = 508, h = 616; ctx.save(); ctx.beginPath(); ctx.rect(x, y, l, h); ctx.clip();
        ctx.fillStyle = FONDS[(k + temps) % 5]; ctx.fillRect(x, y, l, h); ctx.drawImage(points, x, y - 260); personnage([nom, x + l / 2, y + h - 34, 285], t); ctx.restore();
      });
    }
    bulle(180, [360, 420, 430][n], n === 1 ? '#ffd500' : '#fff', [-0.025, 0.012, -0.018][n]);
    ecrire(ctx, t, textes, { titre: s => `${s}px Bangers`, petit: s => `${s}px Bangers`, couleur: ['#e6222e', NOIR, '#e6222e'], mode: 'pop', y: [330, 300, 335], largeur: 850, max: [150, 116, 168], petite: 76, interligne: 1.05,
      ligne: (c, l, x, y, s, { genre, n: m }) => { if (genre === 'titre' && m !== 1) { c.lineWidth = s * 0.075; c.lineJoin = 'round'; c.strokeStyle = NOIR; c.strokeText(l, x, y); } else c.fillStyle = NOIR; c.fillText(l, x, y); } });
    return ecran;
  };
}
