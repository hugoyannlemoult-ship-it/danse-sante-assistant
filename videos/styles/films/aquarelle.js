// Style « Aquarelle » : lavis transparents sur papier, une ronde peinte à la main.
import { clamp, eo, TAU } from '../moteurs/lib-decoupe.js';
import { L, H, police, toile } from '../commun.js';
import { plan, SOLO, RONDE, habiller, colore, visage, danser, ecrire, decor, nuages, grain, effacer } from '../base2d.js';
import { blob } from '../moteurs/papier-decoupe.js';

const TEINTES = habiller({ claire: '#7a5ab0', marc: '#3d7fc0', odile: '#e0604f', nadia: '#e0a72e', paul: '#5fa56a' }, { jambe: '#6d7788', chaise: '#a77c55', chaussure: '#5a5260' });
for (const n of ['claire', 'odile', 'nadia']) TEINTES[n].jambe = TEINTES[n].peau;

export async function creer(textes) {
  await Promise.all([police('Cormorant', 'CormorantItalique.ttf'), police('Caveat', 'Caveat.ttf')]);
  const ecran = toile(), ctx = ecran.getContext('2d'), a = toile(), b = toile();
  const eau = nuages(L, H, 21, [7, 18, 60], 0.75), fibres = grain(L, H, 0.05, 5, 2);
  const papier = decor(x => { x.fillStyle = '#f7f1e4'; x.fillRect(0, 0, L, H); x.globalAlpha = 0.035; x.drawImage(nuages(L, H, 3), 0, 0); x.globalAlpha = 1; x.drawImage(fibres, 0, 0); });
  // Un lavis : bord plus foncé, centre délavé, pigment irrégulier.
  function poser(source, alpha) {
    const B = effacer(b); B.drawImage(source, 0, 0); B.globalCompositeOperation = 'destination-out'; B.filter = 'blur(5px)'; B.globalAlpha = 0.85; B.drawImage(source, 0, 0);
    const A = source.getContext('2d'); A.setTransform(1, 0, 0, 1, 0, 0); A.globalCompositeOperation = 'destination-out'; A.globalAlpha = 0.2; A.drawImage(eau, 0, 0);
    ctx.save(); ctx.globalCompositeOperation = 'multiply'; ctx.globalAlpha = alpha; ctx.drawImage(source, 0, 0); ctx.globalAlpha = alpha * 0.75; ctx.drawImage(b, 0, 0); ctx.restore();
  }
  const tache = (x, y, rx, ry, couleur, g) => decor(c => {
    c.fillStyle = couleur; blob(c, x, y, rx, ry, 0.1, g, 40); c.fill();
    c.globalAlpha = 0.5; blob(c, x + rx * 0.1, y - ry * 0.1, rx * 0.72, ry * 0.7, 0.16, g + 3, 40); c.fill();
    c.globalAlpha = 0.65; c.globalCompositeOperation = 'destination-out'; c.drawImage(eau, 0, 0);
  });
  const soleil = tache(540, 1080, 470, 480, '#f3b08a', 3), sol = tache(540, 1610, 560, 190, '#e9c79b', 8), sol2 = tache(540, 1530, 590, 330, '#f0cfa2', 5), halo = tache(540, 1170, 520, 330, '#a9cfd8', 11);

  return function dessine(t) {
    const { n, u } = plan(t); ctx.drawImage(papier, 0, 0);
    const v = n ? eo(u / 1.4) : 0.86 + 0.14 * eo(u / 1.6);
    const lavis = (c, cx, cy) => { ctx.save(); ctx.globalCompositeOperation = 'multiply'; ctx.globalAlpha = 0.9 * v; ctx.translate(cx, cy); ctx.scale(0.75 + 0.25 * v, 0.75 + 0.25 * v); ctx.translate(-cx, -cy); ctx.drawImage(c, 0, 0); ctx.restore(); };
    if (n === 0) { lavis(soleil, 540, 1080); lavis(sol, 540, 1610); } else { lavis(halo, 540, 1170); lavis(sol2, 540, 1530); }
    const A = effacer(a);
    (n ? RONDE : SOLO).forEach((d, i) => { if (n === 1 && u < i * 0.25) return; A.globalAlpha = n === 1 ? clamp((u - i * 0.25) / 0.5) : 1; danser(A, d, t, colore(A, TEINTES), 12); });
    // Réserve : le papier reste clair sous les danseurs.
    const B = effacer(b); B.drawImage(a, 0, 0); B.globalCompositeOperation = 'source-in'; B.fillStyle = '#faf5ea'; B.fillRect(0, 0, L, H); ctx.drawImage(b, 0, 0);
    poser(a, 0.95);
    // Les sourires, à la plume.
    (n ? RONDE : SOLO).forEach((d, i) => { if (n !== 1 || u > i * 0.25 + 0.4) danser(ctx, d, t, partie => partie === 'visage' && visage(ctx, '#4a3440', 0.008), 12); });
    // Un ruban de couleur entoure la ronde sur l'écran de fin.
    if (n === 2) {
      ctx.save(); ctx.globalCompositeOperation = 'multiply'; ctx.lineCap = 'round'; const f = eo(u / 2.2) * TAU;
      [['#7a5ab0', 0], ['#3d7fc0', 9], ['#e0604f', 18]].forEach(([c, e]) => { ctx.strokeStyle = c; ctx.globalAlpha = 0.45; ctx.lineWidth = 13; ctx.beginPath(); ctx.ellipse(540, 1700 + e, 480 - e, 60 - e / 2, 0, Math.PI, Math.PI - f / 2, true); ctx.stroke(); }); ctx.restore();
    }
    ecrire(ctx, t, textes, { titre: s => `700 italic ${s}px Cormorant`, petit: s => `700 ${s}px Caveat`, couleur: '#3a2f45', mode: 'trace', max: [158, 118, 170], petite: 74 });
    return ecran;
  };
}
