"""
Étape 13 : vérifier la connexion, avec des comptes provisoires (sans modèle).

Les mots de passe sont tirés au hasard et le fichier de comptes est temporaire.

À lancer depuis le dossier du projet :
    python code/13_tester_comptes.py
"""

import secrets
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from streamlit.testing.v1 import AppTest

import comptes


def connecter(identifiant: str, mot_de_passe: str) -> AppTest:
    ecran = AppTest.from_file("app_conseiller.py", default_timeout=300).run()
    ecran.text_input[0].input(identifiant)
    ecran.text_input[1].input(mot_de_passe)
    ecran.button[0].click()
    return ecran.run()


def main():
    with tempfile.TemporaryDirectory() as dossier:
        comptes.FICHIER = Path(dossier) / "utilisateurs.json"
        mot = secrets.token_urlsafe(16)
        comptes.creer("essai", mot, "conseiller")

        assert mot not in comptes.FICHIER.read_text(encoding="utf-8"), "mot de passe en clair"
        assert comptes.verifier("essai", mot) == "conseiller"
        assert comptes.verifier("essai", mot + "x") is None
        assert comptes.verifier("inconnu", mot) is None

        ecran = AppTest.from_file("app_conseiller.py", default_timeout=300).run()
        assert not ecran.tabs, "écran accessible sans connexion"
        assert not connecter("essai", "mauvais mot de passe").tabs
        ecran = connecter("essai", mot)
        assert not ecran.exception, ecran.exception
        assert [onglet.label for onglet in ecran.tabs] == ["Demandes des clients", "Assistant interne"]
        assert any("essai (conseiller)" in c.value for c in ecran.caption)

        for _ in range(comptes.ESSAIS_MAXIMUM):
            comptes.verifier("essai", "faux")
        assert comptes.verifier("essai", mot) is None, "pas de blocage après trop d'essais"
    print("Connexion : toutes les vérifications passent.")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
