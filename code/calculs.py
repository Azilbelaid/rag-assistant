"""
Calculs faits par le programme, sans modèle de langage.

Un petit modèle se trompe dans les calculs. Ici chaque règle est codée : le
résultat est toujours le même. Si le programme n'a pas toutes les données, il
ne répond pas (ou demande ce qui manque) et ne devine jamais.

Les prix sont lus dans documents/public/. Les règles viennent de ces mêmes
documents : si une règle change, ce fichier doit changer aussi.
"""

import re
from pathlib import Path

DOSSIER = Path("documents/public")
MONTANT = r"combien|co[uû]t|prix|tarif|frais|p[ée]nalit|total|payer|factur|rembours|dédommag|indemni"
ZONES = {
    "Suisse et Royaume-Uni": r"suisse|royaume-uni|angleterre|londres",
    "Amérique du Nord": r"états-unis|etats-unis|usa|canada|am[ée]rique du nord|new york",
    "Reste du monde": r"maroc|alg[ée]rie|tunisie|chine|japon|s[ée]n[ée]gal|turquie|reste du monde",
}


def nombre(texte: str) -> float:
    return float(texte.replace(",", "."))


def euros(montant: float) -> str:
    return f"{montant:.2f} €".replace(".", ",")


def lire(nom: str) -> str:
    return (DOSSIER / nom).read_text(encoding="utf-8")


def lire_prix() -> dict:
    """{nom en minuscules: (nom, prix)} pour les lignes "| nom | x € |" de la grille."""
    lignes = re.findall(r"^\| ([^|]+?) \| ([\d,]+) € \|", lire("tarifs.md"), re.MULTILINE)
    return {nom.lower(): (nom, nombre(prix)) for nom, prix in lignes}


def lire_zones() -> dict:
    """{zone: (prix de la minute, prix du Go)} hors Union européenne."""
    lignes = re.findall(r"^\| ([^|]+?) \| ([\d,]+) € \| ([\d,]+) € \|", lire("international.md"), re.MULTILINE)
    return {zone: (nombre(minute), nombre(go)) for zone, minute, go in lignes}


def offres_citees(q: str) -> list[tuple[str, float]]:
    """Forfaits et box nommés dans la question (le nom le plus long d'abord)."""
    offres = {n: v for n, v in lire_prix().items() if n.startswith(("bilou", "box fibre"))}
    trouvees = []
    for nom in sorted(offres, key=len, reverse=True):
        if re.search(rf"\b{nom}\b", q):
            trouvees.append(offres[nom])
            q = q.replace(nom, " ")
    return trouvees


def frais(prix: float, engagement: int, ecoules: int) -> float:
    """Frais de résiliation après `ecoules` mois d'un engagement de 12 ou 24 mois."""
    if engagement == 12:
        return round((12 - ecoules) * prix, 2)
    if ecoules < 12:
        return round((12 - ecoules) * prix + 0.25 * 12 * prix, 2)
    return round(0.25 * (24 - ecoules) * prix, 2)


def resiliation(q: str) -> str | None:
    if not re.search(r"r[ée]sili", q):
        return None
    if "box" in q:
        return (
            f"La fermeture d'une box coûte {euros(49)}. La box doit être rendue sous 30 jours, "
            f"sinon {euros(lire_prix()['box non restituée'][1])} sont facturés."
        )
    engagement = re.search(r"engag\w*\D{0,15}(12|24) mois|(12|24) mois d.engagement", q)
    if not engagement:
        return None
    engagement = int(engagement.group(1) or engagement.group(2))
    offres = offres_citees(q)
    ecoules = re.search(r"(?:après|apres|au bout de|depuis) (\d+) mois", q)
    reste = re.search(r"reste (\d+) mois", q)
    if ecoules:
        ecoules = int(ecoules.group(1))
    elif reste:
        ecoules = engagement - int(reste.group(1))

    if len(offres) != 1 or ecoules is None or not 0 <= ecoules <= engagement:
        if engagement == 12:
            regle = "les mensualités restantes sont dues."
        else:
            regle = (
                "avant la fin du 12e mois, les mensualités restantes jusqu'au 12e mois sont dues, "
                "plus 25 % de celles de la seconde année ; après le 12e mois, 25 % des mensualités "
                "restantes sont dues."
            )
        return (
            f"Pour un engagement de {engagement} mois, {regle}\n"
            "Pouvez-vous préciser votre forfait et depuis combien de mois vous l'avez ? "
            "Nous calculerons le montant exact."
        )
    nom, mensuel = offres[0]
    return (
        f"Pour le forfait {nom} ({euros(mensuel)} par mois) avec un engagement de {engagement} mois, "
        f"résilié après {ecoules} mois, les frais de résiliation sont de "
        f"{euros(frais(mensuel, engagement, ecoules))}."
    )


def etranger(q: str) -> str | None:
    zone = next((z for z, motif in ZONES.items() if re.search(motif, q)), None)
    minutes = re.search(r"(\d+) ?(?:minutes?|min)\b", q)
    go = re.search(r"(\d+(?:,\d+)?) ?(?:go|giga\w*)\b", q)
    if not zone or not (minutes or go):
        return None
    prix_minute, prix_go = lire_zones()[zone]
    lignes, total = [], 0.0
    if minutes:
        cout = int(minutes.group(1)) * prix_minute
        lignes.append(f"{minutes.group(1)} minutes d'appel : {euros(cout)}")
        total += cout
    if go:
        cout = nombre(go.group(1)) * prix_go
        lignes.append(f"{go.group(1)} Go : {euros(cout)}")
        total += cout
    plafond = " Par défaut, les données sont bloquées à 60 € hors Europe." if go and nombre(go.group(1)) * prix_go > 60 else ""
    return f"Zone {zone} : " + " ; ".join(lignes) + f". Total : {euros(total)}.{plafond}"


def hors_forfait(q: str) -> str | None:
    go = re.search(r"(\d+(?:,\d+)?) ?(?:go|giga\w*)\b", q)
    if not go or not re.search(r"hors[ -]forfait|d[ée]pass", q):
        return None
    unitaire = lire_prix()["hors forfait données, par go"][1]
    return (
        f"Un dépassement de {go.group(1)} Go coûte {euros(nombre(go.group(1)) * unitaire)} "
        f"({euros(unitaire)} par Go)."
    )


def interruption(q: str) -> str | None:
    jours = re.search(r"(\d+) jours?", q)
    offres = offres_citees(q)
    if not jours or len(offres) != 1 or not re.search(r"coupure|coup[ée]|panne|interruption|sans (internet|r[ée]seau)", q):
        return None
    jours = int(jours.group(1))
    nom, mensuel = offres[0]
    if jours <= 2:
        return "Un avoir n'est dû que pour une coupure totale de plus de 48 heures consécutives."
    return (
        f"Pour une coupure totale de {jours} jours sur {nom}, l'avoir est de "
        f"{euros(mensuel / 30 * jours)}, à demander dans les 60 jours, si la coupure est imputable à BilouTel."
    )


def total_offres(q: str) -> str | None:
    """Coût d'une ou plusieurs offres, sur une durée, ou au démarrage."""
    offres = offres_citees(q)
    if not offres:
        return None
    mensuel = sum(prix for _, prix in offres)
    noms = " + ".join(nom for nom, _ in offres)
    if re.search(r"mise en service|premi[eè]re facture|pour commencer|au d[ée]part|d[ée]marrer|souscri", q):
        prix = lire_prix()
        extra = sum(
            prix["mise en service de la box"][1] if nom.startswith("Box") else prix["carte sim ou esim"][1]
            for nom, _ in offres
        )
        return (
            f"Au démarrage pour {noms} : {euros(extra)} de frais (SIM ou mise en service), "
            f"plus {euros(mensuel)} pour le premier mois, soit {euros(extra + mensuel)}."
        )
    mois = re.search(r"(\d+) mois", q)
    ans = re.search(r"(\d+) ans?\b", q)
    if mois:
        duree = int(mois.group(1))
    elif ans:
        duree = 12 * int(ans.group(1))
    elif re.search(r"par an|l.ann[ée]e|annuel|un an", q):
        duree = 12
    elif len(offres) > 1:
        return f"{noms} coûtent ensemble {euros(mensuel)} par mois."
    else:
        return None
    return f"{noms} sur {duree} mois : {euros(mensuel * duree)} ({euros(mensuel)} par mois)."


def reponse_calcul(question: str) -> str | None:
    """Brouillon calculé, ou None : le modèle de langage répondra."""
    q = re.sub(r"\s+", " ", question.lower())
    if re.search(r"r[ée]sili", q):
        return resiliation(q) if re.search(MONTANT, q) else None
    if not re.search(MONTANT + r"|avoir", q):
        return None
    for calcul in (etranger, hors_forfait, interruption, total_offres):
        reponse = calcul(q)
        if reponse:
            return reponse
    return None
