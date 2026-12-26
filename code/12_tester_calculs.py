"""
Étape 12 : vérifier les calculs, sans modèle (quelques secondes).

À lancer depuis le dossier du projet :
    python code/12_tester_calculs.py
"""

import sys

from calculs import frais, reponse_calcul

# (question, texte attendu) ; None : le programme ne doit pas répondre.
CAS = [
    ("Combien coûte la résiliation de Bilou 100 engagé 24 mois après 14 mois ?", "37,48 €"),
    ("frais de résiliation, engagement de 12 mois, forfait Bilou 5, il reste 3 mois", "20,97 €"),
    ("combien coûte la résiliation d'un forfait engagé 24 mois ?", "préciser"),
    ("Combien coûte la résiliation de ma box ?", "49,00 €"),
    ("J'ai dépassé de 3 Go, combien je vais payer ?", "12,00 €"),
    ("Combien coûtent 10 minutes et 2 Go au Canada ?", "39,00 €"),
    ("Ma box Fibre est en panne depuis 5 jours, quel remboursement ?", "5,00 €"),
    ("Coupure de 6 jours sur Bilou Max, combien d'avoir ?", "5,00 €"),
    ("Combien coûte Bilou 100 par an ?", "179,88 €"),
    ("Prix de Bilou 5 et Box Fibre Max ensemble ?", "46,98 €"),
    ("Combien je paie au départ pour la Box Fibre ?", "68,99 €"),
    ("Combien coûte une carte SIM ?", None),
    ("Quel est le prix du forfait Bilou 100 ?", None),
    ("Quels sont les frais de fermeture d'une box internet ?", None),
    ("Quel est le salaire de Camille Durand ?", None),
    ("Comment résilier mon forfait ?", None),
]


def main():
    assert frais(14.99, 24, 10) == 74.95
    assert frais(14.99, 24, 12) == 44.97
    assert frais(24.99, 24, 24) == 0
    erreurs = 0
    for question, attendu in CAS:
        reponse = reponse_calcul(question)
        juste = reponse is None if attendu is None else attendu in (reponse or "")
        if not juste:
            erreurs += 1
            print(f"ERREUR : {question}\n  attendu {attendu}, obtenu {reponse}")
    print(f"{len(CAS) - erreurs}/{len(CAS)} cas justes")
    sys.exit(1 if erreurs else 0)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
