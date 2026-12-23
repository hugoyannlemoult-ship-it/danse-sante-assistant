// Style « Encre et pinceau » : silhouettes à l'encre noire, brume et soleil rouge.
import { clamp, eo, mulberry, vnoise, TAU } from '../moteurs/lib-decoupe.js';
import { L, H, police, toile } from '../commun.js';
import { plan, SOLO, DIAGONALE, TRIO, uni, danser, ecrire, decor, nuages, grain, effacer, cercle } from '../base2d.js';

export async function creer(textes) {
  await police('Caveat Brush', 'CaveatBrush.ttf', '400');
  const ecran = toile(), ctx = ecran.getContext('2d'), a = toile(), A0 = nuages(L, H, 8, [10, 40, 160], 0.8), poils = grain(L, H, 0.5, 9, 3);
  const papier = decor(x => { x.fillStyle = '#f3eee2'; x.fillRect(0, 0, L, H); x.globalAlpha = 0.03; x.drawImage(nuages(L, H, 2), 0, 0); x.globalAlpha = 1; x.drawImage(grain(L, H, 0.045, 4, 2), 0, 0); });
  // Montagnes : une crête nette qui se perd dans la brume.
  const mont = (base, haut, g, alpha) => decor(x => {
    x.beginPath(); x.moveTo(-10, H);
    for (let i = 0; i <= 110; i++) { const p = i * 10; x.lineTo(p, base - haut * (0.25 + 0.75 * vnoise(i / 17 + g)) * (0.75 + 0.5 * vnoise(i / 5 + g * 3))); }
    x.lineTo(L + 10, H); x.closePath(); const d = x.createLinearGradient(0, base - haut, 0, base + 60); d.addColorStop(0, `rgba(40,44,50,${alpha})`); d.addColorStop(1, 'rgba(40,44,50,0)'); x.fillStyle = d; x.fill();
  });
  const monts = [mont(1080, 330, 3, 0.2), mont(1260, 270, 11, 0.3), mont(1430, 180, 27, 0.4)];
  // Grand cercle tracé d'un seul coup de pinceau.
  function enso(x, y, r, avance, epais = 46) {
    const A = effacer(a), n = 260, rnd = mulberry(5);
    for (let p = 0; p < 16; p++) {
      const d = (p / 15 - 0.5) * epais, fin = avance * (0.88 + rnd() * 0.12); A.beginPath();
      for (let i = 0; i <= n * fin; i++) { const v = i / n, an = -2.2 + v * TAU * 0.96, rr = r + d * (1.1 - 0.55 * v) + 9 * (vnoise(v * 9) - 0.5); A.lineTo(x + Math.cos(an) * rr, y + Math.sin(an) * rr); }
      A.strokeStyle = `rgba(24,22,24,${0.45 + rnd() * 0.5})`; A.lineWidth = 2 + rnd() * 5; A.lineCap = 'round'; A.stroke();
    }
    ctx.drawImage(a, 0, 0);
  }
  return function dessine(t) {
    const { n, u } = plan(t); ctx.drawImage(papier, 0, 0);
    monts.forEach((m, i) => { const d = (t - 6) * (4 + i * 5); ctx.drawImage(m, 0, 0, L, H, -60 + d - 40, 0, L + 200, H); });
    const soleil = [[540, 1010, 0], [770, 860, 105], [540, 1000, 250]][n];
    if (soleil[2]) { ctx.save(); ctx.globalCompositeOperation = 'multiply'; ctx.fillStyle = '#cf3a2b'; cercle(ctx, soleil[0], soleil[1], soleil[2] * eo(u / 0.8)); ctx.fill(); ctx.restore(); }
    if (n === 0) enso(540, 1090, 440, clamp(0.55 + u / 3)); 
    const qui = [SOLO, DIAGONALE, TRIO][n], A = effacer(a);
    qui.forEach((d, i) => { if (n === 1 && u < i * 0.5) return; danser(A, d, t, uni(A, '#17151a')); });
    // Encre plus sèche par endroits, comme un pinceau qui se vide.
    A.globalCompositeOperation = 'destination-out'; A.globalAlpha = 0.24; A.drawImage(A0, 0, 0); A.globalAlpha = 0.22; A.drawImage(poils, 0, 0);
    ctx.save(); ctx.globalCompositeOperation = 'multiply'; ctx.globalAlpha = 0.35; ctx.filter = 'blur(9px)'; ctx.drawImage(a, 0, 6); ctx.filter = 'none'; ctx.globalAlpha = 1; ctx.drawImage(a, 0, 0); ctx.restore();
    // Le sol : une touche d'encre diluée sous chaque danseur.
    qui.forEach(([nom, x, y, k], i) => { if (n === 1 && u < i * 0.5) return; ctx.fillStyle = 'rgba(30,28,32,.16)'; ctx.beginPath(); ctx.ellipse(x, y + 6, k * 0.5, k * 0.05, 0, 0, TAU); ctx.fill(); });
    ecrire(ctx, t, textes, { titre: s => `${s}px "Caveat Brush"`, petit: s => `${s}px "Caveat Brush"`, couleur: '#1b181c', mode: 'trace', max: [158, 118, 165], petite: 70 });
    return ecran;
  };
}
