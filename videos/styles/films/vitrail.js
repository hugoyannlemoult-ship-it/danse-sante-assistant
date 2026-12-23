// Style « Vitrail » : verre coloré, plombs noirs, lumière qui traverse les carreaux.
import { mulberry, back, clamp, TAU } from '../moteurs/lib-decoupe.js';
import { L, H, police, toile } from '../commun.js';
import { plan, SOLO, TRIO, habiller, danser, ecrire, decor, nuages } from '../base2d.js';

const TEINTES = habiller({ claire: '#7b3fc4', marc: '#1f7fd1', odile: '#d8263c' }, { jambe: '#f3c79c', chaussure: '#e8a020', chaise: '#c97b1e' });
TEINTES.marc.jambe = '#1c3f8f';
const GAMMES = [['#1746a8', '#2b77d6', '#3fa9c9', '#f3b72e', '#e2572b'], ['#0f6b5c', '#2a9d6b', '#8cc34a', '#f1c232', '#2566b8'], ['#5a2a9c', '#9b3bb5', '#d93a6a', '#f08a32', '#f7c948']];

export async function creer(textes) {
  await police('Cinzel', 'Cinzel.ttf');
  const ecran = toile(), ctx = ecran.getContext('2d');
  const arche = c => { c.beginPath(); c.moveTo(50, 1870); c.lineTo(50, 520); c.bezierCurveTo(50, 230, 300, 60, 540, 40); c.bezierCurveTo(780, 60, 1030, 230, 1030, 520); c.lineTo(1030, 1870); c.closePath(); };
  // Carreaux rayonnants autour d'un soleil, légèrement irréguliers.
  const r = mulberry(12), anneaux = [0, 130, 260, 400, 560, 740, 950, 1200, 1500], secteurs = 16, cx = 540, cy = 1080;
  const noeuds = anneaux.map((a, i) => Array.from({ length: secteurs }, (_, j) => { const an = (j + (i % 2) / 2 + (r() - 0.5) * 0.35) / secteurs * TAU, d = a * (1 + (r() - 0.5) * 0.1); return [cx + Math.cos(an) * d, cy + Math.sin(an) * d]; }));
  const carreaux = [];
  for (let i = 0; i < anneaux.length - 1; i++) for (let j = 0; j < secteurs; j++) { const q = (j + 1) % secteurs; carreaux.push({ p: [noeuds[i][j], noeuds[i][q], noeuds[i + 1][q], noeuds[i + 1][j]], c: Math.min(4, Math.max(0, Math.round(4 - i * 0.6 + (r() - 0.5) * 1.8))), f: r() * TAU }); }
  const marbre = nuages(L, H, 4, [9, 26, 90]);
  const mur = decor(x => { x.fillStyle = '#0e0c12'; x.fillRect(0, 0, L, H); x.globalCompositeOperation = 'destination-out'; arche(x); x.fill(); x.globalCompositeOperation = 'source-over'; x.strokeStyle = '#2b2731'; x.lineWidth = 34; arche(x); x.stroke(); x.strokeStyle = '#07060a'; x.lineWidth = 12; x.stroke(); });

  return function dessine(t) {
    const { n, u } = plan(t), gamme = GAMMES[n];
    ctx.fillStyle = '#000'; ctx.fillRect(0, 0, L, H);
    for (const q of carreaux) {
      ctx.beginPath(); q.p.forEach(p => ctx.lineTo(...p)); ctx.closePath(); ctx.fillStyle = gamme[q.c]; ctx.fill();
      // Un rayon de lumière balaie la verrière.
      const vague = 0.5 + 0.5 * Math.sin(q.f + t * 1.4), balai = Math.exp(-((((q.p[0][0] + q.p[0][1] * 0.4) - (t * 330 - 300)) / 260) ** 2));
      ctx.fillStyle = `rgba(255,244,205,${0.1 * vague + 0.4 * balai})`; ctx.fill();
      ctx.strokeStyle = '#0a090c'; ctx.lineWidth = 11; ctx.lineJoin = 'round'; ctx.stroke();
    }
    ctx.beginPath(); ctx.ellipse(540, 1800, 900, 215, 0, 0, TAU); ctx.fillStyle = n === 1 ? '#1d5f86' : '#2d7d46'; ctx.fill(); ctx.lineWidth = 14; ctx.stroke();
    (n ? TRIO : SOLO).forEach((d, i) => danser(ctx, [d[0], d[1], d[2] + 60, d[3]], t, (partie, regle, nom) => {
      if (partie === 'visage') return;
      ctx.fillStyle = TEINTES[nom][partie]; ctx.fill(regle); ctx.strokeStyle = '#0a090c'; ctx.lineWidth = n ? 0.03 : 0.024; ctx.lineJoin = 'round'; ctx.stroke();
    }));
    ctx.save(); ctx.globalCompositeOperation = 'soft-light'; ctx.globalAlpha = 0.8; ctx.drawImage(marbre, 0, 0); ctx.restore();
    // Panneau de verre sombre pour les textes.
    const h = n === 0 ? 330 : n === 1 ? 400 : 400;
    ctx.save(); ctx.beginPath(); ctx.roundRect(110, 210, 860, h, 40); ctx.fillStyle = 'rgba(17,20,58,.93)'; ctx.fill(); ctx.lineWidth = 14; ctx.strokeStyle = '#0a090c'; ctx.stroke(); ctx.lineWidth = 3; ctx.strokeStyle = '#e9b949'; ctx.stroke(); ctx.restore();
    ecrire(ctx, t, textes, { titre: s => `800 ${s}px Cinzel`, petit: s => `700 ${s}px Cinzel`, couleur: '#fff2c9', largeur: 770, y: [345, 320, 345], max: [120, 92, 120], petite: 56 });
    ctx.drawImage(mur, 0, 0);
    return ecran;
  };
}
