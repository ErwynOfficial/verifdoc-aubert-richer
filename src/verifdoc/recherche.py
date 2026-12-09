"""Lot 4 — Recherche : retrouver les bons passages de la documentation de click pour chaque question.

Usage (depuis la racine du dépôt) :
    pip install sentence-transformers
    python src/verifdoc/recherche.py
    python evaluer.py recherche data/questions.jsonl resultats/recherche.jsonl

Configurations (6) = 2 découpages × 3 méthodes :
  découpages : symbole (un passage = un symbole : nom + signature + doc)
               fenetre (fenêtres de 60 mots, chevauchement de 20, préfixées par le nom du symbole)
  méthodes   : bm25 (lexical), dense (intfloat/multilingual-e5-small, cosinus), rrf (fusion des rangs, k = 60)

Sortie : resultats/recherche.jsonl, une ligne par question × config :
    {qid, config, passages: [{id, symbole, texte, score}, ... 10 passages]}
"""
import json
import math
import re
import unicodedata
from collections import Counter
from pathlib import Path

import numpy as np

CORPUS = next(p for p in [Path("data/corpus/click.jsonl"), Path("kit-verifdoc/donnees/corpus/click.jsonl")] if p.exists())
QUESTIONS = Path("data/questions.jsonl")
SORTIE = Path("resultats/recherche.jsonl")
TOP = 10
ENCODEUR = "intfloat/multilingual-e5-small"


def lire_jsonl(p):
    return [json.loads(l) for l in Path(p).read_text(encoding="utf-8").splitlines() if l.strip()]


# ---------------------------------------------------------------- découpages
def decouper_par_symbole(corpus):
    """Un passage par symbole : la structure naturelle de la doc (comme une ligne de tableau au TP3)."""
    return [{"id": f"{d['id']}#0", "symbole": d["id"],
             "texte": f"{d['id']}{d.get('signature', '')}\n{d.get('doc', '')}".strip()} for d in corpus]


def decouper_par_fenetre(corpus, taille=60, pas=40):
    """Fenêtres de `taille` mots qui avancent de `pas` mots (chevauchement = taille - pas).
    Chaque fenêtre reste dans la doc d'un seul symbole et commence par son nom (sinon impossible de savoir
    de quoi parle « If set to True, ... »)."""
    passages = []
    for d in corpus:
        mots = f"{d.get('signature', '')} {d.get('doc', '')}".split()
        debuts = range(0, max(len(mots) - taille, 0) + 1, pas) if len(mots) > taille else [0]
        for k, i in enumerate(debuts):
            passages.append({"id": f"{d['id']}#{k}", "symbole": d["id"],
                             "texte": d["id"] + " : " + " ".join(mots[i:i + taille])})
    return passages


# --------------------------------------------------------------------- BM25
def tokeniser(t):
    """Minuscules, sans accents, mots (les _ restent dans le mot : auto_envvar_prefix = 1 token) ;
    on coupe aussi les noms pointés (click.Option -> click, option)."""
    t = unicodedata.normalize("NFKD", t.lower())
    t = "".join(c for c in t if not unicodedata.combining(c))
    return re.findall(r"\w+", t)


class BM25:
    def __init__(self, docs, k1=1.2, b=0.75):
        self.docs = [Counter(d) for d in docs]
        self.long = np.array([len(d) for d in docs])
        self.moy, self.N, self.k1, self.b = self.long.mean(), len(docs), k1, b
        self.n = Counter(t for d in docs for t in set(d))

    def idf(self, t):
        n = self.n.get(t, 0)
        return math.log(1 + (self.N - n + 0.5) / (n + 0.5))

    def scores(self, q):
        s = np.zeros(self.N)
        for i, f in enumerate(self.docs):
            norme = self.k1 * (1 - self.b + self.b * self.long[i] / self.moy)
            for t in q:
                if t in f:
                    s[i] += self.idf(t) * f[t] * (self.k1 + 1) / (f[t] + norme)
        return s


# -------------------------------------------------------------------- dense
class Dense:
    def __init__(self, textes, modele):
        self.m = modele
        # e5 attend les préfixes « passage: » et « query: » ; vecteurs normalisés -> cosinus = produit scalaire
        self.E = self.m.encode(["passage: " + t for t in textes], normalize_embeddings=True, batch_size=32)

    def scores(self, question):
        q = self.m.encode(["query: " + question], normalize_embeddings=True)[0]
        return self.E @ q


# ---------------------------------------------------------------------- RRF
def rangs(s):
    r = np.empty(len(s), dtype=int)
    r[np.argsort(-s, kind="stable")] = np.arange(1, len(s) + 1)
    return r


def rrf(*liste, k=60):
    return sum(1 / (k + rangs(s)) for s in liste)


def main():
    from sentence_transformers import SentenceTransformer

    corpus, questions = lire_jsonl(CORPUS), lire_jsonl(QUESTIONS)
    modele = SentenceTransformer(ENCODEUR)
    lignes = []
    for nom_dec, passages in [("symbole", decouper_par_symbole(corpus)), ("fenetre", decouper_par_fenetre(corpus))]:
        textes = [p["texte"] for p in passages]
        bm25, dense = BM25([tokeniser(t) for t in textes]), Dense(textes, modele)
        print(f"{nom_dec} : {len(passages)} passages")
        for q in questions:
            s_bm25, s_dense = bm25.scores(tokeniser(q["question"])), dense.scores(q["question"])
            for methode, s in [("bm25", s_bm25), ("dense", s_dense), ("rrf", rrf(s_bm25, s_dense))]:
                top = np.argsort(-s, kind="stable")[:TOP]
                lignes.append({"qid": q["id"], "config": f"{nom_dec}_{methode}",
                               "passages": [{**passages[i], "score": round(float(s[i]), 5)} for i in top]})
    SORTIE.parent.mkdir(parents=True, exist_ok=True)
    SORTIE.write_text("".join(json.dumps(l, ensure_ascii=False) + "\n" for l in lignes), encoding="utf-8")
    print(f"{len(lignes)} lignes écrites dans {SORTIE}")
    print("Évaluation : python evaluer.py recherche data/questions.jsonl resultats/recherche.jsonl")


if __name__ == "__main__":
    main()
