// Style « Silhouettes au couchant » (d'après Silhouette Rhythm de Lemo-Opuscar).
import { SKY } from '../moteurs/ciel.js';
import { clamp, lerp, ss, eio, back } from '../moteurs/lib-decoupe.js';
import { L, H, TEMPS, COUPES, DUREE, police, toile, tailleQuiTient } from '../commun.js';
import { TROUPE, pose, dessinerDanseur } from '../danseurs.js';

const FOCALE = 3 * H, CREME = '#fff0cf', GAUCHE = 90;

export async function creer(textes) {
  await Promise.all([police('Anton', 'Anton.ttf', '400'), police('Barlow Condensed', 'BarlowCondensed.ttf', '500')]);
  const ecran = toile(), ciel = toile(), peindreCiel = SKY.make(ciel);
  const formes = toile(), reflets = toile(), lueurs = toile();
  const ctx = ecran.getContext('2d'), F = formes.getContext('2d'), R = reflets.getContext('2d'), X = lueurs.getContext('2d');

  function danseur(perso, t, x, pieds, k) {
    const p = pose(perso, t);
    for (const [c, sens] of [[F, -1], [R, 1]]) {
      c.save(); c.translate(x, pieds); c.scale(k, sens * k); c.fillStyle = '#000';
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
  function lignes(texte, t, debut, y, max) {
    const f = s => `${s}px Anton`, s = tailleQuiTient(ctx, texte, f, L - 2 * GAUCHE, max);
    ctx.font = f(s); ctx.fillStyle = CREME; ctx.textBaseline = 'alphabetic';
    texte.forEach((ligne, i) => {
      const u = clamp((t - debut - i * TEMPS / 2) / 0.2);
      if (u <= 0) return;
      ctx.globalAlpha = u; ctx.fillText(ligne, GAUCHE, y + i * s * 1.22 + 26 * (1 - back(u))); ctx.globalAlpha = 1;
    });
    return y + texte.length * s * 1.22;
  }

  return function dessine(t) {
    for (const c of [F, R, X]) c.clearRect(0, 0, L, H);
    const avance = t / DUREE;
    let horizon, soleil, rayon;
    if (t < COUPES.message) {
      const zoom = 1 + 0.05 * ss(t / COUPES.message), k = 500 * zoom, pieds = 1500;
      horizon = 1400; soleil = [0, 400 - 25 * t]; rayon = 420 * zoom;
      danseur(TROUPE.claire, t + 1.1, L / 2, pieds, k); ronds(t, L / 2, pieds, k, 3 * TEMPS);
    } else {
      // Plan large : chacun danse à sa cadence, puis tout le monde se retrouve pour la fin.
      const recul = eio((t - COUPES.message) / 4), k = lerp(345, 310, recul), pieds = 1500;
      horizon = 1425; soleil = [0, lerp(330, 60, (t - COUPES.message) / (DUREE - COUPES.message))]; rayon = 360;
      const groupe = [[TROUPE.claire, -1.02], [TROUPE.odile, 0], [TROUPE.marc, 1.02]];
      for (const [perso, x] of groupe) {
        const px = L / 2 + x * k;
        danseur(perso, t, px, pieds, k); ronds(t, px, pieds, k, perso.mesure / 2);
      }
    }
    const battement = Math.exp(-(t % (3 * TEMPS)) * 4);
    peindreCiel({
      T: t, hor: horizon, fpx: FOCALE, yaw: 0, cx: 0, ch: 1, sun: [soleil[0] / FOCALE, soleil[1] / FOCALE],
      sunR: rayon / FOCALE, ph: 0.35 + 0.65 * avance, pulse: battement * 0.6, flash: 0, rays: 1, vs: 3,
    }, [formes, reflets, lueurs]);
    ctx.drawImage(ciel, 0, 0);

    if (t < COUPES.message) lignes(textes.accroche, t, -0.8, 290, 150);
    else if (t < COUPES.fin) lignes(textes.message, t, COUPES.message, 280, 116);
    else {
      const bas = lignes([textes.activite], t, COUPES.fin, 320, 150);
      ctx.font = '64px "Barlow Condensed"';
      [textes.contact, textes.site].forEach((ligne, i) => {
        ctx.globalAlpha = clamp((t - COUPES.fin - TEMPS * (i + 1)) / 0.3);
        ctx.fillText(ligne, GAUCHE, bas - 60 + i * 80);
      });
      ctx.globalAlpha = 1;
    }
    return ecran;
  };
}
