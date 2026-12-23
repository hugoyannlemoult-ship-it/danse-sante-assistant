// Style « Affiche suisse » : typographie géante, grille stricte, noir, blanc et rouge.
import { eio, eo, lerp, clamp } from '../moteurs/lib-decoupe.js';
import { L, H, TEMPS, COUPES, police, toile } from '../commun.js';
import { plan, uni, danser, ecrire, cercle } from '../base2d.js';

const N = '#111', B = '#f4f3ef', R = '#e3201b';

export async function creer(textes) {
  await police('Archivo', 'Archivo.ttf');
  const ecran = toile(), ctx = ecran.getContext('2d'), geant = s => `900 ${s}px Archivo`;
  const mots = textes.activite.split(/\s+/);
  return function dessine(t) {
    const { n, u } = plan(t); ctx.textAlign = 'left';
    if (n === 0) {
      ctx.fillStyle = B; ctx.fillRect(0, 0, L, H); const r = 560 + 26 * Math.sin(t * 2.8);
      ctx.fillStyle = R; cercle(ctx, 660, 1270, r); ctx.fill();
      // Très gros plan : le mouvement déborde du cadre.
      danser(ctx, ['claire', 590, 1950, lerp(690, 730, u / 4.5)], t, uni(ctx, N));
      ctx.fillStyle = B; ctx.fillRect(0, 0, L, 560); ctx.fillStyle = N; ctx.fillRect(70, 556, 940, 8);
    } else if (n === 1) {
      // Trois colonnes, trois cadences : les fonds s'inversent à tour de rôle.
      ctx.fillStyle = B; ctx.fillRect(0, 0, L, H);
      [['claire', N, B], ['marc', R, N], ['nadia', B, R]].forEach(([nom, fond, corps], i) => {
        const v = eo((u - i * 0.18) / 0.6), x = i * 360, h = (H - 620) * v; ctx.save(); ctx.beginPath(); ctx.rect(x, i % 2 ? 620 : H - h, 360, h); ctx.clip();
        ctx.fillStyle = fond; ctx.fillRect(x, 620, 360, H - 620); danser(ctx, [nom, x + 180, 1790, 520], t, uni(ctx, corps)); ctx.restore();
      });
      ctx.fillStyle = N; ctx.fillRect(70, 612, 940 * eio(u / 0.8), 8);
    } else {
      ctx.fillStyle = R; ctx.fillRect(0, 0, L, H);
      // Le nom de l'activité défile en géant derrière les danseurs.
      ctx.fillStyle = 'rgba(17,17,17,.13)'; ctx.font = geant(520); mots.forEach((m, i) => ctx.fillText(m, lerp(60, -240, u / 4.5) * (i % 2 ? -1 : 1) - (i % 2 ? 420 : 0), 1230 + i * 420));
      [['claire', 235], ['odile', 540], ['marc', 835]].forEach(([nom, x], i) => danser(ctx, [nom, x, 1740 + 300 * (1 - eo((u - i * 0.12) / 0.5)), 310], t, uni(ctx, i === 1 ? N : B)));
      ctx.fillStyle = N; ctx.fillRect(0, 1744, L, H);
    }
    ecrire(ctx, t, textes, { titre: s => `900 ${s}px Archivo`, petit: s => `700 ${s}px Archivo`, couleur: [N, N, B], aligne: 'left', x: 70, largeur: 940, mode: 'trace', y: [330, 270, 320], max: [150, 118, 160], interligne: 1.02, petite: 62 });
    return ecran;
  };
}
