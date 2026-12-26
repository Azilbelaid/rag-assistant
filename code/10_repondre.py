"""
Étape 10 : rédiger un brouillon de réponse, que le conseiller valide avant envoi.

Le modèle de langage ne reçoit que :
  - les passages de documents que le rôle a le droit de lire ;
  - la réponse type la plus proche.

Par défaut, le rôle est "client" : un brouillon destiné à un client ne doit
contenir que des informations publiques.

À lancer depuis le dossier du projet :
    python code/10_repondre.py "Combien coûte la résiliation ?"
    python code/10_repondre.py "Quelle remise puis-je accorder ?" --role conseiller
"""

import argparse
import importlib
import sys
import time

import torch
import yaml
from transformers import AutoModelForCausalLM, AutoTokenizer, TextStreamer

import cache
from calculs import reponse_calcul
from serveur_llm import ServeurLLM
from vecteurs import charger

reponses_types = importlib.import_module("05_chercher")
documents = importlib.import_module("08_chercher_documents")

CONSIGNES = """Tu es l'assistant d'un conseiller du service client de BilouTel.
Rédige en français un brouillon de réponse, court et poli.
Règles :
- Utilise seulement les informations des extraits ci-dessous.
- Les documents sont plus fiables que la réponse type.
- N'invente aucun prix, délai, numéro ou nom.
- Lis tous les extraits : si l'un d'eux répond à la question, même avec d'autres
  mots, donne la réponse avec ses conditions.
- Seulement si aucun extrait ne répond à la question, écris :
  "Je n'ai pas cette information. Un conseiller va vérifier votre demande."
"""


class Assistant:
    """Charge une fois les deux recherches et le modèle de langage."""

    def __init__(self, config: dict):
        encodeur = charger(config["indexation"]["modele"])
        self.types = reponses_types.Recherche(config, encodeur)
        self.documents = documents.Documents(config, encodeur)
        self.combien = config["documents"]["nombre_resultats"]
        self.reglages = config["generation"]
        # Fichier .gguf : modèle compressé, lancé par llama.cpp.
        self.serveur = None
        if self.reglages["modele"].endswith(".gguf"):
            self.serveur = ServeurLLM(self.reglages)
            return
        self.tokeniseur = AutoTokenizer.from_pretrained(self.reglages["modele"])
        # bfloat16 : deux fois moins de mémoire que float32.
        self.modele = AutoModelForCausalLM.from_pretrained(
            self.reglages["modele"], dtype=torch.bfloat16
        ).eval()

    def preparer(self, question: str, role: str) -> tuple[list[dict], str]:
        """Renvoie les passages autorisés et le message donné au modèle."""
        passages = self.documents.chercher(question, role, self.combien)
        position, _ = self.types.chercher(question, 1)[0]
        extraits = "\n\n".join(f"[Document : {p['titre']}]\n{p['texte']}" for p in passages)
        type_ = self.types.base.iloc[position]["response"]
        # Le rôle vient du programme, jamais du texte tapé par la personne.
        if role == "client":
            demandeur = "Question du client"
        else:
            demandeur = f"Question d'un employé (rôle {role}), autorisé à lire ces extraits"
        message = f"{extraits}\n\n[Réponse type]\n{type_}\n\n{demandeur} : {question}"
        return passages, message

    def repondre(self, question: str, role: str, progressif: bool = False) -> tuple[str, list[dict]]:
        """progressif : affiche le brouillon mot par mot pendant sa rédaction."""
        # Les montants sont calculés par le programme, sans appeler le modèle.
        calcul = reponse_calcul(question)
        if calcul:
            if progressif:
                print(calcul)
            return calcul, [{"titre": "Calcul du programme (tarifs et règles publics)", "niveau": "public"}]
        passages, message = self.preparer(question, role)
        if self.serveur:
            return self.serveur.rediger(CONSIGNES, message, progressif), passages
        entree = self.tokeniseur.apply_chat_template(
            [{"role": "system", "content": CONSIGNES}, {"role": "user", "content": message}],
            add_generation_prompt=True,
            enable_thinking=False,
            return_tensors="pt",
            return_dict=True,
        )
        # Même appareil que le modèle (carte graphique dans la démo en ligne).
        entree = entree.to(self.modele.device)
        afficheur = None
        if progressif:
            afficheur = TextStreamer(self.tokeniseur, skip_prompt=True, skip_special_tokens=True)
        with torch.no_grad():
            # do_sample=False : la même question donne toujours la même réponse.
            sortie = self.modele.generate(
                **entree, max_new_tokens=self.reglages["longueur_max"], do_sample=False,
                streamer=afficheur,
            )
        nouveau = sortie[0][entree["input_ids"].shape[1]:]
        return self.tokeniseur.decode(nouveau, skip_special_tokens=True).strip(), passages


def main():
    with open("config.yaml", encoding="utf-8") as f:
        config = yaml.safe_load(f)
    lecteur = argparse.ArgumentParser(description="Rédige un brouillon de réponse.")
    lecteur.add_argument("question")
    lecteur.add_argument(
        "--role",
        choices=list(config["documents"]["droits"]),
        default=config["generation"]["role_par_defaut"],
    )
    demande = lecteur.parse_args()

    debut = time.time()
    entete = f"\n=== BROUILLON à valider par le conseiller (droits : {demande.role}) ===\n"
    connu = cache.chercher(demande.question, demande.role)
    if connu:
        # Déjà rédigé : le modèle n'est même pas chargé.
        brouillon, passages = connu
        print(entete)
        print(brouillon)
    else:
        assistant = Assistant(config)
        debut = time.time()
        print(entete, flush=True)
        brouillon, passages = assistant.repondre(demande.question, demande.role, progressif=True)
        cache.enregistrer(demande.question, demande.role, brouillon, passages)
    print("\n--- Sources")
    for passage in passages:
        print(f"- {passage['titre']} [{passage['niveau']}]")
    origine = "Repris du cache" if connu else "Rédigé"
    print(f"\n{origine} en {time.time() - debut:.0f} secondes")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
