// Les danseurs, communs à tous les styles : une pose calculée à l'instant t, puis un dessin
// plein (dessinerDanseur) ou un contour d'un seul trait (contourDanseur).
// Unités : mètres, y vers le haut, origine au sol entre les deux pieds.
import { lerp, ss, TAU } from './moteurs/lib-decoupe.js';

const polaire = ([x, y], angle, longueur, cote) =>
  [x + cote * Math.sin(angle) * longueur, y - Math.cos(angle) * longueur];

// Genou placé par la loi des cosinus, plié vers l'extérieur.
function genou([hx, hy], [px, py], cuisse, tibia, cote) {
  const dx = px - hx, dy = py - hy;
  const d = Math.min(Math.hypot(dx, dy), cuisse + tibia - 1e-4);
  const a = Math.acos((cuisse * cuisse + d * d - tibia * tibia) / (2 * cuisse * d));
  const base = Math.atan2(dy, dx) + cote * a;
  return [hx + Math.cos(base) * cuisse, hy + Math.sin(base) * cuisse];
}

// perso : { tenue: 'robe' | 'pantalon', coiffure: 'chignon' | 'court' | 'carre', assis,
//           mesure (secondes par balancement complet), decalage, bras: 'couronne' | 'alterne' | 'ouvert' }
export function pose(perso, t) {
  const phase = TAU * (t / perso.mesure + perso.decalage);
  const balance = Math.sin(phase);
  const ampleur = perso.assis ? 0.35 : 1;
  const hanches = [0.1 * balance * ampleur, perso.assis ? 0.56 : 0.885 - 0.015 * (1 - Math.abs(balance))];
  const inclinaison = -0.13 * balance * (perso.assis ? 1.3 : 1);
  const buste = 0.47;
  const cou = [hanches[0] - Math.sin(inclinaison) * buste, hanches[1] + Math.cos(inclinaison) * buste];
  const penche = inclinaison * 0.5 + 0.1 * Math.sin(phase - 0.9);
  const tete = [cou[0] - Math.sin(penche) * 0.19, cou[1] + Math.cos(penche) * 0.19];

  const bras = {}, jambes = {};
  for (const [nom, cote] of [['g', -1], ['d', 1]]) {
    const epaule = [cou[0] + cote * 0.148 * Math.cos(inclinaison), cou[1] - 0.055 + cote * 0.148 * Math.sin(inclinaison)];
    let leve;
    if (perso.bras === 'couronne') leve = 0.5 - 0.5 * Math.cos(phase / 2 + (cote > 0 ? 0 : 0.35));
    else if (perso.bras === 'alterne') leve = 0.5 + 0.5 * cote * Math.sin(phase - 0.5);
    else leve = 0.42 + 0.2 * Math.sin(phase + cote * 0.7);
    leve = ss(leve);
    const haut = lerp(0.42, 2.5, leve), avant = haut + lerp(-0.3, 0.55, leve);
    const coude = polaire(epaule, haut, 0.27, cote);
    const poignet = polaire(coude, avant, 0.235, cote);
    bras[nom] = { epaule, coude, poignet, main: polaire(poignet, avant + 0.1, 0.075, cote) };

    const hanche = [hanches[0] + cote * 0.085, hanches[1] - 0.02];
    if (perso.assis) {
      const pied = [cote * 0.15, 0.03 + 0.05 * Math.max(0, -cote * balance)];
      jambes[nom] = { hanche, genou: [cote * 0.17, 0.46 + pied[1] - 0.03], cheville: [pied[0], pied[1] + 0.04], pied };
    } else {
      const libre = Math.max(0, -cote * balance);
      const pied = [cote * (0.16 - 0.05 * libre), 0.03 + 0.045 * libre];
      const cheville = [pied[0], pied[1] + 0.05];
      jambes[nom] = { hanche, genou: genou(hanche, cheville, 0.425, 0.385, cote), cheville, pied };
    }
  }
  return { phase, balance, hanches, inclinaison, cou, tete, penche, bras, jambes };
}

function segment(ctx, [ax, ay], [bx, by], ra, rb) {
  const angle = Math.atan2(by - ay, bx - ax);
  ctx.beginPath();
  ctx.arc(ax, ay, ra, angle + Math.PI / 2, angle - Math.PI / 2);
  ctx.arc(bx, by, rb, angle - Math.PI / 2, angle + Math.PI / 2);
  ctx.closePath();
}

// Membre en deux segments, tracé d'un seul contour pour rester net avec un trait autour.
function membre(ctx, a, b, c, ra, rb, rc) {
  const normale = (p, q) => { const l = Math.hypot(q[0] - p[0], q[1] - p[1]) || 1; return [-(q[1] - p[1]) / l, (q[0] - p[0]) / l]; };
  const n1 = normale(a, b), n2 = normale(b, c);
  const nm = [(n1[0] + n2[0]) / 2, (n1[1] + n2[1]) / 2], l = Math.hypot(...nm) || 1;
  nm[0] /= l; nm[1] /= l;
  const decale = (p, n, r) => [p[0] + n[0] * r, p[1] + n[1] * r];
  const angle = Math.atan2(c[1] - b[1], c[0] - b[0]), depart = Math.atan2(b[1] - a[1], b[0] - a[0]);
  ctx.beginPath();
  ctx.moveTo(...decale(a, n1, ra));
  ctx.quadraticCurveTo(...decale(b, nm, rb * 1.12), ...decale(c, n2, rc));
  ctx.arc(c[0], c[1], rc, angle + Math.PI / 2, angle - Math.PI / 2, true);
  ctx.quadraticCurveTo(...decale(b, nm, -rb * 1.12), ...decale(a, n1, -ra));
  ctx.arc(a[0], a[1], ra, depart - Math.PI / 2, depart + Math.PI / 2, true);
  ctx.closePath();
}

const ourlet = (p, k) => { // point de l'ourlet de la robe, k de -1 (gauche) à 1 (droite)
  const traine = p.hanches[0] * 0.4 - 0.11 * Math.sin(p.phase - 0.75);
  return [traine + k * (0.31 + 0.04 * Math.abs(Math.sin(p.phase - 0.4))), 0.36 + 0.035 * k * Math.sin(p.phase - 0.6) + 0.02 * k * k];
};

// peindre(partie) remplit (et cerne) le chemin courant. Parties : chaise, peau, jambe, chaussure, robe, haut, cheveux.
export function dessinerDanseur(ctx, perso, p, peindre) {
  const { bras, jambes, hanches, cou, tete } = p;
  const versBuste = (x, y) => { // repère du buste : origine aux hanches, incliné avec lui
    const c = Math.cos(p.inclinaison), s = Math.sin(p.inclinaison);
    return [hanches[0] + x * c - y * s, hanches[1] + x * s + y * c];
  };

  if (perso.assis) {
    ctx.beginPath(); ctx.roundRect(-0.25, 0.62, 0.5, 0.33, 0.06); ctx.roundRect(-0.18, 0.69, 0.36, 0.19, 0.03); peindre('chaise', 'evenodd');
    for (const x of [-0.24, 0.2]) { ctx.beginPath(); ctx.roundRect(x, 0, 0.04, 0.66, 0.015); peindre('chaise'); }
    ctx.beginPath(); ctx.roundRect(-0.27, 0.4, 0.54, 0.055, 0.02); peindre('chaise');
  }

  if (perso.coiffure === 'chignon') {
    ctx.beginPath(); ctx.arc(tete[0] - Math.sin(p.penche) * 0.15 + 0.02, tete[1] + 0.15, 0.052, 0, TAU); peindre('cheveux');
  }
  if (perso.coiffure === 'carre') {
    ctx.beginPath(); ctx.ellipse(tete[0], tete[1] - 0.02, 0.128, 0.145, p.penche, 0, TAU); peindre('cheveux');
  }

  for (const nom of ['g', 'd']) {
    const j = jambes[nom], cote = nom === 'g' ? -1 : 1;
    if (perso.tenue === 'pantalon') membre(ctx, j.hanche, j.genou, j.cheville, 0.088, 0.066, 0.05);
    else membre(ctx, j.hanche, j.genou, j.cheville, 0.07, 0.05, 0.03);
    peindre('jambe');
    ctx.beginPath(); ctx.ellipse(j.pied[0] + cote * 0.035, j.pied[1], 0.082, 0.034, -cote * 0.12, 0, TAU); peindre('chaussure');
  }

  segment(ctx, [cou[0], cou[1] - 0.05], tete, 0.05, 0.044); peindre('peau');

  const A = versBuste(-0.16, 0.4), B = versBuste(0.16, 0.4);
  const ventreG = versBuste(-0.115, 0.15), ventreD = versBuste(0.115, 0.15);
  ctx.beginPath();
  ctx.moveTo(...A);
  ctx.quadraticCurveTo(...versBuste(-0.12, 0.455), ...versBuste(-0.055, 0.465));
  ctx.quadraticCurveTo(...versBuste(0, 0.425), ...versBuste(0.055, 0.465));
  ctx.quadraticCurveTo(...versBuste(0.12, 0.455), ...B);
  ctx.quadraticCurveTo(...versBuste(0.125, 0.3), ...ventreD);
  if (perso.tenue === 'robe' && !perso.assis) {
    const og = ourlet(p, -1), od = ourlet(p, 1);
    ctx.bezierCurveTo(hanches[0] + 0.19, hanches[1] + 0.02, od[0] - 0.05, od[1] + 0.25, ...od);
    for (let i = 1; i <= 6; i++) { // plis de l'ourlet
      const a = ourlet(p, 1 - (i - 0.5) / 3), b = ourlet(p, 1 - i / 3);
      ctx.quadraticCurveTo(a[0], a[1] - (i % 2 ? 0.05 : 0.005), ...b);
    }
    ctx.bezierCurveTo(og[0] + 0.05, og[1] + 0.25, hanches[0] - 0.19, hanches[1] + 0.02, ...ventreG);
  } else if (perso.assis && perso.tenue === 'robe') {
    const gg = jambes.g.genou, gd = jambes.d.genou;
    ctx.bezierCurveTo(hanches[0] + 0.17, hanches[1] + 0.05, gd[0] + 0.1, gd[1] + 0.12, gd[0] + 0.09, gd[1] - 0.2);
    ctx.quadraticCurveTo(0, gd[1] - 0.27, gg[0] - 0.09, gg[1] - 0.2);
    ctx.bezierCurveTo(gg[0] - 0.1, gg[1] + 0.12, hanches[0] - 0.17, hanches[1] + 0.05, ...ventreG);
  } else {
    ctx.lineTo(...versBuste(0.15, -0.04));
    ctx.quadraticCurveTo(...versBuste(0, -0.08), ...versBuste(-0.15, -0.04));
    ctx.lineTo(...ventreG);
  }
  ctx.quadraticCurveTo(...versBuste(-0.125, 0.3), ...A);
  ctx.closePath();
  peindre(perso.tenue === 'robe' ? 'robe' : 'haut');

  for (const nom of ['g', 'd']) {
    const b = bras[nom];
    const m = [(b.poignet[0] + b.main[0]) / 2, (b.poignet[1] + b.main[1]) / 2];
    ctx.beginPath();
    ctx.ellipse(m[0], m[1], 0.055, 0.03, Math.atan2(b.main[1] - b.poignet[1], b.main[0] - b.poignet[0]), 0, TAU); peindre('peau');
    membre(ctx, b.epaule, b.coude, b.poignet, 0.05, 0.041, 0.029); peindre(perso.manches ? 'haut' : 'peau');
  }

  ctx.save(); ctx.translate(...tete); ctx.rotate(p.penche);
  ctx.beginPath(); ctx.ellipse(0, 0, 0.096, 0.118, 0, 0, TAU); peindre('peau');
  ctx.beginPath(); ctx.moveTo(-0.1, 0.0);
  ctx.bezierCurveTo(-0.115, 0.17, 0.115, 0.17, 0.1, 0.0);
  if (perso.coiffure === 'court') ctx.bezierCurveTo(0.085, 0.085, -0.06, 0.09, -0.1, 0.0);
  else ctx.bezierCurveTo(0.07, 0.1, -0.02, 0.06, -0.1, 0.0);
  ctx.closePath(); peindre('cheveux');
  peindre('visage'); // repère local de la tête, pour les styles qui dessinent un sourire
  ctx.restore();
}

// Contour d'un seul trait, du sol à gauche au sol à droite.
export function contourDanseur(perso, p) {
  const { bras, jambes, hanches, cou, tete } = p, pts = [];
  const ajoute = (...q) => pts.push(...q);
  const lateral = (nom, cote) => {
    const b = bras[nom];
    const n = (a, c, r) => { const l = Math.hypot(c[0] - a[0], c[1] - a[1]) || 1; return [cote * (c[1] - a[1]) / l * r, -cote * (c[0] - a[0]) / l * r]; };
    const n1 = n(b.epaule, b.coude, 0.04), n2 = n(b.coude, b.poignet, 0.03);
    const dessous = [
      [b.epaule[0] + n1[0] - cote * 0.03, b.epaule[1] + n1[1] - 0.05],
      [b.coude[0] + n1[0] * 0.5 + n2[0] * 0.5, b.coude[1] + n1[1] * 0.5 + n2[1] * 0.5],
      [b.poignet[0] + n2[0] * 0.8, b.poignet[1] + n2[1] * 0.8]];
    const dessus = [
      [b.poignet[0] - n2[0] * 0.8, b.poignet[1] - n2[1] * 0.8],
      [b.coude[0] - n1[0] * 0.5 - n2[0] * 0.5, b.coude[1] - n1[1] * 0.5 - n2[1] * 0.5],
      [b.epaule[0] - n1[0] * 0.8, b.epaule[1] - n1[1] * 0.8 + 0.015]];
    return [...dessous, b.main, ...dessus];
  };
  const taille = cote => [hanches[0] + cote * 0.11, hanches[1] + 0.15];
  const jambe = (nom, cote) => {
    const j = jambes[nom];
    const bout = [j.pied[0] + cote * 0.13, j.pied[1] - 0.02], talon = [j.pied[0] + cote * 0.035, j.pied[1] + 0.05];
    return [bout, talon, perso.tenue === 'robe' && !perso.assis ? [j.pied[0] + cote * 0.01, 0.24] : [j.genou[0] + cote * 0.035, j.genou[1]]];
  };
  ajoute(...jambe('g', -1));
  if (perso.assis) ajoute([jambes.g.genou[0] - 0.08, 0.53], [hanches[0] - 0.14, hanches[1] + 0.03]);
  else if (perso.tenue === 'robe') ajoute(ourlet(p, -0.42), ourlet(p, -0.95), ourlet(p, -1), [hanches[0] - 0.19, hanches[1] - 0.12]);
  else ajoute([hanches[0] - 0.15, hanches[1] - 0.06]);
  ajoute(taille(-1), ...lateral('g', -1), [cou[0] - 0.06, cou[1] + 0.01]);
  const tour = (a, r = 1) => [tete[0] + Math.sin(a + 0) * 0.1 * r - p.penche * Math.cos(a) * 0.1, tete[1] + Math.cos(a) * 0.125 * r];
  ajoute([tete[0] - 0.045, tete[1] - 0.125]);
  if (perso.coiffure === 'chignon') {
    ajoute(tour(-1.7), tour(-0.75), [tete[0] - 0.045, tete[1] + 0.17], [tete[0] + 0.01, tete[1] + 0.215], [tete[0] + 0.06, tete[1] + 0.17], tour(0.35), tour(1.2), tour(2.1));
  } else {
    ajoute(tour(-1.7), tour(-0.85), tour(0), tour(0.85), tour(1.7), tour(2.3));
  }
  ajoute([tete[0] + 0.045, tete[1] - 0.125], [cou[0] + 0.06, cou[1] + 0.01], ...lateral('d', 1).reverse(), taille(1));
  if (perso.assis) {
    // Le bas de la robe est tracé en aller-retour, puis la chaise monte d'une boucle.
    const bas = [[jambes.d.genou[0] + 0.07, 0.29], [0.02, 0.25], [jambes.g.genou[0] - 0.05, 0.29]];
    ajoute([hanches[0] + 0.14, hanches[1] + 0.03], [jambes.d.genou[0] + 0.08, 0.53], ...bas, bas[1], bas[0], ...jambe('d', 1).slice(0, 2).reverse());
    ajoute([0.31, 0.02], [0.3, 0.45], [0.31, 0.84], [0.335, 0.88], [0.36, 0.84], [0.35, 0.45], [0.38, 0.03]);
  } else {
    if (perso.tenue === 'robe') ajoute([hanches[0] + 0.19, hanches[1] - 0.12], ourlet(p, 1), ourlet(p, 0.95), ourlet(p, 0), ourlet(p, -0.42), ourlet(p, 0), ourlet(p, 0.42), ...jambe('d', 1).reverse());
    else {
      // Intérieur des jambes : jusqu'au pied gauche, puis retour sur le même trait.
      const { g, d } = jambes, entre = [hanches[0], hanches[1] - 0.13];
      const droite = [[d.pied[0] + 0.02, 0.05], [d.genou[0] - 0.05, d.genou[1]]];
      const gauche = [[g.genou[0] + 0.05, g.genou[1]], [g.pied[0] + 0.01, 0.06]];
      ajoute([hanches[0] + 0.15, hanches[1] - 0.06], ...jambe('d', 1).reverse(), ...droite, entre, ...gauche, gauche[0], entre, droite[1], droite[0], [d.pied[0] + 0.13, 0.01]);
    }
  }
  return pts;
}

// Courbe lisse (Catmull-Rom) échantillonnée tous les ~6 mm.
export function lisser(pts) {
  const sortie = [];
  for (let i = 0; i < pts.length - 1; i++) {
    const a = pts[Math.max(0, i - 1)], b = pts[i], c = pts[i + 1], d = pts[Math.min(pts.length - 1, i + 2)];
    const n = 12;
    for (let j = 0; j < n; j++) {
      const u = j / n, u2 = u * u, u3 = u2 * u;
      sortie.push([0, 1].map(k => 0.5 * (2 * b[k] + (c[k] - a[k]) * u + (2 * a[k] - 5 * b[k] + 4 * c[k] - d[k]) * u2 + (3 * b[k] - a[k] - 3 * c[k] + d[k]) * u3)));
    }
  }
  return sortie;
}
export const TROUPE = {
  claire: { tenue: 'robe', coiffure: 'chignon', bras: 'couronne', mesure: 4.5, decalage: 0.06 },
  marc: { tenue: 'pantalon', manches: true, coiffure: 'court', bras: 'alterne', mesure: 3, decalage: 0.3 },
  odile: { tenue: 'robe', coiffure: 'carre', bras: 'ouvert', mesure: 2.25, decalage: 0.1, assis: true },
  nadia: { tenue: 'robe', coiffure: 'carre', bras: 'alterne', mesure: 4.5, decalage: 0.55 },
  paul: { tenue: 'pantalon', manches: true, coiffure: 'court', bras: 'ouvert', mesure: 4.5, decalage: 0.8 },
};
