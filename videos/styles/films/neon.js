// Style « Néons » : enseignes lumineuses sur un mur de briques, la nuit.
import { hash, TAU } from '../moteurs/lib-decoupe.js';
import { TEXTES, chargerPolice } from '../charte.js';
import { teinteChoisie, decorChoisi, sansTeinte, suivreTeinte } from '../variante.js';
import { L, H, toile } from '../commun.js';
import { grandsContours, tracer, ecrire, decor, effacer } from '../base2d.js';
import { scene, visible, poserCouche } from '../mise-en-scene.js';

// Les tubes : bleu, violet, rouge du logo, éclaircis pour briller ; la variante choisit le premier.
const BLEU = '#6b78ff', VIOLET = '#a874ff', PRUNE = '#ff62c0', ROUGE = '#ff4650', OR = '#ffc46b';
const [A1, A2, A3] = { violet: [VIOLET, ROUGE, BLEU], prune: [PRUNE, BLEU, VIOLET], rouge: [ROUGE, VIOLET, BLEU] }[teinteChoisie] ?? [BLEU, ROUGE, VIOLET];
const TUBES = { claire: A1, marc: A2, odile: OR, nadia: A3, paul: A1, mei: A2, ines: A3 };

// L'enseigne derrière les danseurs : des cercles qui tournent, des rayons ou une arche.
function enseigne(A, c, au, t, tube) {
  const [x, y] = au(0, 1.45), m = c.zoom * 0.75, couleurs = [A3, A1, A2], allumee = Math.floor(t / 0.75) % 3;
  if (decorChoisi === 1) {
    for (let i = 0; i < 18; i++) {
      const a = i / 18 * TAU + t * 0.06, long = 1.75 + 0.35 * (i % 2);
      A.beginPath(); A.moveTo(x + Math.cos(a) * 0.95 * m, y + Math.sin(a) * 0.95 * m); A.lineTo(x + Math.cos(a) * long * m, y + Math.sin(a) * long * m); tube(couleurs[i % 3], 9, 0.3 + 0.4 * (i % 3 === allumee));
    }
  } else if (decorChoisi === 2) {
    for (let k = 0; k < 3; k++) {
      const r = (1.5 - 0.17 * k) * m, [, bas] = au(0, -0.12);
      A.beginPath(); A.moveTo(x - r, bas); A.lineTo(x - r, y); A.arc(x, y, r, Math.PI, 0); A.lineTo(x + r, bas); tube(couleurs[k], 9, 0.4 + 0.4 * (allumee === k));
    }
  } else for (let k = 0; k < 3; k++) {
    const d = t * (k % 2 ? 0.25 : -0.25);
    A.beginPath(); A.arc(x, y, (1.45 - 0.1 * k) * m, -1.35 + 0.15 * k + d, 4.2 + d); tube(couleurs[k], 9, 0.45 + 0.35 * (allumee === k));
  }
}

export async function creer(textes) {
  await chargerPolice(); suivreTeinte(310);
  const ecran = toile(), ctx = ecran.getContext('2d'), a = toile(), flou = toile(L / 4, H / 4), F = flou.getContext('2d');
  const mur = decor(x => { x.fillStyle = '#0d0a14'; x.fillRect(0, 0, L, H); for (let j = 0; j < 40; j++) for (let i = -1; i < 9; i++) { const v = hash(i * 13 + j * 71); x.fillStyle = `rgb(${34 + v * 20 | 0},${22 + v * 12 | 0},${40 + v * 16 | 0})`; x.beginPath(); x.roundRect(i * 136 + (j % 2) * 68 + 4, j * 50 + 4, 128, 42, 4); x.fill(); } const d = x.createLinearGradient(0, 0, 0, H); d.addColorStop(0, 'rgba(5,3,12,.45)'); d.addColorStop(0.5, 'rgba(5,3,12,.1)'); d.addColorStop(1, 'rgba(5,3,12,.75)'); x.fillStyle = d; x.fillRect(0, 0, L, H); });
  // Un tube grésille avant de s'allumer, lentement : moins de trois éclairs par seconde.
  const allume = (v, g) => (v < 0 ? 0 : v > 0.55 ? 1 : hash(Math.floor(v * 9) + g) > 0.45 ? 1 : 0.12);
  return t => sansTeinte(() => dessine(t)); // seul le mur prend la teinte de la variante
  function dessine(t) {
    const A = effacer(a); A.lineCap = A.lineJoin = 'round';
    const tube = (couleur, e, alpha = 1) => { A.globalAlpha = alpha; A.strokeStyle = couleur; A.lineWidth = e; A.stroke(); A.strokeStyle = 'rgba(255,255,255,.88)'; A.lineWidth = e * 0.36; A.stroke(); A.globalAlpha = 1; };
    const { camera: c, qui, plan: p, u: v } = scene(t), au = (x, h) => [L / 2 + (x - c.x) * c.zoom * 0.75, c.sol - h * c.zoom * 0.75];
    ctx.drawImage(mur, 0, 0); poserCouche(ctx, mur, c, 2);
    enseigne(A, c, au, t, tube);
    qui.forEach((d, i) => {
      if (!visible(d)) return;
      // À chaque coupe, les tubes se rallument l'un après l'autre.
      const force = p ? allume(v - i * 0.12 + 0.1, i * 7 + p) : 1; if (!force) return;
      grandsContours(d, t).forEach(bord => { tracer(A, bord); tube(d[0] === 'couple' && bord.danseur ? A2 : TUBES[d[0]] ?? A1, Math.min(18, Math.max(7, d[3] / 34)), force); });
    });
    A.beginPath(); A.moveTo(60, c.sol + 100); A.lineTo(1020, c.sol + 100); tube(OR, 9, 0.8);
    ecrire(A, t, textes, { ...TEXTES, mode: 'coupe',
      ligne: (c, l, x, y, s, { u: v, i, n: m, genre }) => { c.globalAlpha = allume(v, i * 11 + m); const teinte = genre === 'petit' ? A3 : A1; c.strokeStyle = teinte; c.lineWidth = s * 0.05; c.lineJoin = 'round'; c.strokeText(l, x, y); c.fillStyle = '#fffaf2'; c.fillText(l, x, y); } });
    // Halo : l'image réduite, floutée, ajoutée en lumière.
    F.globalCompositeOperation = 'copy'; F.filter = 'blur(4px)'; F.drawImage(a, 0, 0, L / 4, H / 4);
    ctx.save(); ctx.globalCompositeOperation = 'lighter'; ctx.drawImage(flou, 0, 0, L, H); F.filter = 'blur(16px)'; F.drawImage(a, 0, 0, L / 4, H / 4); ctx.drawImage(flou, 0, 0, L, H); ctx.globalAlpha = 0.25; ctx.drawImage(flou, 0, 0, L, H); ctx.restore(); ctx.drawImage(a, 0, 0);
    return ecran;
  }
}
