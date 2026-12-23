// Style « Silhouettes au couchant » (d'après Silhouette Rhythm de Lemo-Opuscar).
import { SKY } from '../moteurs/ciel.js';
import { lerp, ss, eio } from '../moteurs/lib-decoupe.js';
import { L, H, TEMPS, COUPES, DUREE, toile } from '../commun.js';
import { TEXTES, chargerPolice } from '../charte.js';
import { teinteChoisie } from '../variante.js';
import { SOLO, TRIO, ecrire } from '../base2d.js';
import { TROUPE, pose, dessinerDanseur } from '../danseurs.js';

const FOCALE = 3 * H;
// Le ciel, la mer et les reflets sont flous par nature : les calculer en petit puis les agrandir
// divise le temps de rendu par sept. Les silhouettes sont ensuite posées en pleine définition.
const REDUCTION = 1 / 3;
// Six couleurs de l'horizon au zénith, du soleil couchant au bleu nuit du logo.
const CIELS = {
  rouge: [[1, 0.72, 0.36], [1, 0.45, 0.24], [0.93, 0.17, 0.2], [0.68, 0.09, 0.3], [0.34, 0.07, 0.38], [0.13, 0.05, 0.28]],
  prune: [[1, 0.7, 0.46], [1, 0.42, 0.38], [0.9, 0.2, 0.42], [0.58, 0.12, 0.5], [0.3, 0.1, 0.5], [0.12, 0.06, 0.34]],
  violet: [[1, 0.68, 0.5], [0.96, 0.44, 0.5], [0.7, 0.26, 0.66], [0.42, 0.17, 0.68], [0.24, 0.12, 0.56], [0.1, 0.06, 0.34]],
  bleu: [[1, 0.7, 0.5], [0.9, 0.5, 0.56], [0.5, 0.36, 0.82], [0.25, 0.29, 0.83], [0.15, 0.16, 0.58], [0.06, 0.06, 0.3]],
};

export async function creer(textes) {
  await chargerPolice();
  const ecran = toile(), petit = () => toile(L * REDUCTION, H * REDUCTION), ciel = petit(), peindreCiel = SKY.make(ciel);
  const formes = toile(), reflets = petit(), lueurs = petit(), ombres = petit();
  const ctx = ecran.getContext('2d'), F = formes.getContext('2d'), R = reflets.getContext('2d'), X = lueurs.getContext('2d'), O = ombres.getContext('2d');
  for (const c of [R, X, O]) c.scale(REDUCTION, REDUCTION);
  ctx.imageSmoothingQuality = 'high';

  function danseur(perso, t, x, pieds, k) {
    const p = pose(perso, t);
    for (const [c, sens] of [[F, -1], [R, 1]]) {
      c.save(); c.translate(x, pieds); c.scale(k, sens * k); c.fillStyle = '#0a0410';
      dessinerDanseur(c, perso, p, (partie, regle) => partie !== 'visage' && c.fill(regle || 'nonzero'));
      c.restore();
    }
  }
  // Un rond dans l'eau part des pieds à chaque temps.
  function ronds(t, x, pieds, k, cadence) {
    for (let n = 0; n < 4; n++) {
      const age = t % cadence + n * cadence, u = age / (3.2 * cadence);
      if (u >= 1 || age > t) continue;
      X.lineWidth = 5 * (1 - u) + 1; X.strokeStyle = `rgba(255,255,255,${0.75 * (1 - u)})`;
      X.beginPath(); X.ellipse(x, pieds, k * (0.2 + 0.75 * u), k * (0.03 + 0.1 * u), 0, 0, 7); X.stroke();
    }
  }
  return function dessine(t) {
    for (const c of [F, R, X, O]) c.clearRect(0, 0, L, H);
    const avance = t / DUREE;
    let horizon, soleil, rayon;
    if (t < COUPES.message) {
      const zoom = 1 + 0.05 * ss(t / COUPES.message), k = 500 * zoom, pieds = 1500;
      horizon = 1400; soleil = [0, 400 - 25 * t]; rayon = 420 * zoom;
      for (const [nom, x, y, taille] of SOLO) {
        const e = taille / 520, sol = pieds + (y - 1600);
        danseur(TROUPE[nom], t + (nom === 'claire' ? 1.1 : 0), x, sol, k * e); ronds(t, x, sol, k * e, 3 * TEMPS);
      }
    } else {
      // Plan large : chacun danse à sa cadence, puis tout le monde se retrouve pour la fin.
      const recul = eio((t - COUPES.message) / 4), k = lerp(345, 310, recul), pieds = 1500;
      horizon = 1425; soleil = [0, lerp(330, 60, (t - COUPES.message) / (DUREE - COUPES.message))]; rayon = 360;
      for (const [nom, x, y, taille] of TRIO) {
        const e = taille / 300, px = L / 2 + (x - L / 2) * k * 1.02 / 295, sol = pieds + (y - 1610) * 0.8;
        danseur(TROUPE[nom], t, px, sol, k * e); ronds(t, px, sol, k * e, TROUPE[nom].mesure / 2);
      }
    }
    const battement = Math.exp(-(t % (3 * TEMPS)) * 4);
    O.drawImage(formes, 0, 0);
    peindreCiel({
      T: t, hor: horizon * REDUCTION, fpx: FOCALE * REDUCTION, ciel: CIELS[teinteChoisie] ?? CIELS.rouge, yaw: 0, cx: 0, ch: 1, sun: [soleil[0] / FOCALE, soleil[1] / FOCALE],
      sunR: rayon / FOCALE, ph: 0.35 + 0.65 * avance, pulse: battement * 0.6, flash: 0, rays: 1, vs: 3,
    }, [ombres, reflets, lueurs]);
    ctx.drawImage(ciel, 0, 0, L, H); ctx.drawImage(formes, 0, 0);
    ecrire(ctx, t, textes, { ...TEXTES, ligne: (c, l, x, y) => { c.shadowColor = 'rgba(30,8,50,.55)'; c.shadowBlur = 22; c.fillText(l, x, y); } });
    return ecran;
  };
}
