// Style « Papiers découpés » : générique des années 60, aplats déchirés et barres qui tombent.
import { eo, mulberry, back, clamp } from '../moteurs/lib-decoupe.js';
import { L, H, TEMPS, police, toile } from '../commun.js';
import { plan, SOLO, TRIO, danser, ecrire, grain } from '../base2d.js';

const FONDS = [['#ef5a24', '#f6b22c', '#1c1a19'], ['#12857f', '#f4e7cb', '#ef5a24'], ['#f6b22c', '#ef5a24', '#1c1a19']];

export async function creer(textes) {
  await police('Londrina', 'LondrinaSolid.ttf', '900');
  const ecran = toile(), ctx = ecran.getContext('2d'), texture = grain(L, H, 0.07, 9, 2);
  // Morceau de papier aux bords irréguliers.
  function papier(x, y, l, h, couleur, g, a = 0) {
    const r = mulberry(g), d = 26, p = []; for (const [cx, cy] of [[0, 0], [0.35, 0], [0.7, 0], [1, 0], [1, 0.5], [1, 1], [0.6, 1], [0.25, 1], [0, 1], [0, 0.55]]) p.push([(cx - 0.5) * l + (r() - 0.5) * d * 1.6, (cy - 0.5) * h + (r() - 0.5) * d * 1.6]);
    ctx.save(); ctx.translate(x + l / 2, y + h / 2); ctx.rotate(a); ctx.fillStyle = couleur; ctx.beginPath(); p.forEach(q => ctx.lineTo(...q)); ctx.closePath(); ctx.fill(); ctx.restore();
  }
  return function dessine(t) {
    const { n, u } = plan(t), [fond, papier1, papier2] = FONDS[n], cran = Math.floor(t * 6);
    ctx.fillStyle = fond; ctx.fillRect(0, 0, L, H);
    const tombe = i => (n ? eo((u - i * 0.1) / 0.35) : 1);
    if (n === 0) {
      papier(130, 640, 820, 1040, papier1, 3 + cran % 2, 0.03); papier(-60, 1590, 1200, 420, papier2, 7);
      [0, 1, 2].forEach(i => papier(40 + i * 60, 560 - 140 + i * 90, 38, 520, papier2, 20 + i, 0.05 * (i - 1)));
    } else if (n === 1) {
      // Trois bandes descendent, un danseur par bande.
      [0, 1, 2].forEach(i => papier(45 + i * 340, 640 - 1500 * (1 - tombe(i * 2)), 310, 1350, [papier1, papier2, papier1][i], 30 + i, (i - 1) * 0.015));
    } else {
      [0, 1, 2, 3, 4, 5, 6].forEach(i => papier(20 + i * 152, 700 + 900 * (1 - tombe(i)) + (i % 2) * 90 + Math.abs(i - 3) * 60, 120, 1200, i % 2 ? papier1 : '#f4e7cb', 40 + i, (i - 3) * 0.02));
      papier(-60, 1640, 1200, 380, papier2, 50);
    }
    const qui = [SOLO, [['nadia', 200, 1760, 370], ['paul', 540, 1800, 370], ['claire', 880, 1760, 370]], TRIO][n];
    qui.forEach((d, i) => {
      if (n === 1 && u < 0.35 + i * 0.2) return; const e = [d[0], d[1], d[2] + (n === 1 ? 0 : 70), d[3]], noir = n !== 1 || i !== 1 ? '#1c1a19' : '#1c1a19', clair = n === 2 ? '#fffaf0' : '#f4e7cb';
      // Découpe claire décalée derrière la silhouette sombre.
      for (const [dx, dy, c] of [[-13, -9, clair], [0, 0, noir]]) { ctx.save(); ctx.translate(dx, dy); danser(ctx, e, t, (p, r, nom) => { if (p === 'visage') return; ctx.fillStyle = c === noir && ['robe', 'haut'].includes(p) ? { claire: '#c92a1d', marc: '#12857f', odile: '#fffaf0', nadia: '#ef5a24', paul: '#f6b22c' }[nom] : c; ctx.fill(r); }, 8); ctx.restore(); }
    });
    ctx.drawImage(texture, 0, 0);
    ecrire(ctx, t, textes, { titre: s => `900 ${s}px Londrina`, petit: s => `900 ${s}px Londrina`, couleur: ['#fff6e2', '#fff6e2', '#1c1a19'], majuscules: true, mode: 'coupe', max: [170, 128, 190], y: [320, 270, 330], petite: 78, interligne: 1.02,
      // Lettres posées une à une, un peu de travers.
      ligne: (c, l, x, y, s, { genre, i }) => {
        if (genre === 'petit') { c.fillText(l, x, y); return; }
        const large = c.measureText(l).width; let px = x - large / 2; const r = mulberry(i * 31 + l.length); c.textAlign = 'left';
        for (const lettre of l) { c.save(); c.translate(px, y + (r() - 0.5) * s * 0.09); c.rotate((r() - 0.5) * 0.09); c.fillText(lettre, 0, 0); c.restore(); px += c.measureText(lettre).width; }
      } });
    return ecran;
  };
}
