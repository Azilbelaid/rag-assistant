"""
Tri des messages : catégorie, humeur du client et service à prévenir.

Les deux modèles CamemBERT viennent du projet tri-tickets, qui les a entraînés.
Ce projet les utilise seulement.
"""

import torch
from transformers import AutoModelForSequenceClassification, AutoTokenizer


class Tri:
    def __init__(self, reglages: dict):
        self.reglages = reglages
        self.modeles = {}
        for nom in ("categorie", "humeur"):
            dossier = reglages[f"modele_{nom}"]
            modele = AutoModelForSequenceClassification.from_pretrained(dossier).eval()
            self.modeles[nom] = (AutoTokenizer.from_pretrained(dossier), modele)

    def deviner(self, nom: str, message: str) -> tuple[str, float]:
        """Réponse d'un des deux modèles et sa confiance, entre 0 et 1."""
        tokeniseur, modele = self.modeles[nom]
        entree = tokeniseur(message, truncation=True, max_length=64, return_tensors="pt")
        with torch.no_grad():
            confiances = modele(**entree).logits.softmax(dim=1)[0]
        numero = confiances.argmax().item()
        return modele.config.id2label[numero], confiances[numero].item()

    def analyser(self, message: str) -> dict:
        categorie, confiance_categorie = self.deviner("categorie", message)
        humeur, confiance_humeur = self.deviner("humeur", message)
        return {
            "categorie": self.reglages["categories"][categorie]["nom"],
            "service": self.reglages["categories"][categorie]["service"],
            "humeur": self.reglages["humeurs"][humeur],
            "confiance_categorie": confiance_categorie,
            "confiance_humeur": confiance_humeur,
        }
