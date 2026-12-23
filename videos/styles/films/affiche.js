// Style « Affiche de voyage » : grands aplats sérigraphiés, bord de mer, cadre crème.
import { eo, vnoise, eio, TAU } from '../moteurs/lib-decoupe.js';
import { L, H, police, toile } from '../commun.js';
import { plan, SOLO, TRIO, habiller, danser, ecrire, grain, cercle, decor } from '../base2d.js';

const TEINTES = habiller({ claire: '#fff0cf', marc: '#d8452f', odile: '#f2a93b' }, { jambe: '#d99a6c', peau: '#e3a87a', chaussure: '#12294b', cheveux: '#12294b', chaise: '#12294b' });
TEINTES.marc.jambe = '#12294b'; TEINTES.marc.peau = '#9a5f3f';
const HEURES = [['#f6c667', '#f29a4a', '#e8553d', '#1f6f78', '#174f63'], ['#9ed3c9', '#f3dfae', '#f2a93b', '#2a8c8c', '#1b5f70'], ['#1d2f5e', '#5a3f7a', '#e8664d', '#1a3b63', '#122a4d']];

export async function creer(textes) {
  await Promise.all([police('Bebas Neue', 'BebasNeue.ttf', '400'), police('Jost', 'Jost.ttf')]);
  const ecran = toile(), ctx = ecran.getContext('2d'), texture = grain(L, H, 0.09, 11, 2);
  const pin = decor(x => { x.fillStyle = '#12294b'; x.beginPath(); x.moveTo(60, 900); x.quadraticCurveTo(110, 500, 250, 260); x.lineTo(275, 270); x.quadraticCurveTo(170, 520, 130, 900); x.fill(); for (const [a, b, w, h] of [[260, 230, 210, 62], [170, 300, 150, 46], [380, 310, 150, 44], [290, 160, 150, 48]]) { x.beginPath(); x.ellipse(a, b, w, h, -0.06, 0, TAU); x.fill(); } }, 560, 900);
  return function dessine(t) {
    const { n, u } = plan(t), [c1, c2, soleil, mer, mer2] = HEURES[n];
    ctx.fillStyle = c1; ctx.fillRect(0, 0, L, H);
    const sy = n === 2 ? 1190 : 1000 - 10 * u, sr = n === 1 ? 250 : 330;
    [2.3, 1.85, 1.42].forEach((k, i) => { ctx.globalAlpha = 0.3 + i * 0.22; ctx.fillStyle = c2; cercle(ctx, 540, sy, sr * k * (n ? eo(u / 0.7 + 0.3) : 1) + 6 * Math.sin(t * 2.8 - i)); ctx.fill(); }); ctx.globalAlpha = 1;
    ctx.fillStyle = soleil; cercle(ctx, 540, sy, sr); ctx.fill();
    // Mer en bandes, avec le reflet du soleil.
    [mer, mer2].forEach((c, k) => { ctx.fillStyle = c; ctx.beginPath(); ctx.moveTo(0, H); for (let i = 0; i <= 54; i++) ctx.lineTo(i * 20, 1230 + k * 130 + 9 * Math.sin(i / 2.6 + t * (1.2 + k) + k * 2)); ctx.lineTo(L, H); ctx.fill(); });
    ctx.fillStyle = soleil; for (let i = 0; i < 8; i++) { const w = 330 - i * 24 + 40 * Math.sin(t * 2 + i * 1.7); ctx.beginPath(); ctx.roundRect(540 - w / 2 + 12 * Math.sin(t + i), 1256 + i * 32, w, 9, 5); ctx.fill(); }
    // Un voilier avance doucement.
    const vx = 660 + t * 6; ctx.fillStyle = '#f4e6c8'; ctx.beginPath(); ctx.moveTo(vx, 1080); ctx.lineTo(vx + 62, 1212); ctx.lineTo(vx, 1212); ctx.moveTo(vx - 8, 1110); ctx.lineTo(vx - 48, 1212); ctx.lineTo(vx - 8, 1212); ctx.fill(); ctx.fillStyle = '#12294b'; ctx.beginPath(); ctx.moveTo(vx - 60, 1220); ctx.lineTo(vx + 72, 1220); ctx.lineTo(vx + 46, 1246); ctx.lineTo(vx - 38, 1246); ctx.fill();
    ctx.fillStyle = n === 2 ? '#c9a07a' : '#f0d9a6'; ctx.beginPath(); ctx.moveTo(0, H); ctx.lineTo(0, 1590); ctx.bezierCurveTo(300, 1480, 760, 1560, L, 1500); ctx.lineTo(L, H); ctx.fill();
    if (n !== 1) ctx.drawImage(pin, -80, 760, 460, 860);
    for (const d of n ? TRIO : SOLO) {
      const e = [d[0], d[1], d[2] + 50, d[3]];
      ctx.fillStyle = 'rgba(18,41,75,.35)'; ctx.beginPath(); ctx.ellipse(e[1] + e[3] * 0.25, e[2] + 6, e[3] * 0.6, e[3] * 0.05, 0, 0, TAU); ctx.fill();
      danser(ctx, e, t, (partie, regle, nom) => { if (partie === 'visage') return; ctx.fillStyle = TEINTES[nom][partie]; ctx.fill(regle);
        // Ombre nette sur le côté, comme une deuxième couche d'encre.
        if (['robe', 'haut', 'jambe'].includes(partie)) { ctx.save(); ctx.clip(regle); ctx.globalCompositeOperation = 'multiply'; ctx.fillStyle = 'rgba(120,60,90,.4)'; ctx.fillRect(0.03 + 0.1 * Math.sin(t * 1.4), 0, 1, 2); ctx.restore(); } });
    }
    ctx.drawImage(texture, 0, 0);
    ctx.strokeStyle = '#f7ecd2'; ctx.lineWidth = 56; ctx.strokeRect(0, 0, L, H); ctx.strokeStyle = '#12294b'; ctx.lineWidth = 4; ctx.strokeRect(42, 42, L - 84, H - 84);
    ecrire(ctx, t, textes, { titre: s => `${s}px "Bebas Neue"`, petit: s => `600 ${s}px Jost`, couleur: ['#12294b', '#12294b', '#fbeecb'], majuscules: true, max: [190, 140, 215], interligne: 1, petite: 62, largeur: 880, y: [330, 280, 340] });
    return ecran;
  };
}
