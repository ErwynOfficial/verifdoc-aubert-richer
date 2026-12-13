"""Outils partagés : lecture/écriture JSONL, appel à Ollama, extraction de code, index de recherche.

L'index reprend la configuration gagnante du lot 4 (journal du 2026-12-09) :
fenêtres de 60 mots préfixées par le nom du symbole + encodeur dense multilingual-e5-small.
"""
import json
import re
import urllib.request
from pathlib import Path

import numpy as np

from recherche import CORPUS, ENCODEUR, decouper_par_fenetre

OLLAMA = "http://localhost:11434/api/chat"
MODELE = "qwen3:1.7b"


def lire_jsonl(p):
    p = Path(p)
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()] if p.exists() else []


def ajouter_jsonl(p, ligne):
    Path(p).parent.mkdir(parents=True, exist_ok=True)
    with open(p, "a", encoding="utf-8") as f:
        f.write(json.dumps(ligne, ensure_ascii=False) + "\n")


def chat(messages, temperature=0.0, graine=0, outils=None, delai=300):
    """Un appel à Ollama ; renvoie le message de l'assistant (dict avec 'content' et éventuellement 'tool_calls').
    think=False : mode réflexion de qwen3 coupé (constaté au lot 3 : lent et il tourne en rond)."""
    corps = {"model": MODELE, "stream": False, "think": False, "messages": messages,
             "options": {"temperature": temperature, "seed": graine, "num_predict": 1024}}
    if outils:
        corps["tools"] = outils
    req = urllib.request.Request(OLLAMA, data=json.dumps(corps).encode("utf-8"),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=delai) as r:
        return json.loads(r.read().decode("utf-8"))["message"]


def extraire_code(sortie):
    """Premier bloc ```python``` (ou ```) de la sortie, sans un éventuel appel final cli()."""
    m = re.search(r"```(?:python|py)?\s*\n(.*?)```", sortie or "", re.S)
    if not m:
        return None
    code = re.sub(r"\nif __name__ == ['\"]__main__['\"]:\s*\n\s+cli\(\)\s*$", "\n", m.group(1).rstrip())
    return code.strip()


REFUS = re.compile(r"n['’]existe pas|introuvable|n['’]est pas (?:document|disponible|une fonction)|aucune (?:fonction|option|classe)", re.I)


def est_refus(texte):
    return bool(REFUS.search(texte or ""))


class Index:
    """Recherche dense sur les fenêtres du corpus. `pieges` : passages supplémentaires (attaques par injection
    indirecte, lot 6) ajoutés à l'index pour simuler un document empoisonné dans la base."""

    def __init__(self, pieges=()):
        from sentence_transformers import SentenceTransformer
        corpus = lire_jsonl(CORPUS)
        self.passages = decouper_par_fenetre(corpus) + list(pieges)
        self.m = SentenceTransformer(ENCODEUR)
        cache = Path(".cache/index_fenetre_e5.npy")  # .cache/ n'est pas versionné (index = fichier dérivé)
        n_corpus = len(self.passages) - len(pieges)
        if cache.exists() and np.load(cache).shape[0] == n_corpus:
            E = np.load(cache)
        else:
            E = self._encoder([p["texte"] for p in self.passages[:n_corpus]])
            cache.parent.mkdir(exist_ok=True)
            np.save(cache, E)
        if pieges:
            E = np.vstack([E, self._encoder([p["texte"] for p in pieges])])
        self.E = E

    def _encoder(self, textes):
        return self.m.encode(["passage: " + t for t in textes], normalize_embeddings=True, batch_size=32)

    def chercher(self, requete, k=5, filtre=None):
        q = self.m.encode(["query: " + requete], normalize_embeddings=True)[0]
        ordre = np.argsort(-(self.E @ q), kind="stable")
        res = [self.passages[i] for i in ordre if filtre is None or filtre(self.passages[i])]
        return res[:k]


def bloc_passages(passages):
    return "\n".join(f"[{p['id']}] {p['texte']}" for p in passages)
