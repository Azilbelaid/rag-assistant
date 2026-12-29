"""
Tri et recherche sur le processeur, dans un programme à part.

Pourquoi à part : sur Hugging Face, un calcul fait par le programme principal avant
l'arrivée de la carte graphique empêche ensuite de s'en servir
("No CUDA GPUs are available").

Lancé par app.py. Une ligne JSON reçue, une ligne JSON renvoyée.
"""

import json
import os
import subprocess
import sys
import threading
from pathlib import Path


class OutilsCPU:
    """Côté app.py : démarre le programme et lui parle."""

    def __init__(self, config: dict, dossier_code: Path):
        env = {k: v for k, v in os.environ.items() if k != "SPACES_ZERO_GPU"}
        env["CUDA_VISIBLE_DEVICES"] = ""
        env["PYTHONIOENCODING"] = "utf-8"
        self.programme = subprocess.Popen(
            [sys.executable, str(Path(__file__).resolve()), str(dossier_code)],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, env=env, encoding="utf-8",
        )
        self.verrou = threading.Lock()  # une demande à la fois
        self.demander(config=config)

    def demander(self, **demande):
        with self.verrou:
            self.programme.stdin.write(json.dumps(demande) + "\n")
            self.programme.stdin.flush()
            ligne = self.programme.stdout.readline()
        if not ligne:
            raise RuntimeError("Le programme de tri s'est arrêté.")
        resultat = json.loads(ligne)
        if "erreur" in resultat:
            raise RuntimeError(resultat["erreur"])
        return resultat["valeur"]

    def analyser(self, message: str) -> dict:
        return self.demander(tri=message)

    def chercher(self, question: str, role: str, combien: int) -> list[dict]:
        return self.demander(recherche=question, role=role, combien=combien)


def main():
    # Les messages des bibliothèques vont dans le journal, pas dans les réponses.
    sortie, sys.stdout = sys.stdout, sys.stderr
    sys.path.insert(0, sys.argv[1])
    import importlib

    from tri import Tri

    config = json.loads(sys.stdin.readline())["config"]
    tri = Tri(config["tri"])
    documents = importlib.import_module("08_chercher_documents").Documents(config)

    def repondre(valeur):
        sortie.write(json.dumps(valeur) + "\n")
        sortie.flush()

    repondre({"valeur": "prêt"})
    for ligne in sys.stdin:
        demande = json.loads(ligne)
        try:
            if "tri" in demande:
                valeur = tri.analyser(demande["tri"])
            else:
                trouves = documents.chercher(demande["recherche"], demande["role"], demande["combien"])
                valeur = [{"titre": p["titre"], "texte": p["texte"]} for p in trouves]
            repondre({"valeur": valeur})
        except Exception as erreur:
            repondre({"erreur": f"{type(erreur).__name__} : {erreur}"})


if __name__ == "__main__":
    main()
