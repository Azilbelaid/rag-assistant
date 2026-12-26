"""
Modèle de langage compressé (GGUF), lancé avec llama.cpp.

llama-server tourne sur ce PC seulement (127.0.0.1). Aucune donnée ne sort.
S'il répond déjà, il est réutilisé ; sinon il est lancé, puis arrêté à la fin
du programme.
"""

import atexit
import json
import subprocess
import time
import urllib.request
from pathlib import Path


class ServeurLLM:
    def __init__(self, reglages: dict):
        self.url = f"http://127.0.0.1:{reglages['port']}"
        self.maximum = reglages["longueur_max"]
        modele = Path(reglages["modele"]).resolve()
        if self.modele_charge() is None:
            self.lancer(Path(reglages["serveur"]).resolve(), modele, reglages["port"])
        if Path(self.modele_charge()).name != modele.name:
            raise RuntimeError(f"Un autre modèle tourne déjà sur {self.url} : fermez llama-server.")

    def modele_charge(self) -> str | None:
        """Fichier du modèle servi, ou None si rien ne répond (ou pas encore)."""
        try:
            with urllib.request.urlopen(self.url + "/props", timeout=5) as reponse:
                return json.load(reponse)["model_path"]
        except OSError:
            return None

    def lancer(self, serveur: Path, modele: Path, port: int) -> None:
        processus = subprocess.Popen(
            [str(serveur), "-m", str(modele), "--host", "127.0.0.1", "--port", str(port),
             "-c", "4096", "--jinja"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        atexit.register(processus.terminate)
        for _ in range(180):
            if processus.poll() is not None:
                raise RuntimeError(f"llama-server s'est arrêté (code {processus.returncode})")
            if self.modele_charge():
                return
            time.sleep(2)
        raise RuntimeError("llama-server ne répond pas")

    def rediger(self, consignes: str, message: str, progressif: bool = False) -> str:
        corps = {
            "messages": [{"role": "system", "content": consignes}, {"role": "user", "content": message}],
            "max_tokens": self.maximum,
            # temperature 0 : la même question donne la même réponse.
            "temperature": 0,
            "chat_template_kwargs": {"enable_thinking": False},
            "stream": progressif,
        }
        demande = urllib.request.Request(
            self.url + "/v1/chat/completions",
            json.dumps(corps).encode(),
            {"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(demande, timeout=600) as reponse:
            if not progressif:
                return json.load(reponse)["choices"][0]["message"]["content"].strip()
            morceaux = []
            for ligne in reponse:
                if not ligne.startswith(b"data: ") or ligne.strip() == b"data: [DONE]":
                    continue
                choix = json.loads(ligne[6:])["choices"]
                morceau = choix[0]["delta"].get("content") if choix else None
                if morceau:
                    print(morceau, end="", flush=True)
                    morceaux.append(morceau)
            print()
            return "".join(morceaux).strip()
