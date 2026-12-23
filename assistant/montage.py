"""Montage automatique : plusieurs vidéos brutes -> une vidéo de 20 à 30 s pour les réseaux (F2).

Tout passe par FFmpeg, gratuit et disponible sur le Raspberry Pi (`sudo apt install ffmpeg`).
Le montage se fait en quatre temps :

1. `lire_infos()`  : durée, dimensions et son de chaque vidéo (ffprobe) ;
2. `analyser()`    : quatre mesures par seconde de mouvement, lumière et netteté ;
3. `choisir_plans()` : les meilleurs passages de chaque vidéo, sans doublon ;
4. `monter()`      : recadrage au format du réseau, transitions, textes, son et carton de fin.

Les étapes 2 et 3 sont de simples calculs explicables : aucun modèle d'IA, aucun envoi sur Internet.
"""

from __future__ import annotations

import json
import math
import re
import shutil
import statistics
import subprocess
import tempfile
from collections.abc import Callable
from dataclasses import dataclass, field
from itertools import accumulate
from pathlib import Path

POLICES = Path(__file__).parent / "statique" / "polices"

IMAGES_PAR_SECONDE = 30
MESURES_PAR_SECONDE = 4
DUREE_MIN, DUREE_MAX = 20.0, 30.0
DUREE_FIN = 3.0  # carton de fin (activité, contact)
DUREE_TITRE = 4.0
PLAN_MIN = 1.2  # en dessous, un plan n'est plus lisible
MARGE_BORDS = 0.4  # début et fin d'enregistrement : souvent un geste vers le téléphone

FORMATS = {  # code -> (largeur, hauteur, marge du bas pour rester au-dessus des boutons de l'appli)
    "vertical": (1080, 1920, 440),  # Reels, Shorts, stories
    "feed": (1080, 1350, 120),  # fil Facebook et Instagram (4:5)
}
RYTHMES = {  # code -> (durée visée d'un plan, durée du fondu ; 0 = coupe franche)
    "doux": (4.0, 0.5),
    "dynamique": (2.2, 0.0),
}
SONS = ("aucun", "original", "musique")

# Formats de fichiers acceptés. La liste est aussi imposée à FFmpeg : un fichier piégé (liste
# de lecture déguisée en .mp4) ne peut donc pas lui faire ouvrir d'autres fichiers du Pi.
CONTENEURS = "mov,matroska,avi,mpegts,mpeg,mp3,wav,flac,ogg,aac"
ENTREE_SURE = ["-protocol_whitelist", "file", "-format_whitelist", CONTENEURS]


class ErreurMontage(ValueError):
    """Problème à expliquer tel quel à la personne qui monte la vidéo."""


@dataclass(frozen=True)
class InfosVideo:
    duree: float
    largeur: int  # dimensions affichées, rotation du téléphone comprise
    hauteur: int
    a_du_son: bool
    hdr: bool = False


@dataclass(frozen=True)
class Mesure:
    """Une mesure de la vidéo à l'instant `t` (en secondes)."""

    t: float
    mouvement: float  # différence moyenne avec l'image précédente
    lumiere: float  # 0 = noir, 255 = blanc
    flou: float


@dataclass(frozen=True)
class Plan:
    """Un passage retenu : `video` est la position de la vidéo dans la liste."""

    video: int
    debut: float
    duree: float


@dataclass(frozen=True)
class Reglages:
    titre: str = ""
    activite: str = "Danse Santé"
    action: str = ""
    couleur: str = "#17a398"
    format: str = "vertical"
    rythme: str = "doux"
    duree: float = 25.0
    son: str = "aucun"
    musique: Path | None = None
    logo: Path | None = None  # logo Danse Santé sur le carton de fin (voir marque.py)
    deja_vus: list[Plan] = field(default_factory=list)  # passages à éviter (« autre montage »)

    def verifier(self) -> None:
        if self.format not in FORMATS or self.rythme not in RYTHMES or self.son not in SONS:
            raise ErreurMontage("Réglage inconnu (format, rythme ou son).")
        if not DUREE_MIN <= self.duree <= DUREE_MAX:
            raise ErreurMontage("La durée doit être comprise entre 20 et 30 secondes.")
        if not re.fullmatch(r"#[0-9a-fA-F]{6}", self.couleur):
            raise ErreurMontage("Couleur invalide.")
        if self.son == "musique" and self.musique is None:
            raise ErreurMontage("Ajoutez un fichier de musique, ou choisissez un autre son.")


# --- Appels à FFmpeg -----------------------------------------------------------------------


def ffmpeg_disponible() -> bool:
    return bool(shutil.which("ffmpeg") and shutil.which("ffprobe"))


def _lancer(commande: list[str], dossier: Path | None = None) -> str:
    try:
        r = subprocess.run(commande, cwd=dossier, capture_output=True, text=True, errors="replace",
                           stdin=subprocess.DEVNULL, timeout=3600)
    except FileNotFoundError:
        raise ErreurMontage("FFmpeg n'est pas installé (sudo apt install ffmpeg).") from None
    except subprocess.TimeoutExpired:
        raise ErreurMontage("Le traitement a dépassé une heure : essayez des vidéos plus courtes.") from None
    if r.returncode != 0:
        details = "\n".join(r.stderr.strip().splitlines()[-3:])
        raise ErreurMontage(f"FFmpeg n'a pas pu traiter le fichier.\n{details}")
    return r.stdout


def _ffmpeg(*arguments: str | Path, dossier: Path | None = None) -> str:
    return _lancer(["ffmpeg", "-hide_banner", "-v", "error", "-y", *map(str, arguments)], dossier)


def _sonder(chemin: Path) -> dict:
    try:
        return json.loads(_lancer(["ffprobe", "-v", "error", *ENTREE_SURE, "-show_format", "-show_streams",
                                   "-of", "json", str(chemin.resolve())]))
    except ErreurMontage:
        if not ffmpeg_disponible():
            raise
        raise ErreurMontage("Ce fichier n'est pas une vidéo ou un son lisible.") from None


def lire_infos(chemin: Path) -> InfosVideo:
    sonde = _sonder(chemin)
    video = next((f for f in sonde["streams"] if f["codec_type"] == "video"
                  and not f.get("disposition", {}).get("attached_pic")), None)
    duree = float(sonde["format"].get("duration", 0) or 0)
    if video is None or duree <= 0:
        raise ErreurMontage("Ce fichier ne contient pas de vidéo.")
    largeur, hauteur = video["width"], video["height"]
    rotation = next((d["rotation"] for d in video.get("side_data_list", []) if "rotation" in d), 0)
    if abs(int(rotation)) % 180 == 90:
        largeur, hauteur = hauteur, largeur
    return InfosVideo(
        duree=duree, largeur=largeur, hauteur=hauteur,
        a_du_son=any(f["codec_type"] == "audio" for f in sonde["streams"]),
        hdr=video.get("color_transfer") in ("arib-std-b67", "smpte2084"),
    )


def verifier_musique(chemin: Path) -> None:
    if not any(f["codec_type"] == "audio" for f in _sonder(chemin)["streams"]):
        raise ErreurMontage("Ce fichier ne contient pas de musique.")


def creer_vignette(chemin: Path, sortie: Path, instant: float) -> None:
    _ffmpeg("-ss", f"{instant:.2f}", *ENTREE_SURE, "-i", chemin.resolve(), "-frames:v", "1",
            "-vf", "scale=320:-2", sortie.resolve())


# --- Analyse : où sont les bons passages ? -------------------------------------------------


def analyser(chemin: Path) -> list[Mesure]:
    """Mesure mouvement, lumière et netteté sur une copie réduite (rapide, même sur le Pi)."""
    texte = _ffmpeg(
        *ENTREE_SURE, "-i", chemin.resolve(), "-an", "-sn", "-dn", "-map", "0:v:0",
        "-vf", f"fps={MESURES_PAR_SECONDE},scale=240:-2,format=yuv420p,signalstats,blurdetect,"
               "metadata=mode=print:file=-",
        "-f", "null", "-",
    )
    return lire_mesures(texte)


def lire_mesures(texte: str) -> list[Mesure]:
    """Traduit la sortie du filtre `metadata` de FFmpeg."""
    mesures = []
    for bloc in re.split(r"^frame:", texte, flags=re.MULTILINE)[1:]:
        valeurs = dict(re.findall(r"lavfi\.(\S+?)=(\S+)", bloc))
        instant = re.search(r"pts_time:(\S+)", bloc)
        if instant:
            flou = float(valeurs.get("blur", 0))
            mesures.append(Mesure(
                t=float(instant.group(1)),
                mouvement=float(valeurs.get("signalstats.YDIF", 0)),
                lumiere=float(valeurs.get("signalstats.YAVG", 128)),
                flou=flou if flou == flou else 0.0,  # « nan » sur une image unie
            ))
    return mesures


def noter(videos: list[list[Mesure]]) -> list[list[float]]:
    """Note chaque mesure de 0 à 1. On cherche du mouvement, bien éclairé et net.

    Les seuils sont relatifs au lot de vidéos : une séance calme de Danse Assise n'est pas
    pénalisée face à un cours de Danse Loisir, puisqu'on compare les passages entre eux.
    """
    mouvements = sorted(m.mouvement for v in videos for m in v if m.mouvement > 0)
    repere = max(mouvements[int(len(mouvements) * 0.75)], 0.1) if mouvements else 1.0
    notes = []
    for mesures in videos:
        flou_habituel = statistics.median(m.flou for m in mesures) if mesures else 0
        ligne = []
        for m in mesures:
            note = 0.1 + 0.9 * min(m.mouvement / repere, 1)
            if m.mouvement > 5 * repere:  # secousse : le téléphone bouge, pas les danseurs
                note *= 0.3
            if m.lumiere < 40 or m.lumiere > 225:  # trop sombre ou surexposé
                note *= 0.2
            if flou_habituel and m.flou > 1.5 * flou_habituel:
                note *= 0.5
            ligne.append(note)
        notes.append(ligne)
    return notes


# --- Choix des plans -----------------------------------------------------------------------


def _bornes(duree: float) -> tuple[float, float]:
    """Partie utilisable d'une vidéo, sans le tout début ni la toute fin."""
    return (MARGE_BORDS, duree - MARGE_BORDS) if duree > 3 else (0.0, duree)


def _placer(debut: float, fin: float, longueur: float, nombre: int, note: Callable[[float], float]):
    """Place `nombre` plans sans chevauchement dans [debut, fin], avec la meilleure note totale.

    Programmation dynamique : on ajoute les plans un par un en gardant, pour chaque décalage
    possible, le meilleur total obtenu jusque-là. Comme les décalages ne font que croître,
    deux plans ne peuvent pas se chevaucher, même quand la place manque.
    """
    libre = max(0.0, fin - debut - nombre * longueur)
    pas = 1 / MESURES_PAR_SECONDE
    # Un plan peut commencer à « k longueurs + un nombre entier de pas » du début.
    decalages = [j * pas for j in range(int(libre / pas + 1e-6) + 1)]
    # meilleur[j] = (total, départs) quand le dernier plan est décalé d'au plus decalages[j]
    meilleur: list[tuple[float, list[float]]] = [(0.0, [])] * len(decalages)
    for k in range(nombre):
        suivant, record = [], (-1.0, [])
        for j, decalage in enumerate(decalages):
            depart = debut + k * longueur + decalage
            total = meilleur[j][0] + note(depart)
            if total > record[0]:
                record = (total, [*meilleur[j][1], depart])
            suivant.append(record)
        meilleur = suivant
    return meilleur[-1]


def choisir_plans(durees: list[float], videos: list[list[Mesure]], reglages: Reglages) -> list[Plan]:
    """Choisit les passages pour que le film, carton de fin compris, dure la durée demandée."""
    if not durees:
        raise ErreurMontage("Ajoutez au moins une vidéo.")
    plan_vise, fondu = RYTHMES[reglages.rythme]
    a_remplir = reglages.duree - DUREE_FIN
    minimum = DUREE_MIN - DUREE_FIN
    # Sommes cumulées : la note moyenne d'un passage se lit en deux accès, même sur une longue vidéo.
    cumuls = [[0.0, *accumulate(ligne)] for ligne in noter(videos)]

    def note_plan(video: int, debut: float, longueur: float) -> float:
        fin = debut + longueur
        cumul = cumuls[video]
        i = min(math.ceil(debut * MESURES_PAR_SECONDE), len(cumul) - 1)
        j = min(math.ceil(fin * MESURES_PAR_SECONDE), len(cumul) - 1)
        note = (cumul[j] - cumul[i]) / (j - i) if j > i else 0.1
        for vu in reglages.deja_vus:
            commun = min(fin, vu.debut + vu.duree) - max(debut, vu.debut)
            if vu.video == video and commun > 0:
                note *= 1 - 0.7 * commun / longueur
        return note

    utiles = [_bornes(d) for d in durees]
    net_vise = min(plan_vise, max(PLAN_MIN, a_remplir / len(durees)))
    meilleur: tuple[float, list[Plan]] = (0.0, [])
    for cible, net in _essais(a_remplir, minimum, net_vise):
        plans = _repartir(utiles, net, fondu, cible, note_plan)
        total = sum(p.duree - fondu for p in plans)
        if total > meilleur[0] + 0.01:
            meilleur = (total, plans)
        if total >= max(cible - 0.5, minimum - 0.05):
            break
    total, plans = meilleur
    if total < minimum - 0.05:
        raise ErreurMontage(
            f"Il n'y a pas assez de vidéo pour faire {DUREE_MIN:.0f} secondes : "
            f"ajoutez environ {math.ceil(minimum - total) + 1} s de séquences.")
    return _alterner(plans)


def _essais(a_remplir: float, minimum: float, net_vise: float):
    """Couples (durée à remplir, durée nette d'un plan) à essayer, du meilleur au moins bon.

    « Net » veut dire : ce qu'un plan ajoute vraiment au film, une fois le fondu retiré.
    D'abord la durée demandée, avec des plans proches du rythme choisi ; puis, si la matière
    manque, un film un peu plus court, sans descendre sous 20 secondes.
    """
    cible = a_remplir
    while cible >= minimum:
        nombres = range(1, int(cible / PLAN_MIN) + 1)
        for nombre in sorted(nombres, key=lambda n: abs(n - cible / net_vise)):
            yield cible, cible / nombre
        if cible == minimum:
            return
        cible = max(minimum, cible - 1)


def _repartir(utiles, net: float, fondu: float, a_remplir: float, note_plan) -> list[Plan]:
    """Répartit les plans entre les vidéos, puis les place au meilleur endroit de chacune."""
    # Les vidéos plus courtes qu'un plan passent en entier ; les autres se partagent le reste.
    entieres = sum(fin - debut - fondu for debut, fin in utiles if PLAN_MIN <= fin - debut - fondu < net)
    if a_remplir - entieres > PLAN_MIN:
        net = (a_remplir - entieres) / max(1, round((a_remplir - entieres) / net))
    longueurs, capacites = [], []
    for debut, fin in utiles:
        longueur = min(net + fondu, fin - debut)
        utilisable = longueur - fondu >= PLAN_MIN - 0.01
        longueurs.append(longueur)
        capacites.append(int((fin - debut) / longueur + 1e-6) if utilisable else 0)

    # Chaque vidéo a d'abord un plan (les mieux notées d'abord s'il y en a trop) ;
    # le reste va aux vidéos les moins utilisées par rapport à leur durée.
    premiers = {}
    for v, (debut, fin) in enumerate(utiles):
        if capacites[v]:
            premiers[v] = _placer(debut, fin, longueurs[v], 1, lambda t, v=v: note_plan(v, t, longueurs[v]))[0]
    nombres = [0] * len(utiles)
    reste = a_remplir

    def ajouter(v: int) -> bool:
        nonlocal reste
        if nombres[v] == 0 and PLAN_MIN <= reste < longueurs[v] - fondu:
            longueurs[v] = reste + fondu  # dernier plan : juste ce qu'il manque
            capacites[v] = 1
        gain = longueurs[v] - fondu
        if nombres[v] >= capacites[v] or gain > reste + 0.02:
            return False
        nombres[v] += 1
        reste -= gain
        return True

    for v in sorted(premiers, key=premiers.get, reverse=True):
        ajouter(v)
    while True:
        ordre = sorted(premiers, key=lambda v: nombres[v] / (utiles[v][1] - utiles[v][0]))
        if not any(ajouter(v) for v in ordre):
            break

    plans = []
    for v, nombre in enumerate(nombres):
        if nombre:
            departs = _placer(*utiles[v], longueurs[v], nombre, lambda t, v=v: note_plan(v, t, longueurs[v]))[1]
            plans += [Plan(v, round(t, 3), longueurs[v]) for t in departs]
    return plans


def _alterner(plans: list[Plan]) -> list[Plan]:
    """Change de vidéo à chaque plan quand c'est possible, en commençant par la première déposée."""
    par_video: dict[int, list[Plan]] = {}
    for p in sorted(plans, key=lambda p: (p.video, p.debut)):
        par_video.setdefault(p.video, []).append(p)
    resultat: list[Plan] = []
    while par_video:
        precedente = resultat[-1].video if resultat else None
        choix = [v for v in par_video if v != precedente] or list(par_video)
        # La vidéo à laquelle il reste le plus de plans passe devant, sinon elle finirait seule.
        video = max(choix, key=lambda v: len(par_video[v])) if resultat else choix[0]
        resultat.append(par_video[video].pop(0))
        if not par_video[video]:
            del par_video[video]
    return resultat


# --- Textes à l'écran (sous-titres au format ASS) ------------------------------------------


def _temps_ass(secondes: float) -> str:
    c = round(secondes * 100)
    return f"{c // 360000}:{c // 6000 % 60:02d}:{c // 100 % 60:02d}.{c % 100:02d}"


def _texte_ass(texte: str) -> str:
    """Neutralise les codes ASS et retire les émojis, absents de la police."""
    texte = "".join(c for c in texte if ord(c) < 0x2600 and c not in "{}\\")
    return " ".join(texte.split())


def _couleur_ass(hexa: str) -> str:
    return f"&H00{hexa[5:7]}{hexa[3:5]}{hexa[1:3]}".upper()


def ecrire_textes(reglages: Reglages, debut_fin: float, total: float) -> str:
    largeur, hauteur, marge = FORMATS[reglages.format]
    couleur = _couleur_ass(reglages.couleur)
    style = "Style: {},Inter,{},{},&H000000FF,{},{},-1,0,0,0,100,100,0,0,{},{},0,{},90,90,{},1"
    nuit = "&H203D2114"  # bleu nuit #14213d, légèrement transparent
    blanc = "&H00FFFFFF"
    lignes = [
        "[Script Info]", "ScriptType: v4.00+", f"PlayResX: {largeur}", f"PlayResY: {hauteur}",
        "WrapStyle: 0", "ScaledBorderAndShadow: yes", "", "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, "
        "Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, "
        "Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
        style.format("Titre", 72, blanc, nuit, nuit, 3, 18, 2, marge),
        style.format("Activite", 104, blanc, couleur, couleur, 1, 0, 2, hauteur // 2 + 60),
        style.format("Action", 54, blanc, couleur, couleur, 1, 0, 8, hauteur // 2 + 40),
        style.format("Site", 58, blanc, couleur, couleur, 3, 22, 2, marge),
        "", "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ]

    def ecrire(style_: str, debut: float, fin: float, texte: str):
        if texte := _texte_ass(texte):
            lignes.append(f"Dialogue: 0,{_temps_ass(debut)},{_temps_ass(fin)},{style_},,0,0,0,,"
                          f"{{\\fad(300,300)}}{texte}")

    ecrire("Titre", 0.2, DUREE_TITRE, reglages.titre)
    ecrire("Activite", debut_fin + 0.3, total + 1, reglages.activite)
    ecrire("Action", debut_fin + 0.5, total + 1, reglages.action)
    ecrire("Site", debut_fin + 0.7, total + 1, "dansesante.fr")
    return "\n".join(lignes) + "\n"


# --- Fabrication du film -------------------------------------------------------------------


def _filtre_image(infos: InfosVideo, largeur: int, hauteur: int) -> str:
    """Met une vidéo au format du réseau sans couper les danseurs.

    Une vidéo filmée debout remplit l'écran. Une vidéo filmée couchée est posée sur un fond
    flou d'elle-même : la recadrer en vertical ferait disparaître les personnes sur les côtés.
    """
    filtres = f"fps={IMAGES_PAR_SECONDE}"
    if infos.hdr:  # iPhone : sans conversion, les couleurs seraient délavées
        filtres += (",scale=1920:1920:force_original_aspect_ratio=decrease,zscale=t=linear:npl=100,"
                    "format=gbrpf32le,zscale=p=bt709,tonemap=hable:desat=0,zscale=t=bt709:m=bt709:r=tv")
    filtres += ",format=yuv420p,setsar=1"
    remplir = f"scale={largeur}:{hauteur}:force_original_aspect_ratio=increase,crop={largeur}:{hauteur}"
    if infos.largeur / infos.hauteur <= 1.2 * largeur / hauteur:
        return f"[0:v:0]{filtres},{remplir},setsar=1[v]"
    l2, h2 = largeur // 4, hauteur // 4
    return (
        f"[0:v:0]{filtres},split[a][b];"
        f"[a]scale={l2}:{h2}:force_original_aspect_ratio=increase,crop={l2}:{h2},gblur=sigma=10,"
        f"eq=brightness=-0.12,scale={largeur}:{hauteur}[fond];"
        f"[b]scale={largeur}:-2[avant];"
        f"[fond][avant]overlay=0:(H-h)/2,setsar=1[v]"
    )


ENCODAGE_ETAPE = ["-c:v", "libx264", "-preset", "ultrafast", "-crf", "16", "-pix_fmt", "yuv420p",
                  "-c:a", "pcm_s16le", "-ar", "48000", "-ac", "2"]


def _couper(source: Path, infos: InfosVideo, plan: Plan, images: int, reglages: Reglages, sortie: Path) -> None:
    """Extrait un plan, au bon format et avec un nombre d'images exact."""
    largeur, hauteur, _ = FORMATS[reglages.format]
    duree = images / IMAGES_PAR_SECONDE
    avec_son = reglages.son == "original" and infos.a_du_son
    filtre = _filtre_image(infos, largeur, hauteur)
    # Si la source s'arrête quelques images trop tôt, la dernière image est prolongée.
    filtre = filtre.removesuffix("[v]") + ",tpad=stop_mode=clone:stop_duration=1[v]"
    filtre += (";[0:a:0]aresample=48000,apad[a]" if avec_son else ";anullsrc=r=48000:cl=stereo[a]")
    _ffmpeg("-ss", f"{plan.debut:.3f}", *ENTREE_SURE, "-i", source.resolve(), "-filter_complex", filtre,
            "-map", "[v]", "-map", "[a]", "-frames:v", images, "-t", f"{duree:.4f}", *ENCODAGE_ETAPE, sortie)


def _carton_fin(reglages: Reglages, sortie: Path) -> None:
    """Fond de la couleur de l'activité ; les textes sont ajoutés à l'assemblage.
    Avec un logo : il est posé dans une pastille blanche, au-dessus du nom de l'activité."""
    largeur, hauteur, _ = FORMATS[reglages.format]
    entrees = ["-f", "lavfi", "-i", f"color=c=0x{reglages.couleur[1:]}:s={largeur}x{hauteur}:r={IMAGES_PAR_SECONDE}",
               "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo"]
    if reglages.logo is None:
        return _ffmpeg(*entrees, "-t", DUREE_FIN, "-vf", "eq=brightness=-0.12,setsar=1", *ENCODAGE_ETAPE, sortie)
    boite_l, boite_h = int(largeur * 0.42), int(hauteur * 0.17)
    centre_y = (hauteur // 2 - 180) // 2 + 40  # au-dessus du nom de l'activité
    filtre = (
        f"[2:v]scale={boite_l}:{boite_h}:force_original_aspect_ratio=decrease,format=rgba,split[logo][copie];"
        "[copie]drawbox=c=white@1:t=fill:replace=1,pad=iw+64:ih+64:32:32:color=white[pastille];"
        "[pastille][logo]overlay=32:32[marque];"
        "[0:v]eq=brightness=-0.12[fond];"
        f"[fond][marque]overlay=(W-w)/2:{centre_y}-h/2,setsar=1,format=yuv420p[v]"
    )
    # Le logo vient du dossier marque/ du projet, pas d'un dépôt : seule la lecture de fichier est permise.
    _ffmpeg(*entrees, "-loop", "1", "-protocol_whitelist", "file", "-i", reglages.logo.resolve(), "-t", DUREE_FIN,
            "-filter_complex", filtre, "-map", "[v]", "-map", "1:a", *ENCODAGE_ETAPE, sortie)


def _assembler(images: list[int], reglages: Reglages, dossier: Path, sortie: Path) -> float:
    """Relie les morceaux 000.mkv, 001.mkv… (le dernier est le carton de fin)."""
    fondu = RYTHMES[reglages.rythme][1]
    durees = [i / IMAGES_PAR_SECONDE for i in images]
    total = sum(durees) - fondu * (len(durees) - 1)
    entrees = [x for i in range(len(images)) for x in ("-i", f"{i:03d}.mkv")]

    if fondu:
        etapes, video, son, position = [], "0:v", "0:a", 0.0
        for i in range(1, len(images)):
            position += durees[i - 1] - fondu
            etapes.append(f"[{video}][{i}:v]xfade=transition=fade:duration={fondu}:offset={position:.4f}[v{i}]")
            if reglages.son != "musique":
                etapes.append(f"[{son}][{i}:a]acrossfade=d={fondu}[a{i}]")
            video, son = f"v{i}", f"a{i}"
    else:
        n = len(images)
        etapes = ["".join(f"[{i}:v]" for i in range(n)) + f"concat=n={n}:v=1:a=0[v]"]
        if reglages.son != "musique":
            etapes.append("".join(f"[{i}:a]" for i in range(n)) + f"concat=n={n}:v=0:a=1[a]")
        video, son = "v", "a"

    (dossier / "textes.ass").write_text(ecrire_textes(reglages, total - DUREE_FIN, total), encoding="utf-8")
    # Dossier courant = dossier de travail : aucun chemin à échapper dans les filtres.
    shutil.copytree(POLICES, dossier / "polices", dirs_exist_ok=True)
    etapes.append(f"[{video}]subtitles=textes.ass:fontsdir=polices,format=yuv420p[image]")

    if reglages.son == "musique":
        entrees += ["-stream_loop", "-1", *ENTREE_SURE, "-i", str(reglages.musique.resolve())]
        son = f"{len(images)}:a:0"
    # Volume ramené au niveau habituel des réseaux (-14 LUFS), puis fondu sur la fin.
    volume = "anull" if reglages.son == "aucun" else "loudnorm=I=-14:TP=-1.5:LRA=11"
    etapes.append(f"[{son}]atrim=0:{total:.4f},{volume},aresample=48000,"
                  f"afade=t=out:st={total - 1.5:.4f}:d=1.5[bande]")

    _ffmpeg(*entrees, "-filter_complex", ";".join(etapes), "-map", "[image]", "-map", "[bande]",
            "-t", f"{total:.4f}", "-c:v", "libx264", "-preset", "veryfast", "-crf", "21",
            "-maxrate", "10M", "-bufsize", "20M", "-r", IMAGES_PAR_SECONDE,
            "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
            "-c:a", "aac", "-b:a", "160k", "-ac", "2", "-map_metadata", "-1", "-movflags", "+faststart",
            sortie.resolve(), dossier=dossier)
    return total


def monter(
    sources: list[Path],
    reglages: Reglages,
    sortie: Path,
    suivi: Callable[[float, str], None] = lambda avancement, etape: None,
) -> tuple[list[Plan], float]:
    """Monte `sources` dans `sortie` (MP4). Renvoie les plans retenus et la durée du film.

    `suivi(avancement, etape)` est appelé au fil du travail, avec un avancement de 0 à 1.
    """
    reglages.verifier()
    infos = [lire_infos(s) for s in sources]
    mesures = []
    for i, source in enumerate(sources):
        suivi(0.3 * i / len(sources), f"Je regarde la vidéo {i + 1} sur {len(sources)}")
        mesures.append(analyser(source))
    plans = choisir_plans([i.duree for i in infos], mesures, reglages)

    with tempfile.TemporaryDirectory(dir=sortie.parent, prefix="travail-") as temporaire:
        dossier = Path(temporaire)
        images = []
        for i, plan in enumerate(plans):
            suivi(0.3 + 0.35 * i / len(plans), f"Je prépare le passage {i + 1} sur {len(plans)}")
            images.append(round(plan.duree * IMAGES_PAR_SECONDE))
            _couper(sources[plan.video], infos[plan.video], plan, images[-1], reglages, dossier / f"{i:03d}.mkv")
        _carton_fin(reglages, dossier / f"{len(plans):03d}.mkv")
        images.append(round(DUREE_FIN * IMAGES_PAR_SECONDE))
        suivi(0.65, "J'assemble le film et j'ajoute les textes")
        provisoire = dossier / "film.mp4"
        total = _assembler(images, reglages, dossier, provisoire)
        provisoire.replace(sortie)
    suivi(1.0, "Terminé")
    return plans, total
