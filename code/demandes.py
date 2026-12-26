"""
Demandes des clients, partagées entre l'écran client et l'écran conseiller.

Un simple fichier JSON suffit pour un prototype à un seul conseiller. Un vrai
service utiliserait une base de données (accès simultanés, sauvegarde).
"""

import json
import os
import uuid
from datetime import datetime
from pathlib import Path

FICHIER = Path("data/demandes.json")


def lire() -> list[dict]:
    if not FICHIER.exists():
        return []
    return json.loads(FICHIER.read_text(encoding="utf-8"))


def ecrire(demandes: list[dict]) -> None:
    FICHIER.parent.mkdir(exist_ok=True)
    provisoire = FICHIER.with_suffix(".tmp")
    provisoire.write_text(json.dumps(demandes, ensure_ascii=False, indent=1), encoding="utf-8")
    # Remplacement d'un seul coup : l'autre écran ne lit jamais un fichier à moitié écrit.
    os.replace(provisoire, FICHIER)


def ajouter(message: str) -> str:
    demande = {
        "id": uuid.uuid4().hex[:8],
        "date": datetime.now().strftime("%d/%m %H:%M"),
        "message": message,
        "reponse": None,
    }
    ecrire(lire() + [demande])
    return demande["id"]


def repondre(identifiant: str, reponse: str) -> None:
    """Seule une réponse validée par le conseiller est enregistrée."""
    demandes = lire()
    for demande in demandes:
        if demande["id"] == identifiant:
            demande["reponse"] = reponse
    ecrire(demandes)
