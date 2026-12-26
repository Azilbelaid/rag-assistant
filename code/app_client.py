"""
Écran du client : écrire un message et lire la réponse validée.

Cet écran ne connaît ni les brouillons, ni les documents, ni les rôles.

À lancer depuis le dossier du projet :
    streamlit run code/app_client.py --server.address localhost --server.port 8501
"""

import streamlit as st

import demandes

st.set_page_config(page_title="BilouTel - Assistance")
st.title("BilouTel : nous contacter")
st.write("Posez votre question : un conseiller vous répond.")
st.caption("Entreprise fictive, projet de démonstration.")

# Chaque visiteur ne voit que les demandes envoyées depuis son écran.
mes_demandes = st.session_state.setdefault("mes_demandes", [])

with st.form("nouvelle", clear_on_submit=True, border=False):
    message = st.text_area("Votre message", max_chars=1000, height=130)
    if st.form_submit_button("Envoyer", type="primary") and message.strip():
        mes_demandes.append(demandes.ajouter(message.strip()))


@st.fragment(run_every=5)
def suivi():
    for demande in reversed(demandes.lire()):
        if demande["id"] not in mes_demandes:
            continue
        with st.chat_message("user"):
            st.text(demande["message"])
        with st.chat_message("assistant"):
            if demande["reponse"]:
                st.text(demande["reponse"])
            else:
                st.caption("Un conseiller va vous répondre.")


suivi()
