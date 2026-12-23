// Style « Années 50 » : dessin animé rétro, couleurs décalées du trait, formes atomiques.
import { back, clamp, TAU, eio } from '../moteurs/lib-decoupe.js';
import { L, H, TEMPS, police, toile } from '../commun.js';
import { plan, SOLO, RONDE, TRIO, habiller, danser, visage, ecrire, grain, cercle } from '../base2d.js';
import { blob } from '../moteurs/papier-decoupe.js';

const TRAIT = '#2d2430', TEINTES = habiller({ claire: '#ef6f5e', marc: '#2fa39a', odile: '#f2b134', nadia: '#5b8fc7', paul: '#d9583b' }, { jambe: '#3d4a6b', chaussure: '#2d2430', chaise: '#d08a4c' });
for (const n of ['claire', 'odile', 'nadia']) TEINTES[n].jambe = TEINTES[n].peau;
const FONDS = [['#fbeed3', '#8fcfc3', '#f7c9b0'], ['#bfe0d6', '#fbeed3', '#f2b134'], ['#f7b9a1', '#fbeed3', '#8fcfc3']];

export async function creer(textes) {
  await Promise.all([police('Lobster', 'Lobster.ttf', '400'), police('Jost', 'Jost.ttf')]);
  const ecran = toile(), ctx = ecran.getContext('2d'), texture = grain(L, H, 0.05, 12, 2);
  const eclat = (x, y, r, a, c) => { ctx.strokeStyle = c; ctx.lineCap = 'round'; ctx.lineWidth = r * 0.09; for (let i = 0; i < 8; i++) { const b = a + i * TAU / 8, l = i % 2 ? r * 0.55 : r; ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(x + Math.cos(b) * l, y + Math.sin(b) * l); ctx.stroke(); ctx.fillStyle = c; cercle(ctx, x + Math.cos(b) * l, y + Math.sin(b) * l, r * 0.1); ctx.fill(); } };
  function toon(d, t) {
    // La couleur est imprimée un peu à côté du trait.
    ctx.save(); ctx.translate(-9, 7); danser(ctx, d, t, (p, r, nom) => { if (p !== 'visage') { ctx.fillStyle = TEINTES[nom][p]; ctx.fill(r); } }, 12); ctx.restore();
    danser(ctx, d, t, (p, r) => { if (p === 'visage') { visage(ctx, TRAIT, 0.01); return; } ctx.strokeStyle = TRAIT; ctx.lineWidth = 0.013; ctx.lineJoin = 'round'; ctx.stroke(); if (p === 'robe') { ctx.save(); ctx.clip(r); ctx.fillStyle = 'rgba(255,255,255,.75)'; for (let i = -6; i < 7; i++) for (let j = 0; j < 14; j++) { ctx.beginPath(); ctx.arc(i * 0.1 + (j % 2) * 0.05, 0.3 + j * 0.085, 0.016, 0, TAU); ctx.fill(); } ctx.restore(); } }, 12);
  }
  return function dessine(t) {
    const { n, u } = plan(t), [fond, f1, f2] = FONDS[n], v = i => (n ? back(clamp((u - i * 0.12) / 0.45), 1.3) : 1), b = Math.floor(t / TEMPS) * 0.2;
    ctx.fillStyle = fond; ctx.fillRect(0, 0, L, H);
    const tache = (x, y, rx, ry, c, g, k) => { ctx.fillStyle = c; blob(ctx, x, y, rx * v(k), ry * v(k), 0.12, g); ctx.fill(); };
    if (n === 1) { tache(540, 1530, 560, 330, f1, 7, 0); tache(180, 860, 210, 150, f2, 3, 1); tache(920, 1000, 180, 230, '#ef8f7d', 5, 2); } else { tache(540, 1150, 500, 520, f1, n + 2, 0); tache(900, 760, 200, 150, f2, 9, 1); tache(140, 1450, 210, 260, f2, 4, 2); }
    [[130, 720, 70], [960, 1130, 58], [120, 1130, 46], [930, 660, 50]].forEach(([x, y, r], i) => eclat(x, y, r * v(i), b + i, i % 2 ? '#ef6f5e' : TRAIT));
    if (n !== 1) { ctx.fillStyle = '#2fa39a'; ctx.fillRect(0, 1690, L, 230); ctx.fillStyle = TRAIT; for (let i = 0; i < 12; i++) ctx.fillRect(i * 96 - 20 + (i % 2) * 8, 1700, 6, 220); }
    ([SOLO, RONDE, TRIO][n]).forEach((d, i) => { const s = n === 1 ? v(i + 1) : 1; if (s > 0) toon([d[0], d[1], d[2] + (n === 1 ? 20 : 80), d[3] * s], t); });
    ctx.drawImage(texture, 0, 0);
    ecrire(ctx, t, textes, { titre: s => `${s}px Lobster`, petit: s => `700 ${s}px Jost`, couleur: ['#d9483b', '#24544f', '#8c2f2a'], mode: 'pop', y: [320, 270, 330], max: [160, 122, 178], petite: 64 });
    return ecran;
  };
}
