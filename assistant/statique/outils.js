/* Fonctions communes au calendrier et aux pubs de l'année, insérées par habillage.py. */
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const jourDe = iso => { const [a, m, j] = iso.split("-").map(Number); return new Date(a, m - 1, j); };
const heure = h => { const [a, b] = h.split(":"); return `${+a} h${b === "00" ? "" : " " + b}`; };

async function appeler(chemin, corps) {
  const r = await fetch(chemin, {method: "POST", body: JSON.stringify(corps || {}),
    headers: {"Content-Type": "application/json", "X-Assistant": "1"}});
  if (r.status === 401) { location.href = "/connexion"; throw new Error("Session expirée"); }
  const j = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(j.erreur || "Le serveur ne répond pas correctement.");
  return j;
}

// XMLHttpRequest plutôt que fetch : lui seul donne l'avancement d'un envoi.
function deposer(fichier, suivi) {
  return new Promise((ok, echec) => {
    const x = new XMLHttpRequest();
    x.open("POST", "/api/videos?nom=" + encodeURIComponent(fichier.name));
    x.setRequestHeader("X-Assistant", "1");
    x.upload.onprogress = e => suivi(e.loaded / e.total);
    x.onload = () => {
      let r = {};
      try { r = JSON.parse(x.responseText); } catch (e) {}
      if (x.status === 401) location.href = "/connexion";
      x.status === 200 ? ok(r) : echec(new Error(r.erreur || "L'envoi a échoué."));
    };
    x.onerror = () => echec(new Error("L'envoi a été interrompu : recommencez."));
    x.send(fichier);
  });
}
