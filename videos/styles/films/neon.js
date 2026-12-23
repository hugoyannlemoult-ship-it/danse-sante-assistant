// Style « Néons » : enseignes lumineuses sur un mur de briques, la nuit.
import { clamp, hash, eo, TAU } from '../moteurs/lib-decoupe.js';
import { TEXTES, chargerPolice } from '../charte.js';
import { teinteChoisie, sansTeinte, suivreTeinte } from '../variante.js';
import { L, H, toile } from '../commun.js';
import { plan, SOLO, TRIO, contour, tracer, ecrire, decor, effacer } from '../base2d.js';

// Les tubes : bleu, violet, rouge du logo, éclaircis pour briller ; la variante choisit le premier.
const BLEU = '#6b78ff', VIOLET = '#a874ff', PRUNE = '#ff62c0', ROUGE = '#ff4650', OR = '#ffc46b';
const [A1, A2, A3] = { violet: [VIOLET, ROUGE, BLEU], prune: [PRUNE, BLEU, VIOLET], rouge: [ROUGE, VIOLET, BLEU] }[teinteChoisie] ?? [BLEU, ROUGE, VIOLET];
const TUBES = { claire: A1, marc: A2, odile: OR, nadia: A3, paul: A1 };

export async function creer(textes) {
  await chargerPolice(); suivreTeinte(310);
  const ecran = toile(), ctx = ecran.getContext('2d'), a = toile(), flou = toile(L / 4, H / 4), F = flou.getContext('2d');
  const mur = decor(x => { x.fillStyle = '#0d0a14'; x.fillRect(0, 0, L, H); for (let j = 0; j < 40; j++) for (let i = -1; i < 9; i++) { const v = hash(i * 13 + j * 71); x.fillStyle = `rgb(${34 + v * 20 | 0},${22 + v * 12 | 0},${40 + v * 16 | 0})`; x.beginPath(); x.roundRect(i * 136 + (j % 2) * 68 + 4, j * 50 + 4, 128, 42, 4); x.fill(); } const d = x.createLinearGradient(0, 0, 0, H); d.addColorStop(0, 'rgba(5,3,12,.45)'); d.addColorStop(0.5, 'rgba(5,3,12,.1)'); d.addColorStop(1, 'rgba(5,3,12,.75)'); x.fillStyle = d; x.fillRect(0, 0, L, H); });
  // Un tube grésille avant de s'allumer, lentement : moins de trois éclairs par seconde.
  const allume = (v, g) => (v < 0 ? 0 : v > 0.55 ? 1 : hash(Math.floor(v * 9) + g) > 0.45 ? 1 : 0.12);
  return t => sansTeinte(() => dessine(t)); // seul le mur prend la teinte de la variante
  function dessine(t) {
    const { n, u } = plan(t), A = effacer(a); ctx.drawImage(mur, 0, 0); A.lineCap = A.lineJoin = 'round';
    const tube = (couleur, e, alpha = 1) => { A.globalAlpha = alpha; A.strokeStyle = couleur; A.lineWidth = e; A.stroke(); A.strokeStyle = 'rgba(255,255,255,.88)'; A.lineWidth = e * 0.36; A.stroke(); A.globalAlpha = 1; };
    // Décor : cercle, éclairs de piste, ligne de sol.
    if (n !== 1) { const r = n ? 410 : 455; for (let k = 0; k < 3; k++) { A.beginPath(); A.arc(540, n ? 1230 : 1110, r - k * 30, -1.35 + 0.15 * k + t * (k % 2 ? 0.25 : -0.25), 4.2 + t * (k % 2 ? 0.25 : -0.25)); tube([A3, A1, A2][k], 9, 0.45 + 0.35 * (Math.floor(t / 0.75) % 3 === k)); } }
    else for (let k = 0; k < 3; k++) { A.beginPath(); A.roundRect(38 + k * 338, 680, 328, 1040, 60); tube([A1, A2, A3][k], 9, 0.8 * allume(u - k * 0.45, k * 9)); }
    const qui = [SOLO, [['nadia', 202, 1660, 262], ['marc', 540, 1660, 262], ['claire', 878, 1660, 262]], TRIO][n];
    qui.forEach((d, i) => { const v = n === 1 ? allume(u - i * 0.45 - 0.15, i * 7) : n === 2 ? allume(u - i * 0.15, i * 5) : 1; if (!v) return; const pts = contour(d, t); tracer(A, pts); tube(n === 1 ? [A1, A2, A3][i] : TUBES[d[0]], n ? 12 : 16, v); });
    A.beginPath(); A.moveTo(60, 1770); A.lineTo(1020, 1770); tube(OR, 9, 0.8);
    ecrire(A, t, textes, { ...TEXTES, mode: 'coupe',
      ligne: (c, l, x, y, s, { u: v, i, n: m, genre }) => { c.globalAlpha = allume(v, i * 11 + m); const teinte = genre === 'petit' ? A3 : A1; c.strokeStyle = teinte; c.lineWidth = s * 0.05; c.lineJoin = 'round'; c.strokeText(l, x, y); c.fillStyle = '#fffaf2'; c.fillText(l, x, y); } });
    // Halo : l'image réduite, floutée, ajoutée en lumière.
    F.globalCompositeOperation = 'copy'; F.filter = 'blur(4px)'; F.drawImage(a, 0, 0, L / 4, H / 4);
    ctx.save(); ctx.globalCompositeOperation = 'lighter'; ctx.drawImage(flou, 0, 0, L, H); F.filter = 'blur(16px)'; F.drawImage(a, 0, 0, L / 4, H / 4); ctx.drawImage(flou, 0, 0, L, H); ctx.globalAlpha = 0.25; ctx.drawImage(flou, 0, 0, L, H); ctx.restore(); ctx.drawImage(a, 0, 0);
    return ecran;
  }
}
