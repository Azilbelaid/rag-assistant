"""
Comptes des employés : le rôle est attaché au compte, personne ne le choisit.

Les mots de passe ne sont jamais enregistrés : seulement leur empreinte
(scrypt, avec un sel différent par compte). Le fichier est dans data/, non publié.

Créer un compte (le mot de passe se tape au clavier, sans s'afficher) :
    python code/comptes.py identifiant conseiller
    python code/comptes.py identifiant direction
"""

import argparse
import getpass
import hashlib
import hmac
import json
import secrets
import time
from pathlib import Path

FICHIER = Path("data/utilisateurs.json")
ROLES = ("conseiller", "direction")
LONGUEUR_MINIMALE = 12
ESSAIS_MAXIMUM = 5
BLOCAGE_SECONDES = 60

# Échecs récents par identifiant : {identifiant: (nombre, heure du dernier)}.
echecs: dict[str, tuple[int, float]] = {}


def empreinte(mot_de_passe: str, sel: bytes) -> str:
    return hashlib.scrypt(mot_de_passe.encode(), salt=sel, n=2**14, r=8, p=1).hex()


def lire() -> dict:
    return json.loads(FICHIER.read_text(encoding="utf-8")) if FICHIER.exists() else {}


def creer(identifiant: str, mot_de_passe: str, role: str, minimum: int = LONGUEUR_MINIMALE) -> None:
    if role not in ROLES:
        raise ValueError(f"Rôle inconnu : {role}")
    if len(mot_de_passe) < minimum:
        raise ValueError(f"Mot de passe trop court ({minimum} caractères minimum).")
    sel = secrets.token_bytes(16)
    comptes = lire()
    comptes[identifiant] = {"role": role, "sel": sel.hex(), "empreinte": empreinte(mot_de_passe, sel)}
    FICHIER.parent.mkdir(exist_ok=True)
    FICHIER.write_text(json.dumps(comptes, indent=1), encoding="utf-8")


def bloque(identifiant: str) -> bool:
    nombre, dernier = echecs.get(identifiant, (0, 0.0))
    return nombre >= ESSAIS_MAXIMUM and time.time() - dernier < BLOCAGE_SECONDES


def verifier(identifiant: str, mot_de_passe: str) -> str | None:
    """Rôle du compte si le mot de passe est juste, sinon None."""
    if bloque(identifiant):
        return None
    compte = lire().get(identifiant)
    # Compte inconnu : on calcule quand même, pour ne pas le révéler par la durée.
    sel = bytes.fromhex(compte["sel"]) if compte else b"0" * 16
    calculee = empreinte(mot_de_passe, sel)
    if compte and hmac.compare_digest(calculee, compte["empreinte"]):
        echecs.pop(identifiant, None)
        return compte["role"]
    echecs[identifiant] = (echecs.get(identifiant, (0, 0.0))[0] + 1, time.time())
    return None


def main():
    lecteur = argparse.ArgumentParser(description="Créer ou remplacer un compte employé.")
    lecteur.add_argument("identifiant")
    lecteur.add_argument("role", choices=ROLES)
    demande = lecteur.parse_args()

    mot_de_passe = getpass.getpass(f"Mot de passe ({LONGUEUR_MINIMALE} caractères minimum) : ")
    if mot_de_passe != getpass.getpass("Le même, encore une fois : "):
        raise SystemExit("Les deux saisies sont différentes.")
    try:
        creer(demande.identifiant, mot_de_passe, demande.role)
    except ValueError as erreur:
        raise SystemExit(str(erreur))
    print(f"Compte « {demande.identifiant} » enregistré (rôle {demande.role}).")


if __name__ == "__main__":
    main()
