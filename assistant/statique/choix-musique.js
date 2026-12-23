/* Liste des musiques du projet, avec un bouton pour les écouter (pages « Créer » et « Monter »).
   Insérée par habillage.py. Le choix se lit dans le bouton radio `nom`. */
function choixMusique(zone, musiques, nom) {
  const lecteur = new Audio();
  lecteur.preload = "none";
  let actif = null;
  const arreter = () => {
    lecteur.pause();
    if (actif) { actif.textContent = "Écouter"; actif.setAttribute("aria-pressed", "false"); }
    actif = null;
  };
  lecteur.onended = arreter;
  for (const m of musiques) {
    const ligne = document.createElement("div"), label = document.createElement("label");
    const radio = Object.assign(document.createElement("input"), {type: "radio", name: nom, value: m.code});
    const titre = Object.assign(document.createElement("b"), {textContent: m.nom});
    const detail = Object.assign(document.createElement("small"),
      {textContent: [m.ambiance, m.activite].filter(Boolean).join(". ")});
    const texte = document.createElement("span");
    texte.append(titre, detail);
    label.append(radio, texte);
    ligne.append(label);
    if (m.duree_s) {
      const ecouter = Object.assign(document.createElement("button"), {type: "button", textContent: "Écouter"});
      ecouter.setAttribute("aria-label", `Écouter ${m.nom}`);
      ecouter.setAttribute("aria-pressed", "false");
      ecouter.onclick = async () => {
        if (actif === ecouter) return arreter();
        arreter();
        actif = ecouter;
        ecouter.textContent = "Arrêter";
        ecouter.setAttribute("aria-pressed", "true");
        lecteur.src = `/musiques/${m.code}.mp3`;
        try { await lecteur.play(); }
        catch (e) { if (e.name !== "AbortError" && actif === ecouter) arreter(); }
      };
      ligne.append(ecouter);
    }
    zone.append(ligne);
  }
  const premier = zone.querySelector("input");
  if (premier) premier.checked = true;
  return arreter;
}
