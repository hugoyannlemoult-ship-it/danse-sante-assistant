// Style « Art déco » : or sur nuit, éventails et symétrie, un grand soir de bal.
import { eo, clamp, TAU } from '../moteurs/lib-decoupe.js';
import { L, H, police, toile } from '../commun.js';
import { plan, SOLO, TRIO, danser, ecrire, decor, grain } from '../base2d.js';

export async function creer(textes) {
  await Promise.all([police('Limelight', 'Limelight.ttf', '400'), police('Jost', 'Jost.ttf')]);
  const ecran = toile(), ctx = ecran.getContext('2d'), texture = grain(L, H, 0.05, 3, 2);
  const or = ctx.createLinearGradient(0, 200, L, 1800); [[0, '#f9e7ae'], [0.3, '#d9a842'], [0.5, '#fff4cc'], [0.7, '#c98f2d'], [1, '#f3d88c']].forEach(c => or.addColorStop(...c));
  const nuit = decor(x => { const d = x.createRadialGradient(540, 1200, 100, 540, 1200, 1400); d.addColorStop(0, '#12464a'); d.addColorStop(0.5, '#0b2230'); d.addColorStop(1, '#060a14'); x.fillStyle = d; x.fillRect(0, 0, L, H); });
  const cadre = decor(x => {
    x.strokeStyle = or; for (const [d, e] of [[30, 6], [48, 2], [62, 2]]) { x.lineWidth = e; x.beginPath(); const p = 90; x.moveTo(d + p, d); x.lineTo(L - d - p, d); x.lineTo(L - d - p, d + p / 2); x.lineTo(L - d - p / 2, d + p / 2); x.lineTo(L - d - p / 2, d + p); x.lineTo(L - d, d + p); x.lineTo(L - d, H - d - p); x.lineTo(L - d - p / 2, H - d - p); x.lineTo(L - d - p / 2, H - d - p / 2); x.lineTo(L - d - p, H - d - p / 2); x.lineTo(L - d - p, H - d); x.lineTo(d + p, H - d); x.lineTo(d + p, H - d - p / 2); x.lineTo(d + p / 2, H - d - p / 2); x.lineTo(d + p / 2, H - d - p); x.lineTo(d, H - d - p); x.lineTo(d, d + p); x.lineTo(d + p / 2, d + p); x.lineTo(d + p / 2, d + p / 2); x.lineTo(d + p, d + p / 2); x.closePath(); x.stroke(); }
  });
  return function dessine(t) {
    const { n, u } = plan(t); ctx.drawImage(nuit, 0, 0); ctx.strokeStyle = or; ctx.fillStyle = or;
    // Éventail de rayons qui s'ouvre depuis la piste.
    const v = n ? eo(u / 1.1) : 0.7 + 0.3 * eo(u / 1.5), cy = 1560;
    for (let i = 0; i <= 44; i++) { const a = -Math.PI / 2 + (i / 44 - 0.5) * Math.PI * v * 1.04, fort = i % 4 === 0; ctx.globalAlpha = (fort ? 0.8 : 0.3) * (0.7 + 0.3 * Math.sin(t * 2.8 + i)); ctx.lineWidth = fort ? 5 : 2; ctx.beginPath(); ctx.moveTo(540 + Math.cos(a) * 300, cy + Math.sin(a) * 300); ctx.lineTo(540 + Math.cos(a) * (fort ? 930 : 860), cy + Math.sin(a) * (fort ? 930 : 860)); ctx.stroke(); } ctx.globalAlpha = 1;
    const arcs = n === 1 ? [[215, 1180, 190], [865, 1180, 190], [540, 1050, 220]] : [[540, 1080, n ? 330 : 440]];
    for (const [x, y, r] of arcs) { ctx.fillStyle = '#0a1a26'; ctx.beginPath(); ctx.arc(x, y, r + 26, 0, TAU); ctx.fill(); [0, 14, 26].forEach((d, i) => { ctx.lineWidth = [7, 2, 4][i]; ctx.beginPath(); ctx.arc(x, y, r + d, -Math.PI / 2 - Math.PI * v, -Math.PI / 2 + Math.PI * v); ctx.stroke(); }); }
    // Piste en gradins.
    [[1620, 470], [1660, 520], [1700, 570]].forEach(([y, w], i) => { ctx.fillStyle = ['#0d2733', '#0a1d29', '#07131e'][i]; ctx.fillRect(540 - w, y, 2 * w, H - y); ctx.fillStyle = or; ctx.fillRect(540 - w, y, 2 * w, 5); });
    for (const d of n ? TRIO : SOLO) danser(ctx, [d[0], d[1], d[2] + (d[0] === 'odile' ? -16 : 20), d[3]], t, (partie, regle, nom) => {
      if (partie === 'visage') return; const plein = ['robe', 'haut', 'chaussure', 'cheveux'].includes(partie);
      ctx.save(); const m = ctx.getTransform().inverse(); const g = ctx.createLinearGradient(-0.5, 1.8, 0.5, 0.2); [[0, '#fff1c4'], [0.45, '#dcab45'], [1, '#a8741f']].forEach(c => g.addColorStop(...c));
      ctx.fillStyle = plein ? g : '#0a1a26'; ctx.fill(regle); ctx.strokeStyle = plein ? '#0a1a26' : '#f0cf80'; ctx.lineWidth = 0.013; ctx.stroke();
      if (partie === 'robe' || partie === 'haut') { ctx.clip(regle); ctx.strokeStyle = 'rgba(10,26,38,.75)'; ctx.lineWidth = 0.009; for (let i = -8; i <= 8; i++) { ctx.beginPath(); ctx.moveTo(i * 0.02 , 1.5); ctx.lineTo(i * 0.09 - 0.1 * Math.sin(t * 1.4), 0.2); ctx.stroke(); } }
      ctx.restore();
    });
    ctx.drawImage(texture, 0, 0); ctx.drawImage(cadre, 0, 0);
    ecrire(ctx, t, textes, { titre: s => `${s}px Limelight`, petit: s => `500 ${s}px Jost`, couleur: or, y: [330, 290, 330], max: [128, 92, 132], largeur: 830, petite: 60, interligne: 1.2 });
    return ecran;
  };
}
