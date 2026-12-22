// Style « Livre pop-up » (d'après Paper Pop-up Book de Lemo-Opuscar) : décor et danseurs en papier découpé, en 3D.
import * as THREE from 'three';
import { paperFill, finishCut, sh, blob, INK } from '../moteurs/papier-decoupe.js';
import { clamp, lerp, eio, back, spring, track, TAU } from '../moteurs/lib-decoupe.js';
import { L, H, TEMPS, COUPES, DUREE, police, toile, image, tailleQuiTient } from '../commun.js';
import { TROUPE, pose, dessinerDanseur } from '../danseurs.js';

const PPM = 300; // pixels de dessin par mètre de décor
const TENUES = {
  claire: { peau: '#f2c9a5', cheveux: '#d9d6d2', robe: '#8a5bb5', jambe: '#f2c9a5', chaussure: '#5b3a7d' },
  marc: { peau: '#a9714b', cheveux: '#4a3a35', haut: '#2f7fb8', jambe: '#3c4a63', chaussure: '#d9573f' },
  odile: { peau: '#f0c4a0', cheveux: '#b9653a', robe: '#e2574c', jambe: '#f0c4a0', chaussure: '#7c2f2c', chaise: '#c98b4a' },
};

function texture(c) { const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t; }
// Une carte découpée : posée debout, charnière en bas, ombre à la forme du découpage.
function carte(c, l, h) {
  const map = texture(c), geo = new THREE.PlaneGeometry(l, h); geo.translate(0, h / 2, 0);
  const m = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ map, alphaTest: 0.5, roughness: 0.9, side: THREE.DoubleSide }));
  m.customDepthMaterial = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking, map, alphaTest: 0.5, side: THREE.DoubleSide });
  m.castShadow = m.receiveShadow = true;
  return m;
}
function decoupe(l, h, dessin, bord = 14) {
  const c = toile(l * PPM, h * PPM); dessin(c.getContext('2d'), c.width, c.height);
  return carte(finishCut(c, bord), l, h);
}

export async function creer(textes) {
  await Promise.all([police('Lilita One', 'LilitaOne.ttf', '400'), police('Fredoka', 'Fredoka.ttf')]);
  const ecran = toile(), rendu = new THREE.WebGLRenderer({ canvas: ecran, antialias: true, preserveDrawingBuffer: true });
  rendu.setSize(L, H, false); rendu.shadowMap.enabled = true; rendu.shadowMap.type = THREE.PCFSoftShadowMap;
  rendu.toneMapping = THREE.NeutralToneMapping;
  const scene = new THREE.Scene(); scene.background = new THREE.Color('#4a3020');
  const camera = new THREE.PerspectiveCamera(30, L / H, 0.1, 60);
  scene.add(new THREE.HemisphereLight('#ffffff', '#ecdcc8', 2.0));
  const lampe = new THREE.DirectionalLight('#fff0d8', 2.3); lampe.position.set(-3.5, 6.5, 5.5); lampe.castShadow = true;
  Object.assign(lampe.shadow.camera, { left: -4, right: 4, top: 5, bottom: -4, near: 1, far: 18 });
  lampe.shadow.mapSize.set(2048, 2048); lampe.shadow.bias = -0.0006; lampe.shadow.radius = 5; scene.add(lampe);

  // La table et le livre ouvert : page du bas = sol, page du fond = ciel.
  const bois = new THREE.Texture(await image('/moteurs/noyer.jpg')); bois.colorSpace = THREE.SRGBColorSpace; bois.needsUpdate = true;
  bois.wrapS = bois.wrapT = THREE.RepeatWrapping; bois.repeat.set(3, 3);
  const table = new THREE.Mesh(new THREE.PlaneGeometry(24, 24), new THREE.MeshStandardMaterial({ map: bois, roughness: 0.6 }));
  table.rotation.x = -Math.PI / 2; table.position.y = -0.12; table.receiveShadow = true; scene.add(table);
  const page = (l, h, couleur, graine, dessin) => {
    const c = toile(l * 260, h * 260), x = c.getContext('2d'); paperFill(x, c.width, c.height, couleur, graine); dessin?.(x, c.width, c.height);
    const cote = new THREE.MeshStandardMaterial({ color: '#f3ead8', roughness: 0.9 });
    const face = new THREE.MeshStandardMaterial({ map: texture(c), roughness: 0.92 });
    const m = new THREE.Mesh(new THREE.BoxGeometry(l, h, 0.1), [cote, cote, cote, cote, face, cote]); m.receiveShadow = m.castShadow = true; return m;
  };
  const sol = page(3.8, 3.2, '#8cc474', 3, (x, l, h) => {
    x.strokeStyle = '#6da95a'; x.lineWidth = 5; x.lineCap = 'round';
    for (let i = 0; i < 60; i++) { const a = (i * 0.618 % 1) * l, b = (i * 0.383 % 1) * h; x.beginPath(); x.moveTo(a, b); x.lineTo(a - 6, b - 18); x.moveTo(a + 9, b); x.lineTo(a + 14, b - 16); x.stroke(); }
    x.fillStyle = '#f3dfb4'; x.beginPath(); x.ellipse(l / 2, h * 0.6, l * 0.42, h * 0.27, 0, 0, TAU); x.fill();
  });
  sol.rotation.x = -Math.PI / 2; sol.position.set(0, -0.05, 0); scene.add(sol);
  const fond = page(3.8, 4.7, '#a8d8e8', 5); fond.position.set(0, 2.35, -1.62); scene.add(fond);

  // Décor : chaque pièce se relève autour de sa charnière, du fond vers l'avant.
  const pieces = [];
  const poser = (m, x, z, quand, y = 0) => { m.position.set(x, y, z); scene.add(m); pieces.push({ m, quand }); return m; };
  const colline = (l, h, couleur, g) => decoupe(l, h, (x, w, t) => { blob(x, w / 2, t * 1.02, w * 0.46, t * 0.86, 0.05, g); sh(x, couleur, 7); x.clearRect(0, t - 4, w, 4); });
  poser(colline(2.7, 1.5, '#7fbf8a', 2), -0.55, -1.45, -1.2);
  poser(colline(2.3, 1.15, '#a3cf70', 9), 0.72, -1.3, -1.1);
  const arbre = (g, vert) => decoupe(0.9, 1.7, (x, w, t) => {
    x.beginPath(); x.roundRect(w / 2 - 16, t * 0.55, 32, t * 0.45, 6); sh(x, '#a4713f', 6);
    blob(x, w / 2, t * 0.36, w * 0.38, t * 0.29, 0.09, g); sh(x, vert, 7);
  });
  poser(arbre(4, '#4f9e62'), -1.45, -0.95, -1.0); poser(arbre(8, '#e79a4b'), 1.47, -1.0, -0.9);
  const soleil = decoupe(1.15, 1.15, (x, w) => {
    x.translate(w / 2, w / 2);
    for (let i = 0; i < 12; i++) { x.rotate(TAU / 12); x.beginPath(); x.moveTo(-17, -w * 0.29); x.lineTo(0, -w * 0.43); x.lineTo(17, -w * 0.29); x.closePath(); sh(x, '#f5a53a', 5); }
    x.beginPath(); x.arc(0, 0, w * 0.27, 0, TAU); sh(x, '#ffd04f', 7);
  });
  soleil.geometry.translate(0, -0.575, 0); soleil.position.set(1.2, 2.3, -1.5); scene.add(soleil);
  const fleur = couleur => decoupe(0.34, 0.5, (x, w, t) => {
    x.beginPath(); x.moveTo(w / 2, t); x.lineTo(w / 2, t * 0.4); x.lineWidth = 9; x.strokeStyle = '#4c8f4d'; x.stroke();
    for (let i = 0; i < 5; i++) { const a = i / 5 * TAU; x.beginPath(); x.arc(w / 2 + Math.cos(a) * 17, t * 0.34 + Math.sin(a) * 17, 13, 0, TAU); sh(x, couleur, 4); }
    x.beginPath(); x.arc(w / 2, t * 0.34, 11, 0, TAU); sh(x, '#ffd24d', 4);
  }, 8);
  [[-1.68, 0.75, '#ef7f9b'], [-1.4, 1.15, '#fff3e0'], [1.55, 0.9, '#ef7f9b'], [1.7, 0.45, '#fff3e0']].forEach(([x, z, c], i) => poser(fleur(c), x, z, -0.7 + i * 0.1));

  // Danseurs : la carte est redessinée douze fois par seconde, comme une animation image par image.
  const LARGE = 1.75, HAUT = 2.15, danseurs = [['claire', -0.05, 0.15, -0.6], ['marc', 1.02, -0.25, COUPES.message + 0.1], ['odile', 0.42, 0.85, COUPES.message + 0.1 + TEMPS]]
    .map(([nom, x, z, quand]) => {
      const c = toile(LARGE * PPM, HAUT * PPM), m = carte(c, LARGE, HAUT); poser(m, x, z, quand); return { nom, m, x };
    });
  function redessiner({ nom, m }, t) {
    const perso = TROUPE[nom], teintes = TENUES[nom], c = toile(LARGE * PPM, HAUT * PPM), x = c.getContext('2d');
    x.translate(c.width / 2, c.height - 18); x.scale(PPM, -PPM);
    dessinerDanseur(x, perso, pose(perso, t), (partie, regle) => {
      if (partie === 'visage') {
        x.strokeStyle = INK; x.lineWidth = 0.009; x.lineCap = 'round';
        for (const s of [-1, 1]) { x.beginPath(); x.arc(s * 0.036, -0.004, 0.015, 0.15 * Math.PI, 0.85 * Math.PI); x.stroke(); }
        x.beginPath(); x.arc(0, -0.035, 0.034, 1.15 * Math.PI, 1.85 * Math.PI); x.stroke();
        x.fillStyle = 'rgba(226,90,80,.35)'; for (const s of [-1, 1]) { x.beginPath(); x.arc(s * 0.06, -0.035, 0.016, 0, TAU); x.fill(); }
        return;
      }
      x.fillStyle = teintes[partie]; x.fill(regle || 'nonzero');
      x.strokeStyle = INK; x.lineWidth = 0.017; x.lineJoin = 'round'; x.stroke();
    });
    m.material.map.image = finishCut(c, 11); m.material.map.needsUpdate = true;
  }

  // Pancartes en carton suspendues à deux fils.
  function pancarte(l, h, dessin, y) {
    const g = new THREE.Group(), m = decoupe(l, h, (x, w, t) => { x.beginPath(); x.roundRect(20, 20, w - 40, t - 40, 34); sh(x, '#fff6e2', 8); dessin(x, w, t); });
    m.position.y = -h; g.add(m);
    for (const s of [-1, 1]) {
      const f = new THREE.Mesh(new THREE.CylinderGeometry(0.008, 0.008, 4, 6), new THREE.MeshStandardMaterial({ color: '#e9dcc3' }));
      f.position.set(s * l * 0.36, 1.95, -0.01); g.add(f);
    }
    g.position.set(0, y, -1.35); scene.add(g); return g;
  }
  const ecrire = (x, lignes, w, y, max, couleur, f = s => `${s}px "Lilita One"`) => {
    const s = tailleQuiTient(x, lignes, f, w - 110, max); x.font = f(s); x.fillStyle = couleur; x.textAlign = 'center';
    lignes.forEach((l, i) => x.fillText(l, w / 2, y + i * s * 1.12)); return y + lignes.length * s * 1.12;
  };
  const pancartes = [
    { g: pancarte(3.1, 1.2, (x, w) => ecrire(x, textes.accroche, w, 158, 122, '#7a4aa8'), 4.1), de: -1, a: COUPES.message - 0.25 },
    { g: pancarte(3.1, 1.5, (x, w) => ecrire(x, textes.message, w, 145, 98, '#24699c'), 4.2), de: COUPES.message - 0.1, a: COUPES.fin - 0.25 },
    { g: pancarte(3.1, 1.65, (x, w) => {
      const y = ecrire(x, [textes.activite], w, 165, 128, '#d6453c');
      ecrire(x, [textes.contact, textes.site], w, y + 5, 78, '#3a2a24', s => `600 ${s}px Fredoka`);
    }, 4.25), de: COUPES.fin - 0.1, a: DUREE + 1 },
  ];
  const vue = track([
    [0, [-0.35, 2.8, 10.4, -0.02, 1.95]], [COUPES.message - 0.3, [0.1, 2.6, 9.8, 0, 2.0]],
    [COUPES.message + 1.6, [0.4, 3.2, 11.3, 0.02, 1.9]], [COUPES.fin, [-0.2, 2.9, 11.0, 0.02, 1.92]], [DUREE, [0, 2.8, 10.8, 0, 1.95]],
  ]);
  let image12 = -1;

  return function dessine(t) {
    const n = Math.floor(t * 12);
    if (n !== image12) { danseurs.forEach(d => redessiner(d, n / 12 + (d.nom === 'claire' ? 1.1 : 0))); image12 = n; }
    for (const { m, quand } of pieces) { const u = clamp((t - quand) / 0.55); m.visible = u > 0; m.rotation.x = -Math.PI / 2 * (1 - back(u, 1.4)); }
    // Claire laisse la place aux autres.
    danseurs[0].m.position.x = lerp(-0.05, -0.95, eio((t - COUPES.message + 0.2) / 1.0));
    soleil.rotation.z = 0.12 * Math.sin(t * TAU / 4.5);
    for (const { g, de, a } of pancartes) {
      const chute = spring(t - de, 6), sortie = clamp((t - a) / 0.3);
      g.visible = t >= de && sortie < 1; g.position.y = g.userData.y ??= g.position.y;
      g.position.y += 3 * (1 - chute) + 3 * sortie * sortie; g.rotation.z = 0.05 * Math.sin((t - de) * 4) * Math.exp(-(t - de) * 0.9);
    }
    const [x, y, z, cx, cy] = vue(t); camera.position.set(x, y, z); camera.lookAt(cx, cy, 0);
    rendu.render(scene, camera);
    return ecran;
  };
}
