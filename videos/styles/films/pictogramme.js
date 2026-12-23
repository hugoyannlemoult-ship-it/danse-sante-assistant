// Style « Pictogrammes » : la signalétique se met à danser.
import { back, clamp, eio, TAU } from '../moteurs/lib-decoupe.js';
import { L, H, TEMPS, police, toile } from '../commun.js';
import { TROUPE, pose } from '../danseurs.js';
import { plan, SOLO, ecrire, decor, instant } from '../base2d.js';

const V = '#0c6b58', V2 = '#0f7a64', V3 = '#0a5c4c', B = '#fbf8ef', J = '#ffc52e', C = '#ff7d5c';

export async function creer(textes) {
  await police('Figtree', 'Figtree.ttf');
  const ecran = toile(), ctx = ecran.getContext('2d');
  const motif = decor(x => { x.fillStyle = V; x.fillRect(0, 0, L, H); for (let j = 0; j < 11; j++) for (let i = 0; i < 6; i++) { const k = (i * 7 + j * 5) % 6, a = 180, X = i * a, Y = j * a; x.fillStyle = k % 2 ? V2 : V3; x.beginPath(); if (k < 4) { const [cx, cy, d] = [[0, 0, 0], [a, 0, 1], [a, a, 2], [0, a, 3]][k]; x.moveTo(X + cx, Y + cy); x.arc(X + cx, Y + cy, a, d * Math.PI / 2, (d + 1) * Math.PI / 2); } else x.arc(X + a / 2, Y + a / 2, a * 0.32, 0, TAU); x.fill(); } });
  function picto([nom, x, y, k], t, couleur, accent) {
    const perso = TROUPE[nom], p = pose(perso, instant(nom, t));
    ctx.save(); ctx.translate(x, y); ctx.scale(k, -k); ctx.lineCap = ctx.lineJoin = 'round'; ctx.strokeStyle = ctx.fillStyle = couleur;
    const os = (pts, e) => { ctx.lineWidth = e; ctx.beginPath(); ctx.moveTo(...pts[0]); ctx.quadraticCurveTo(...pts[1], ...pts[2]); ctx.stroke(); };
    if (perso.assis) { ctx.save(); ctx.strokeStyle = accent; ctx.lineWidth = 0.055; ctx.beginPath(); ctx.moveTo(-0.27, 0.03); ctx.lineTo(-0.27, 0.95); ctx.moveTo(-0.27, 0.42); ctx.lineTo(0.27, 0.42); ctx.lineTo(0.27, 0.03); ctx.stroke(); ctx.restore(); }
    for (const c of ['g', 'd']) { const j = p.jambes[c]; os([j.hanche, j.genou, [j.pied[0], j.pied[1] + 0.03]], 0.125); }
    ctx.save(); ctx.translate(...p.hanches); ctx.rotate(p.inclinaison); ctx.beginPath();
    if (perso.tenue === 'robe') { const b = perso.assis ? -0.18 : -0.42, l = perso.assis ? 0.24 : 0.3, d = -0.1 * Math.sin(p.phase - 0.7); ctx.moveTo(-0.13, 0.4); ctx.lineTo(0.13, 0.4); ctx.lineTo(l + d, b); ctx.lineTo(-l + d, b); } else { ctx.moveTo(-0.13, 0.4); ctx.lineTo(0.13, 0.4); ctx.lineTo(0.1, -0.03); ctx.lineTo(-0.1, -0.03); }
    ctx.closePath(); ctx.lineWidth = 0.08; ctx.stroke(); ctx.fill(); ctx.restore();
    for (const c of ['g', 'd']) { const b = p.bras[c]; os([b.epaule, b.coude, b.main], 0.095); }
    ctx.fillStyle = accent; ctx.beginPath(); ctx.arc(p.tete[0], p.tete[1] + 0.06, 0.125, 0, TAU); ctx.fill(); ctx.restore();
  }
  const panneau = (x, y, c, couleur, v) => { const s = back(clamp(v), 1.6); if (s <= 0) return; ctx.fillStyle = couleur; ctx.beginPath(); ctx.roundRect(x - c / 2 * s, y - c / 2 * s, c * s, c * s, 64 * s); ctx.fill(); };
  return function dessine(t) {
    const { n, u } = plan(t); ctx.drawImage(motif, 0, 0);
    if (n === 0) { ctx.fillStyle = J; ctx.beginPath(); ctx.arc(540, 1130, 480 + 12 * Math.sin(t * 4.19), 0, TAU); ctx.fill(); ctx.fillStyle = V; ctx.beginPath(); ctx.roundRect(190, 1615, 700, 22, 11); ctx.fill(); picto(['claire', 540, 1600, 500], t, V, '#fbf8ef'); }
    else if (n === 1) {
      [['marc', 285, 890, J, V], ['claire', 795, 890, C, B], ['odile', 285, 1400, B, V], ['paul', 795, 1400, '#3aa6d0', B]].forEach(([nom, x, y, fond, corps], i) => { const v = (u - i * TEMPS / 2) / 0.4; panneau(x, y, 480, fond, v); if (v > 0.5) picto([nom, x, y + 200, 222], t, corps, fond === B || fond === J ? C : J); });
    } else {
      ctx.fillStyle = J; ctx.fillRect(0, 1650, L * eio(u / 0.8), 270); ctx.fillStyle = V3; ctx.fillRect(0, 1650, L * eio(u / 0.8), 14);
      [['claire', 235, B], ['odile', 540, B], ['marc', 835, B]].forEach(([nom, x, c], i) => picto([nom, x, 1640 + 30 * (1 - eio(u / 0.5)), 305], t, c, [J, C, J][i]));
    }
    ecrire(ctx, t, textes, { titre: s => `900 ${s}px Figtree`, petit: s => `700 ${s}px Figtree`, couleur: B, mode: 'monte', y: [320, 270, 330], max: [142, 108, 152], petite: 66, largeur: 930 });
    return ecran;
  };
}
