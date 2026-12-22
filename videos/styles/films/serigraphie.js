// Style « Sérigraphie » (d'après Risograph Print de Lemo-Opuscar) : trois encres, trames et décalages.
import { makeRiso } from '../moteurs/riso.js';
import { clamp, lerp, eio, back } from '../moteurs/lib-decoupe.js';
import { L, H, TEMPS, COUPES, police, toile, tailleQuiTient } from '../commun.js';
import { TROUPE, pose, dessinerDanseur } from '../danseurs.js';

// Une couleur = densité de chaque encre (bleu, jaune, rose).
const encre = (b, j, r) => `rgb(${Math.round(b * 255)},${Math.round(j * 255)},${Math.round(r * 255)})`;
const PAPIER = encre(0, 0, 0), BLEU = encre(1, 0, 0);
const TENUES = {
  claire: { peau: encre(0, 0.12, 0.2), cheveux: encre(0.35, 0, 0), robe: BLEU, jambe: encre(0, 0.12, 0.2), chaussure: BLEU },
  marc: { peau: encre(0.12, 0.95, 0.5), cheveux: BLEU, haut: encre(0, 0, 1), jambe: BLEU, chaussure: encre(0, 0, 1) },
  odile: { peau: encre(0, 0.12, 0.2), cheveux: encre(1, 0, 0.95), robe: encre(0, 1, 0.9), jambe: encre(0, 0.12, 0.2), chaussure: BLEU, chaise: BLEU },
};

export async function creer(textes) {
  await police('Bricolage', 'BricolageGrotesque.ttf');
  const ecran = toile(), imprimer = makeRiso(ecran, L, H);
  const plaques = toile(), ctx = plaques.getContext('2d'), calque = toile(), C = calque.getContext('2d');

  const disque = (x, y, r, couleur, mode = 'lighter') => {
    ctx.globalCompositeOperation = mode; ctx.fillStyle = couleur;
    ctx.beginPath(); ctx.arc(x, y, Math.max(0, r), 0, 7); ctx.fill(); ctx.globalCompositeOperation = 'source-over';
  };
  function danseur(nom, t, x, pieds, k) {
    const perso = TROUPE[nom], teintes = TENUES[nom];
    C.setTransform(1, 0, 0, 1, 0, 0); C.clearRect(0, 0, L, H);
    C.translate(x, pieds); C.scale(k, -k);
    dessinerDanseur(C, perso, pose(perso, Math.floor(t * 12) / 12), (partie, regle) => {
      if (partie === 'visage') return;
      C.fillStyle = teintes[partie]; C.fill(regle || 'nonzero');
    });
    // Liseré de papier autour du personnage, comme une réserve d'impression.
    ctx.filter = 'brightness(0)';
    for (let i = 0; i < 12; i++) ctx.drawImage(calque, Math.cos(i * Math.PI / 6) * 7, Math.sin(i * Math.PI / 6) * 7);
    ctx.filter = 'none'; ctx.drawImage(calque, 0, 0);
  }
  function lignes(texte, t, debut, y, max, couleur = BLEU) {
    const f = s => `800 ${s}px Bricolage`, s = tailleQuiTient(ctx, texte, f, L - 170, max);
    ctx.font = f(s); ctx.fillStyle = couleur; ctx.textAlign = 'center';
    texte.forEach((l, i) => { if (t >= debut + i * TEMPS / 2) ctx.fillText(l, L / 2, y + i * s * 1.1); });
  }
  const sol = (y, couleur) => { ctx.fillStyle = couleur; ctx.fillRect(0, y, L, H - y); };

  return function dessine(t) {
    ctx.fillStyle = PAPIER; ctx.fillRect(0, 0, L, H);
    let plan = 0, balayage = [1e5, 1e5, 1e5];
    if (t < COUPES.message) {
      // Le bleu et le rose sont déjà imprimés ; le jaune arrive au deuxième temps.
      balayage = [1e5, lerp(-60, L + 200, clamp((t - TEMPS) / 0.6)), 1e5];
      disque(L / 2, 1010, 430 + 12 * Math.sin(t * 4.19), encre(0, 0, 0.95));
      sol(1440, encre(0.2, 1, 0));
      danseur('claire', t + 1.1, L / 2, 1510, 520);
      lignes(textes.accroche, t, -1, 300, 132);
    } else if (t < COUPES.fin) {
      plan = 1; const u = t - COUPES.message;
      const cases = [['claire', 300, 900, 290, encre(0, 0.95, 0)], ['marc', 765, 1160, 280, encre(0.3, 0.6, 0)], ['odile', 330, 1500, 270, encre(0, 0, 0.55)]];
      cases.forEach(([, x, y, r, c], i) => disque(x, y, r * back(clamp((u - i * TEMPS) / 0.4)), c));
      cases.forEach(([nom, x, y, r], i) => { if (u > i * TEMPS + 0.12) danseur(nom, t, x, y + r * 0.86, 285); });
      lignes(textes.message, t, COUPES.message, 230, 112);
    } else {
      plan = 2; const u = t - COUPES.fin, m = eio(u / 1.2);
      // Les trois disques se rejoignent : là où ils se croisent, une nouvelle couleur apparaît.
      disque(lerp(200, 345, m), 1230, 330, encre(0, 0.95, 0));
      disque(lerp(880, 735, m), 1230, 330, encre(0, 0, 0.8));
      disque(L / 2, lerp(1500, 1040, m), 300, encre(0.28, 0, 0));
      sol(1530, BLEU);
      danseur('claire', t, 240, 1560, 300); danseur('marc', t, 825, 1560, 300); danseur('odile', t, L / 2, 1590, 300);
      lignes([textes.activite], t, COUPES.fin, 330, 140);
      ctx.font = '700 62px Bricolage';
      if (u > TEMPS) ctx.fillText(textes.contact, L / 2, 450);
      if (u > 2 * TEMPS) {
        ctx.font = '800 66px Bricolage'; const l = ctx.measureText(textes.site).width + 70;
        ctx.fillStyle = encre(0, 0, 1); ctx.beginPath(); ctx.roundRect(L / 2 - l / 2, 498, l, 104, 52); ctx.fill();
        ctx.fillStyle = PAPIER; ctx.fillText(textes.site, L / 2, 572);
      }
    }
    const secousse = 9 * Math.exp(-(t % (3 * TEMPS)) * 9);
    imprimer(plaques, {
      off: [[0, 0], [4 + secousse, -3], [-4, 4 + secousse * 0.6]], rot: [0, 0.0012, -0.001],
      seed: Math.floor(t * 12), sheet: plan * 5 + 1, boil: 0.25, period: 8, sweep: balayage,
    });
    return ecran;
  };
}
