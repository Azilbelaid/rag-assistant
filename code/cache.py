"""
Cache des brouillons : une question déjà posée est rendue sans relancer le modèle.

Deux précautions :
  - la clé contient le rôle : un client ne reçoit jamais un brouillon écrit
    pour la direction ;
  - le cache est vidé dès qu'un document, un réglage ou le code change.

Seules les questions identiques (aux majuscules et à la ponctuation près) sont
reconnues. Comparer le sens serait risqué : "engagé 12 mois" et "engagé 24 mois"
se ressemblent beaucoup et n'ont pas la même réponse.

Le fichier est dans data/ (non publié), mais il est en clair.
"""

import hashlib
import json
import re
from pathlib import Path

FICHIER = Path("data/cache.json")


def empreinte() -> str:
    """Change dès qu'un fichier qui influence les réponses change."""
    fichiers = sorted(Path("documents").glob("*/*.md")) + [
        Path("config.yaml"),
        Path("code/10_repondre.py"),
        Path("code/calculs.py"),
        Path("code/serveur_llm.py"),
        Path("data/base_connaissances_fr.csv"),
    ]
    somme = hashlib.sha256()
    for chemin in fichiers:
        somme.update(chemin.as_posix().encode() + chemin.read_bytes())
    return somme.hexdigest()


def cle(question: str, role: str) -> str:
    mots = re.findall(r"\w+", question.lower())
    return f"{role}|{' '.join(mots)}"


def lire() -> dict:
    """Brouillons enregistrés, ou rien si le cache est périmé."""
    if not FICHIER.exists():
        return {}
    contenu = json.loads(FICHIER.read_text(encoding="utf-8"))
    return contenu["reponses"] if contenu["empreinte"] == empreinte() else {}


def chercher(question: str, role: str) -> tuple[str, list[dict]] | None:
    trouve = lire().get(cle(question, role))
    return (trouve["brouillon"], trouve["sources"]) if trouve else None


def enregistrer(question: str, role: str, brouillon: str, sources: list[dict]) -> None:
    reponses = lire()
    reponses[cle(question, role)] = {
        "brouillon": brouillon,
        "sources": [{"titre": s["titre"], "niveau": s["niveau"]} for s in sources],
    }
    FICHIER.write_text(
        json.dumps({"empreinte": empreinte(), "reponses": reponses}, ensure_ascii=False, indent=1),
        encoding="utf-8",
    )
