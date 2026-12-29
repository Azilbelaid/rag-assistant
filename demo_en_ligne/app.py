"""
Démo en ligne : les deux écrans (client et conseiller), écrits avec Gradio pour
être hébergés sur Hugging Face.

Différences avec la version locale (code/app_client.py et app_conseiller.py) :
  - les messages sont propres à chaque visiteur et disparaissent quand il ferme la page ;
  - le modèle tourne sur la carte graphique prêtée par Hugging Face ;
  - seuls les comptes de démonstration existent.

Pour l'essayer sur son PC, depuis le dossier du projet :
    python demo_en_ligne/app.py
"""

import csv
import importlib
import os
import sys
import tempfile
import uuid
from pathlib import Path

import spaces  # avant torch : nécessaire sur Hugging Face
import gradio as gr
import yaml

# En ligne, app.py est à côté de code/ ; dans le projet, il est dans demo_en_ligne/.
ICI = Path(__file__).resolve().parent
RACINE = ICI if (ICI / "code").is_dir() else ICI.parent
os.chdir(RACINE)
sys.path.insert(0, str(RACINE / "code"))
sys.path.insert(0, str(ICI))

import comptes  # noqa: E402
from calculs import reponse_calcul  # noqa: E402
from outils_cpu import OutilsCPU  # noqa: E402

EN_LIGNE = "SPACE_ID" in os.environ
ROLE_CLIENT = "client"

with open("config.yaml", encoding="utf-8") as f:
    CONFIG = yaml.safe_load(f)
if EN_LIGNE:
    # Les modèles sont pris sur Hugging Face au lieu du disque.
    CONFIG["indexation"]["modele"] = "intfloat/multilingual-e5-small"
    CONFIG["generation"]["modele"] = "Qwen/Qwen3-4B"
    CONFIG["tri"]["modele_categorie"] = "/modeles/categorie"
    CONFIG["tri"]["modele_humeur"] = "/modeles/humeur"

# Comptes de démonstration, recréés à chaque démarrage.
comptes.FICHIER = Path(tempfile.mkdtemp()) / "utilisateurs.json"
with open("comptes_demo.csv", encoding="utf-8") as f:
    for compte in csv.DictReader((l for l in f if not l.startswith("#")), delimiter=";"):
        comptes.creer(compte["identifiant"], compte["mot_de_passe"], compte["role"], minimum=4)

# Le tri tourne à part : voir outils_cpu.py.
OUTILS = OutilsCPU(CONFIG, RACINE / "code")
ASSISTANT = importlib.import_module("10_repondre").Assistant(CONFIG)
if EN_LIGNE:
    ASSISTANT.modele.to("cuda")


# 30 s suffisent, et un visiteur sans compte a peu de temps de carte graphique par jour.
@spaces.GPU(duration=30)
def rediger_avec_modele(question: str, role: str) -> tuple[str, list[str]]:
    reponse, sources = ASSISTANT.repondre(question, role)
    return reponse, [s["titre"] for s in sources]


def rediger(question: str, role: str) -> tuple[str, str]:
    """Réponse et liste des sources. La carte graphique n'est prise que si besoin."""
    calcul = reponse_calcul(question)
    if calcul:
        return calcul, "Calcul du programme (tarifs et règles publics)"
    for essai in (1, 2):
        try:
            reponse, titres = rediger_avec_modele(question, role)
            return reponse, "\n".join(titres)
        except gr.Error:
            raise
        except Exception as erreur:
            # Il arrive que la carte graphique partagée ne réponde pas : on réessaie une fois.
            print(f"Rédaction impossible (essai {essai}) :", type(erreur).__name__, erreur)
    raise gr.Error("Rédaction impossible pour le moment (carte graphique indisponible). Réessayez plus tard.")


# --- Essai rapide : tout sur un écran, sans connexion ----------------------

EXEMPLES = [
    "Comment résilier mon forfait ?",
    "Ma facture est plus élevée que d'habitude, pourquoi ?",
    "Ma connexion internet ne marche plus depuis trois jours, c'est inadmissible.",
]


def trier(message: str) -> str:
    a = OUTILS.analyser(message)
    return (
        f"Catégorie : {a['categorie']} ({a['confiance_categorie']:.0%})\n"
        f"Humeur : {a['humeur']} ({a['confiance_humeur']:.0%})\n"
        f"Service concerné : {a['service']}"
    )


def essayer(message: str):
    """Le tri s'affiche tout de suite, puis le brouillon."""
    message = message.strip()[:1000]
    if not message:
        raise gr.Error("Écrivez d'abord une question, ou cliquez sur un exemple.")
    tri = trier(message)
    yield tri, "Rédaction en cours…", ""
    try:
        # Pas de connexion ici : toujours les droits "client".
        texte, titres = rediger(message, ROLE_CLIENT)
    except gr.Error as erreur:
        # Sans carte graphique, la recherche marche encore : on montre ce qu'elle a trouvé.
        print("Essai sans rédaction :", erreur.message)
        passages = OUTILS.chercher(message, ROLE_CLIENT, 2)
        texte = (
            "La carte graphique gratuite est occupée : l'IA ne peut pas rédiger pour le moment. "
            "Voici les passages trouvés dans les documents, qu'elle utilise pour répondre.\n\n"
        ) + "\n\n".join(f"[{p['titre']}]\n{p['texte']}" for p in passages)
        titres = "\n".join(p["titre"] for p in passages)
    yield tri, texte, titres


# --- Écran client ---------------------------------------------------------

def suivi(demandes: list[dict]) -> str:
    return "\n\n".join(
        f"Votre message : {d['message']}\nRéponse : {d['reponse'] or 'en attente d’un conseiller'}"
        for d in reversed(demandes)
    )


def envoyer(message: str, demandes: list[dict]):
    if not message.strip():
        raise gr.Error("Écrivez d'abord un message.")
    demandes = demandes + [{"id": uuid.uuid4().hex[:8], "message": message.strip()[:1000], "reponse": None}]
    return demandes, "", suivi(demandes), choix(demandes)


# --- Écran conseiller ------------------------------------------------------

def choix(demandes: list[dict]):
    attente = [(d["message"][:80], d["id"]) for d in demandes if not d["reponse"]]
    return gr.update(choices=attente, value=attente[0][1] if attente else None)


def exiger(compte) -> str:
    """Rôle du compte connecté. Il est gardé par le serveur, jamais lu dans la page."""
    if not compte:
        raise gr.Error("Connectez-vous d'abord.")
    return compte[1]


def connecter(identifiant: str, mot_de_passe: str, demandes: list[dict]):
    role = comptes.verifier(identifiant.strip(), mot_de_passe)
    if not role:
        raise gr.Error("Identifiant ou mot de passe incorrect (ou trop d'essais : attendez une minute).")
    return (
        (identifiant.strip(), role),
        gr.update(visible=False),
        gr.update(visible=True),
        f"Connecté : **{identifiant.strip()}** ({role})",
        "",
        choix(demandes),
    )


def deconnecter():
    return None, gr.update(visible=True), gr.update(visible=False), "", "", "", ""


def trouver(demandes: list[dict], identifiant: str) -> dict:
    for demande in demandes:
        if demande["id"] == identifiant:
            return demande
    raise gr.Error("Choisissez d'abord une demande (envoyez-en une dans l'onglet Client).")


def analyser(identifiant: str, demandes: list[dict], compte):
    if not compte or not identifiant:
        return "", "", "", ""
    message = trouver(demandes, identifiant)["message"]
    return message, trier(message), "", ""


def brouillon(identifiant: str, demandes: list[dict], compte):
    exiger(compte)
    # Toujours les droits "client" : ce texte est destiné au client.
    return rediger(trouver(demandes, identifiant)["message"], ROLE_CLIENT)


def valider(identifiant: str, texte: str, demandes: list[dict], compte):
    exiger(compte)
    if not texte.strip():
        raise gr.Error("La réponse est vide.")
    trouver(demandes, identifiant)
    demandes = [{**d, "reponse": texte.strip()} if d["id"] == identifiant else d for d in demandes]
    return demandes, choix(demandes), suivi(demandes), ""


def interroger(question: str, compte):
    role = exiger(compte)
    if not question.strip():
        raise gr.Error("Écrivez d'abord une question.")
    return rediger(question.strip()[:1000], role)


# --- Page -------------------------------------------------------------------

with gr.Blocks(title="BilouTel - Assistant service client") as demo:
    gr.Markdown(
        "# BilouTel : assistant de service client\n"
        "Démonstration avec un opérateur **fictif**. N'écrivez aucune donnée personnelle."
    )
    demandes = gr.State([])
    compte = gr.State(None)

    with gr.Tab("Essayer"):
        gr.Markdown("Posez une question de client : l'IA cherche dans les documents et prépare la réponse.")
        essai = gr.Textbox(label="Question du client", lines=2, max_length=1000)
        gr.Examples(EXEMPLES, inputs=essai, label="Exemples à cliquer")
        bouton_essai = gr.Button("Voir la réponse de l'IA", variant="primary")
        essai_texte = gr.Textbox(label="Brouillon de l'IA (un conseiller le relit avant l'envoi)", lines=8, interactive=False)
        essai_sources = gr.Textbox(label="Documents utilisés", interactive=False)
        essai_tri = gr.Textbox(label="Tri du message (il peut se tromper)", lines=3, interactive=False)

    with gr.Tab("Client"):
        message = gr.Textbox(label="Votre message", lines=4, max_length=1000)
        bouton_envoyer = gr.Button("Envoyer", variant="primary")
        reponses = gr.Textbox(label="Vos demandes", lines=8, interactive=False)

    with gr.Tab("Conseiller"):
        with gr.Group() as connexion:
            identifiant = gr.Textbox(label="Identifiant")
            mot_de_passe = gr.Textbox(label="Mot de passe", type="password")
            bouton_connexion = gr.Button("Se connecter", variant="primary")
            gr.Markdown(
                "Comptes de démonstration : **C1** à **C5** (conseiller), **D1** (direction). "
                "Mot de passe : **1234**."
            )
        with gr.Column(visible=False) as espace:
            qui = gr.Markdown()
            bouton_sortir = gr.Button("Se déconnecter", size="sm")
            with gr.Tab("Demandes des clients"):
                liste = gr.Dropdown(label="Demande à traiter", choices=[], interactive=True)
                recu = gr.Textbox(label="Message du client", interactive=False)
                analyse = gr.Textbox(label="Tri du message (il peut se tromper)", lines=3, interactive=False)
                bouton_brouillon = gr.Button("Préparer un brouillon", variant="primary")
                texte = gr.Textbox(label="Réponse (à relire et corriger)", lines=8, interactive=True)
                sources = gr.Textbox(label="Sources", interactive=False)
                bouton_valider = gr.Button("Valider et envoyer au client")
            with gr.Tab("Assistant interne"):
                gr.Markdown("Réponses avec les droits de votre compte. Elles ne sont pas envoyées aux clients.")
                question = gr.Textbox(label="Votre question", lines=3, max_length=1000)
                bouton_demander = gr.Button("Demander", variant="primary")
                reponse = gr.Textbox(label="Réponse", lines=8, interactive=False)
                sources_internes = gr.Textbox(label="Sources", interactive=False)

    gr.Markdown(
        "Le modèle peut se tromper : le conseiller valide chaque réponse. "
        "[Code et explications sur GitHub](https://github.com/Azilbelaid/rag-assistant)"
    )

    bouton_essai.click(essayer, essai, [essai_tri, essai_texte, essai_sources])

    # Après un changement de liste, on affiche la demande sélectionnée.
    afficher = (analyser, [liste, demandes, compte], [recu, analyse, texte, sources])
    bouton_envoyer.click(envoyer, [message, demandes], [demandes, message, reponses, liste]).success(*afficher)
    bouton_connexion.click(
        connecter,
        [identifiant, mot_de_passe, demandes],
        [compte, connexion, espace, qui, mot_de_passe, liste],
    ).success(*afficher)
    bouton_sortir.click(
        deconnecter, None, [compte, connexion, espace, qui, texte, reponse, sources_internes]
    )
    liste.input(*afficher)
    bouton_brouillon.click(brouillon, [liste, demandes, compte], [texte, sources])
    bouton_valider.click(
        valider, [liste, texte, demandes, compte], [demandes, liste, reponses, texte]
    ).success(*afficher)
    bouton_demander.click(interroger, [question, compte], [reponse, sources_internes])

if __name__ == "__main__":
    demo.launch(theme=gr.themes.Soft(primary_hue="rose"))
