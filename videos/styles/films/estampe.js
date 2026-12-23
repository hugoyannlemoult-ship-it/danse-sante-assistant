// Style « Estampe » : grande vague, indigo et papier de riz, dans l'esprit des gravures sur bois en couleurs.
import { eo, vnoise, eio, lerp, TAU, mulberry } from '../moteurs/lib-decoupe.js';
import { L, H, police, toile } from '../commun.js';
import { plan, SOLO, TRIO, habiller, danser, ecrire, decor, grain, cercle } from '../base2d.js';

const ENCRE = '#1c2a44', TEINTES = habiller({ claire: '#c8483a', marc: '#2f5d8c', odile: '#d99a3c' }, { peau: '#f3dcc0', jambe: '#f3dcc0', chaussure: '#1c2a44', cheveux: '#1c2230', chaise: '#8a5f3a' });
TEINTES.marc.jambe = '#e8d9b8';

export async function creer(textes) {
  await police('Marcellus', 'Marcellus.ttf', '400');
  const ecran = toile(), ctx = ecran.getContext('2d');
  // Veines du bois imprimées dans les aplats.
  const veines = decor(x => { x.strokeStyle = 'rgba(70,45,20,.075)'; x.lineWidth = 2.4; for (let i = 0; i < 210; i++) { x.beginPath(); for (let j = 0; j <= 27; j++) x.lineTo(j * 40, i * 9.4 + 34 * vnoise(j / 6 + i / 40) + 5 * vnoise(j / 2 + i)); x.stroke(); } x.drawImage(grain(L, H, 0.06, 2, 2), 0, 0); });
  const ciel = [['#e9dcb9', '#d9b98c'], ['#d8e0cf', '#efe0bb'], ['#e7b48a', '#efdcb4']].map(([a, b]) => decor(x => { const d = x.createLinearGradient(0, 0, 0, 1300); d.addColorStop(0, a); d.addColorStop(0.25, '#f0e4c6'); d.addColorStop(1, b); x.fillStyle = d; x.fillRect(0, 0, L, H); }));
  const mont = (cx, base, haut, demi) => { const flanc = s => [cx + s * demi, base]; ctx.fillStyle = '#5f7fa3'; ctx.beginPath(); ctx.moveTo(...flanc(-1)); ctx.quadraticCurveTo(cx - demi * 0.3, base - haut * 0.55, cx - 42, base - haut); ctx.lineTo(cx + 42, base - haut); ctx.quadraticCurveTo(cx + demi * 0.3, base - haut * 0.55, ...flanc(1)); ctx.fill(); ctx.strokeStyle = ENCRE; ctx.lineWidth = 5; ctx.stroke(); ctx.save(); ctx.clip(); ctx.fillStyle = '#fbf5e6'; ctx.beginPath(); ctx.moveTo(cx - 200, base - haut - 10); ctx.lineTo(cx + 200, base - haut - 10); ctx.lineTo(cx + 130, base - haut * 0.62); ctx.lineTo(cx + 60, base - haut * 0.74); ctx.lineTo(cx, base - haut * 0.55); ctx.lineTo(cx - 60, base - haut * 0.74); ctx.lineTo(cx - 130, base - haut * 0.62); ctx.fill(); ctx.restore(); };
  // Vague qui s'enroule : corps indigo, filets clairs, griffes d'écume.
  function vague(ox, oy, s, sens, t) {
    ctx.save(); ctx.translate(ox + 16 * Math.sin(t * 1.4), oy + 12 * Math.sin(t * 1.4 + 1)); ctx.scale(s * sens, s); ctx.lineJoin = 'round';
    const corps = () => { ctx.beginPath(); ctx.moveTo(-620, 420); ctx.bezierCurveTo(-520, 60, -420, -330, -40, -400); ctx.bezierCurveTo(130, -425, 250, -330, 262, -215); ctx.bezierCurveTo(180, -300, 60, -270, 20, -170); ctx.bezierCurveTo(-40, 0, 60, 230, 330, 420); ctx.closePath(); };
    corps(); ctx.fillStyle = '#274e7d'; ctx.fill(); ctx.save(); ctx.clip(); for (let i = 0; i < 9; i++) { ctx.strokeStyle = i % 2 ? '#8fb3c9' : '#f3ecd6'; ctx.lineWidth = i % 2 ? 20 : 9; ctx.beginPath(); ctx.moveTo(-600 + i * 95, 470); ctx.bezierCurveTo(-470 + i * 62, 60, -370 + i * 42, -270 + i * 16, -20 + i * 16, -350 + i * 22); ctx.stroke(); } ctx.restore(); corps(); ctx.strokeStyle = ENCRE; ctx.lineWidth = 7; ctx.stroke();
    const crete = [[-300, -235], [-215, -315], [-120, -378], [-20, -408], [75, -400], [160, -362], [222, -300], [262, -218]];
    crete.forEach(([x, y], i) => { ctx.fillStyle = '#fbf5e6'; ctx.strokeStyle = ENCRE; ctx.lineWidth = 5; const r = 34 + i * 3.2; for (let k = 0; k < 3; k++) { cercle(ctx, x + Math.cos(k * 2 + i) * r * 0.55, y + Math.sin(k * 2 + i) * r * 0.45, r * 0.62); ctx.fill(); ctx.stroke(); } cercle(ctx, x, y + 3, r * 0.66); ctx.fill(); if (i > 3) for (let k = 0; k < 3; k++) { ctx.beginPath(); ctx.arc(x + 14 + k * 16, y + r * 0.8 + k * 7, 13, Math.PI * 0.1, Math.PI * 1.5); ctx.stroke(); } });
    const r = mulberry(3); ctx.fillStyle = '#fbf5e6'; for (let i = 0; i < 26; i++) { const v = (t * 0.35 + r()) % 1; cercle(ctx, 180 + r() * 260, -400 + v * 330 + r() * 60, 5 + r() * 6); ctx.fill(); } ctx.restore();
  }
  const mer = (y, c, k, t) => { ctx.fillStyle = c; ctx.beginPath(); ctx.moveTo(-10, H + 10); for (let i = 0; i <= 108; i++) { const a = i / 108 * TAU * k + t * 0.9; ctx.lineTo(i * 10, y - 22 * Math.abs(Math.sin(a / 2)) * 1.6); } ctx.lineTo(L + 10, H + 10); ctx.closePath(); ctx.fill(); ctx.strokeStyle = ENCRE; ctx.lineWidth = 5; ctx.stroke(); };
  function personnage(d, t) {
    danser(ctx, d, t, (p, r, nom) => { if (p === 'visage') return; ctx.fillStyle = TEINTES[nom][p]; ctx.fill(r); ctx.strokeStyle = ENCRE; ctx.lineWidth = 0.013; ctx.lineJoin = 'round'; ctx.stroke();
      if (p === 'robe' || p === 'haut') { ctx.save(); ctx.clip(r); ctx.strokeStyle = 'rgba(251,245,230,.8)'; ctx.lineWidth = 0.009; for (let j = 0; j < 14; j++) for (let i = -6; i < 7; i++) for (const q of [0.052, 0.03]) { ctx.beginPath(); ctx.arc(i * 0.12 + (j % 2) * 0.06, 0.3 + j * 0.07, q, 0, Math.PI); ctx.stroke(); } ctx.restore(); } }, 12);
  }
  return function dessine(t) {
    const { n, u } = plan(t); ctx.drawImage(ciel[n], 0, 0);
    ctx.fillStyle = '#d2543c'; cercle(ctx, [250, 800, 540][n], [900, 850, 1110][n], [150, 130, 300][n]); ctx.fill();
    if (n !== 2) mont(n ? 330 : 790, 1330, n ? 330 : 270, n ? 420 : 340);
    if (n === 0) { mer(1330, '#7fa3b5', 5, t); vague(210, 1330, 0.95, 1, t); mer(1530, '#3c6a92', 4, -t); }
    else if (n === 1) { mer(1300, '#9fbcc0', 6, t); vague(lerp(1300, 900, eo(u / 2)), 1290, 0.8, -1, t); mer(1480, '#3c6a92', 5, -t); }
    else { mer(1330, '#9fbcc0', 6, t); vague(lerp(-250, 40, eo(u / 1.5)), 1390, 0.72, 1, t); vague(lerp(1330, 1040, eo(u / 1.5)), 1390, 0.72, -1, t); mer(1530, '#3c6a92', 5, -t); }
    ctx.fillStyle = '#e8d6a8'; ctx.beginPath(); ctx.moveTo(0, H); ctx.lineTo(0, 1650); ctx.bezierCurveTo(300, 1590, 800, 1610, L, 1660); ctx.lineTo(L, H); ctx.fill(); ctx.strokeStyle = ENCRE; ctx.lineWidth = 5; ctx.stroke();
    (n ? TRIO : SOLO).forEach(d => personnage([d[0], d[1], d[2] + 90, d[3]], t));
    ctx.save(); ctx.globalCompositeOperation = 'multiply'; ctx.drawImage(veines, 0, 0); ctx.restore();
    // Cartouche.
    const h = [330, 390, 390][n]; ctx.fillStyle = '#f7eed6'; ctx.fillRect(90, 190, 900, h); ctx.strokeStyle = ENCRE; ctx.lineWidth = 6; ctx.strokeRect(90, 190, 900, h); ctx.lineWidth = 2; ctx.strokeRect(104, 204, 872, h - 28); ctx.fillStyle = '#c8483a'; ctx.fillRect(90, 190, 26, h);
    ecrire(ctx, t, textes, { titre: s => `${s}px Marcellus`, petit: s => `${s}px Marcellus`, couleur: ENCRE, mode: 'trace', x: 552, largeur: 800, y: [325, 300, 325], max: [122, 92, 126], petite: 58 });
    return ecran;
  };
}
