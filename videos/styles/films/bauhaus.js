// Style « Bauhaus » : des danseurs faits de cercles, triangles et bâtons, sur la grille.
import { back, clamp, eio, lerp, TAU } from '../moteurs/lib-decoupe.js';
import { L, H, TEMPS, police, toile } from '../commun.js';
import { TROUPE, pose } from '../danseurs.js';
import { plan, SOLO, DIAGONALE, TRIO, ecrire, grain, cercle, instant } from '../base2d.js';

const N = '#1b1b22', R = '#e03a2c', J = '#f5bd1f', B = '#1f52b5', C = '#f3ecdc';
const HABITS = { claire: [R, N, J], marc: [B, N, J], odile: [J, R, N], nadia: [B, R, N] };

export async function creer(textes) {
  await police('Jost', 'Jost.ttf');
  const ecran = toile(), ctx = ecran.getContext('2d'), texture = grain(L, H, 0.05, 2, 2);
  function pantin([nom, x, y, k], t) {
    const perso = TROUPE[nom], p = pose(perso, instant(nom, t)), [corps, bras, jambe] = HABITS[nom];
    ctx.save(); ctx.translate(x, y); ctx.scale(k, -k); ctx.lineCap = 'round'; ctx.lineJoin = 'round';
    const baton = (pts, c, e) => { ctx.strokeStyle = c; ctx.lineWidth = e; ctx.beginPath(); pts.forEach(q => ctx.lineTo(...q)); ctx.stroke(); };
    if (perso.assis) { ctx.fillStyle = N; ctx.fillRect(-0.26, 0, 0.05, 0.98); ctx.fillRect(0.21, 0, 0.05, 0.46); ctx.fillRect(-0.26, 0.4, 0.52, 0.06); }
    for (const c of ['g', 'd']) { const j = p.jambes[c]; baton([j.hanche, j.genou, j.cheville], jambe, 0.06); ctx.fillStyle = N; ctx.beginPath(); ctx.arc(j.pied[0] + (c === 'g' ? -0.03 : 0.03), 0.005 + j.pied[1] - 0.03, 0.085, 0, Math.PI); ctx.fill(); }
    ctx.save(); ctx.translate(...p.hanches); ctx.rotate(p.inclinaison); ctx.fillStyle = corps;
    if (perso.tenue === 'robe') { ctx.beginPath(); ctx.moveTo(0, 0.5); const b = perso.assis ? -0.2 : -0.45, l = perso.assis ? 0.26 : 0.36; ctx.lineTo(-l - p.balance * 0.06, b); ctx.lineTo(l - p.balance * 0.06, b); ctx.closePath(); ctx.fill(); ctx.fillStyle = C; ctx.beginPath(); ctx.arc(0, 0.12, 0.05, 0, TAU); ctx.fill(); }
    else { ctx.fillRect(-0.17, -0.05, 0.34, 0.5); ctx.fillStyle = C; ctx.fillRect(-0.17, 0.12, 0.34, 0.05); }
    ctx.restore();
    for (const c of ['g', 'd']) { const b = p.bras[c]; baton([b.epaule, b.coude, b.poignet], bras, 0.055); ctx.fillStyle = N; ctx.beginPath(); ctx.arc(...b.main, 0.05, 0, TAU); ctx.fill(); }
    // Tête bicolore qui se penche.
    ctx.translate(...p.tete); ctx.rotate(p.penche * 2); ctx.fillStyle = N; ctx.beginPath(); ctx.arc(0, 0.01, 0.13, 0, TAU); ctx.fill(); ctx.fillStyle = jambe === N ? R : jambe; ctx.beginPath(); ctx.arc(0, 0.01, 0.13, -Math.PI / 2, Math.PI / 2); ctx.fill();
    ctx.restore();
  }
  const quart = (x, y, r, a, c) => { ctx.fillStyle = c; ctx.beginPath(); ctx.moveTo(x, y); ctx.arc(x, y, r, a, a + Math.PI / 2); ctx.closePath(); ctx.fill(); };
  return function dessine(t) {
    const { n, u } = plan(t), pas = i => back(clamp((u - i * TEMPS / 2) / 0.4), 1.3), temps = Math.floor(t / TEMPS), saut = temps + eio((t % TEMPS) / 0.3);
    ctx.fillStyle = [C, C, B][n]; ctx.fillRect(0, 0, L, H);
    if (n === 0) {
      ctx.fillStyle = J; cercle(ctx, 540, 1040, 430); ctx.fill(); ctx.fillStyle = B; ctx.fillRect(0, 1640, L, 280);
      ctx.save(); ctx.translate(120, 1480); ctx.rotate(saut * Math.PI / 6); ctx.fillStyle = R; ctx.fillRect(-85, -85, 170, 170); ctx.restore();
      ctx.save(); ctx.translate(965, 760); ctx.rotate(-saut * Math.PI / 4); quart(0, 0, 130, 0, B); quart(0, 0, 130, Math.PI, N); ctx.restore();
      ctx.strokeStyle = N; ctx.lineWidth = 6; ctx.beginPath(); ctx.moveTo(0, 640); ctx.lineTo(L, 640); ctx.stroke();
    } else if (n === 1) {
      ctx.fillStyle = J; ctx.fillRect(0, 620, 560 * pas(0), 520); ctx.fillStyle = R; ctx.fillRect(L - 520 * pas(1), 900, 520, 520); ctx.fillStyle = B; cercle(ctx, 320, 1500, 290 * pas(2)); ctx.fill();
      ctx.strokeStyle = N; ctx.lineWidth = 8; ctx.beginPath(); ctx.moveTo(560, 620); ctx.lineTo(560, H); ctx.moveTo(0, 1140); ctx.lineTo(560, 1140); ctx.moveTo(560, 1420); ctx.lineTo(L, 1420); ctx.stroke();
      ctx.save(); ctx.translate(850, 1680); ctx.rotate(saut * Math.PI / 2); quart(0, 0, 170, 0, N); quart(0, 0, 170, Math.PI, J); ctx.restore();
    } else {
      ctx.fillStyle = C; ctx.beginPath(); ctx.arc(540, 1660, 520 * pas(0), Math.PI, TAU); ctx.fill(); ctx.fillStyle = J; ctx.fillRect(0, 1660, L, 260); ctx.fillStyle = R; ctx.fillRect(0, 1660, L * eio(u / 1.5), 26);
    }
    const qui = [SOLO, [['nadia', 280, 1125, 260], ['marc', 820, 1405, 260], ['odile', 320, 1740, 290]], TRIO][n];
    qui.forEach((d, i) => { if (n !== 1 || u > i * TEMPS / 2 + 0.2) pantin([d[0], d[1], d[2] + (n === 1 ? 0 : 50), d[3]], t); });
    ctx.drawImage(texture, 0, 0);
    ecrire(ctx, t, textes, { titre: s => `800 ${s}px Jost`, petit: s => `600 ${s}px Jost`, couleur: [N, N, C], aligne: 'left', x: 80, largeur: 920, y: [330, 270, 320], max: [142, 106, 150], interligne: 1.04 });
    return ecran;
  };
}
