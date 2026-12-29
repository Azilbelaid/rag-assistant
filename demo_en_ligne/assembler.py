"""
Rassembler dans un dossier tout ce que le Space Hugging Face doit contenir.

À lancer depuis le dossier du projet :
    python demo_en_ligne/assembler.py chemin/du/dossier_de_sortie

Seuls les fichiers listés ici sont copiés : ni cache, ni messages, ni comptes du PC.
"""

import shutil
import sys
from pathlib import Path

FICHIERS = [
    "config.yaml",
    "comptes_demo.csv",
    "data/base_connaissances_fr.csv",
    "data/questions_exemples_fr.csv",
    "data/index.npy",
    "data/index_exemples.npy",
    "data/passages.csv",
    "data/index_passages.npy",
]
MODULES = ["05_chercher", "08_chercher_documents", "10_repondre", "cache", "calculs",
           "comptes", "serveur_llm", "tri", "vecteurs"]


def main():
    if len(sys.argv) != 2:
        sys.exit("Usage : python demo_en_ligne/assembler.py dossier_de_sortie")
    sortie = Path(sys.argv[1])
    if sortie.exists() and any(sortie.iterdir()):
        sys.exit("Le dossier de sortie doit être vide.")
    copies = [(f"demo_en_ligne/{nom}", nom) for nom in ("app.py", "outils_cpu.py", "README.md", "requirements.txt")]
    copies += [(f, f) for f in FICHIERS]
    copies += [(f"code/{m}.py", f"code/{m}.py") for m in MODULES]
    # Documents publics, internes et confidentiels : tous fictifs.
    copies += [(d.as_posix(), d.as_posix()) for d in sorted(Path("documents").glob("*/*.md"))]
    for source, cible in copies:
        (sortie / cible).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, sortie / cible)
    print(f"{len(copies)} fichiers copiés dans {sortie}")


if __name__ == "__main__":
    main()
