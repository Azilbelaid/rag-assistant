"""
Écran des employés, protégé par un compte.

Deux onglets :
  - les demandes des clients : préparer un brouillon, le corriger, le valider.
    Ce brouillon est toujours rédigé avec les droits "client" ;
  - l'assistant interne : poser ses propres questions, avec les droits de son
    compte. Ces réponses ne sont jamais envoyées à un client.

Créer un compte : python code/comptes.py identifiant conseiller
À lancer depuis le dossier du projet :
    streamlit run code/app_conseiller.py --server.address localhost --server.port 8502
"""

import importlib

import streamlit as st
import yaml

import cache
import comptes
import demandes
from tri import Tri

# Droits des brouillons envoyés aux clients, quel que soit l'employé.
ROLE_CLIENT = "client"


def lire_config() -> dict:
    with open("config.yaml", encoding="utf-8") as f:
        return yaml.safe_load(f)


@st.cache_resource(show_spinner="Chargement du tri (une seule fois)...")
def tri():
    return Tri(lire_config()["tri"])


@st.cache_resource(show_spinner="Chargement du modèle (une seule fois)...")
def assistant():
    return importlib.import_module("10_repondre").Assistant(lire_config())


def rediger(question: str, role: str) -> tuple[str, list[dict]]:
    connu = cache.chercher(question, role)
    if connu:
        return connu
    brouillon, sources = assistant().repondre(question, role)
    cache.enregistrer(question, role, brouillon, sources)
    return brouillon, sources


def connexion() -> None:
    with st.form("connexion"):
        identifiant = st.text_input("Identifiant")
        mot_de_passe = st.text_input("Mot de passe", type="password")
        envoye = st.form_submit_button("Se connecter", type="primary")
    if envoye:
        role = comptes.verifier(identifiant, mot_de_passe)
        if role:
            st.session_state.compte = (identifiant, role)
            st.rerun()
        if comptes.bloque(identifiant):
            st.error("Trop d'essais. Attendez une minute.")
        else:
            st.error("Identifiant ou mot de passe incorrect.")
    if not comptes.lire():
        st.info("Aucun compte. Créez-en un dans un terminal : python code/comptes.py identifiant conseiller")


def onglet_demandes() -> None:
    toutes = demandes.lire()
    en_attente = [d for d in toutes if not d["reponse"]]
    st.write(f"{len(en_attente)} demande(s) en attente, {len(toutes) - len(en_attente)} traitée(s).")
    st.button("Actualiser")
    if not en_attente:
        return

    choisie = st.selectbox(
        "Demande à traiter",
        en_attente,
        format_func=lambda d: f"{d['date']} - {d['message'][:80]}",
    )
    with st.container(border=True):
        st.caption("Message du client")
        # st.text : le message d'un client est affiché tel quel, jamais interprété.
        st.text(choisie["message"])
        # Tri du message (modèles du projet tri-tickets).
        analyse = tri().analyser(choisie["message"])
        gauche, droite = st.columns(2)
        gauche.metric("Catégorie", analyse["categorie"])
        gauche.caption(f"Confiance : {analyse['confiance_categorie']:.0%}")
        droite.metric("Humeur du client", analyse["humeur"])
        droite.caption(f"Confiance : {analyse['confiance_humeur']:.0%}")
        st.caption(f"Service concerné : {analyse['service']}. Le tri peut se tromper.")

    cle = f"texte_{choisie['id']}"
    if st.button("Préparer un brouillon", type="primary"):
        with st.spinner("Rédaction..."):
            brouillon, sources = rediger(choisie["message"], ROLE_CLIENT)
        st.session_state[cle] = brouillon
        st.session_state[f"sources_{choisie['id']}"] = [s["titre"] for s in sources]

    texte = st.text_area("Réponse (à relire et corriger)", key=cle, height=200)
    for titre in st.session_state.get(f"sources_{choisie['id']}", []):
        st.caption(f"Source : {titre}")

    if st.button("Valider et envoyer au client", disabled=not texte.strip()):
        demandes.repondre(choisie["id"], texte.strip())
        st.rerun()


def onglet_assistant(role: str) -> None:
    st.caption(f"Réponses avec les droits « {role} ». Elles ne sont pas envoyées aux clients.")
    echanges = st.session_state.setdefault("echanges", [])
    with st.form("question_interne", clear_on_submit=True, border=False):
        question = st.text_area("Votre question", max_chars=1000)
        envoye = st.form_submit_button("Demander", type="primary")
    if envoye and question.strip():
        with st.spinner("Rédaction..."):
            reponse, sources = rediger(question.strip(), role)
        echanges.append((question.strip(), reponse, [s["titre"] for s in sources]))

    for question, reponse, titres in reversed(echanges):
        with st.chat_message("user"):
            st.text(question)
        with st.chat_message("assistant"):
            st.text(reponse)
            for titre in titres:
                st.caption(f"Source : {titre}")


st.set_page_config(page_title="BilouTel - Conseiller", layout="centered")
st.title("Espace conseiller")

if "compte" not in st.session_state:
    connexion()
    st.stop()

identifiant, role = st.session_state.compte
st.caption(f"Connecté : {identifiant} ({role})")
if st.button("Se déconnecter"):
    st.session_state.clear()
    st.rerun()

demandes_clients, assistant_interne = st.tabs(["Demandes des clients", "Assistant interne"])
with demandes_clients:
    onglet_demandes()
with assistant_interne:
    onglet_assistant(role)
