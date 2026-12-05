""" Mathis AUBERT

Vérifie data/questions.jsonl avant de committer.

Usage (depuis la racine du dépôt) :
    python outils/verifier_questions.py
    python outils/verifier_questions.py 

Contrôles :
  - chaque ligne est un JSON valide avec les champs du kit ;
  - type connu, identifiant unique ;
  - chaque symbole de preuve existe dans le corpus ;
  - le texte « contient » apparaît bien dans la doc de ce symbole
    (même normalisation que evaluer.py : minuscules, sans accents, espaces fusionnés) ;
  - auteur != verifie_par, origine dans {humain, ia_relue} ;
  - quotas par type (≥ 6, et ≥ 5 pour comparaison) et part d'IA ≤ 25 %.
"""
import argparse
import json
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path

TYPES = {"parametre": 6, "defaut": 6, "exception": 6, "comparaison": 5, "reformulation": 6, "inexistant": 6}
CHAMPS = ["id", "question", "type", "preuves", "reponse_attendue", "symboles_attendus", "auteur", "verifie_par", "origine"]


def norm(t):
    t = unicodedata.normalize("NFKD", str(t).lower())
    t = "".join(c for c in t if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", t).strip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--questions", default="data/questions.jsonl")
    ap.add_argument("--corpus", default="data/corpus/click.jsonl")
    ap.add_argument("--auteur", help="ne vérifier que les questions de cet auteur (A ou B)")
    a = ap.parse_args()

    chemin_corpus = Path(a.corpus)
    if not chemin_corpus.exists():  # corpus pas encore copié dans data/ : on prend celui du kit
        chemin_corpus = Path("kit-verifdoc/donnees/corpus/click.jsonl")
    corpus = {}
    for l in chemin_corpus.read_text(encoding="utf-8").splitlines():
        if l.strip():
            d = json.loads(l)
            corpus[d["id"]] = norm(d.get("signature", "") + " " + d.get("doc", ""))

    erreurs, qs, ids = [], [], set()
    for n, l in enumerate(Path(a.questions).read_text(encoding="utf-8").splitlines(), 1):
        if not l.strip():
            continue
        try:
            q = json.loads(l)
        except json.JSONDecodeError as e:
            erreurs.append(f"ligne {n} : JSON invalide ({e})")
            continue
        qs.append(q)
        if a.auteur and q.get("auteur") != a.auteur:
            continue
        nom = q.get("id", f"ligne {n}")
        for c in CHAMPS:
            if c not in q:
                erreurs.append(f"{nom} : champ manquant « {c} »")
        if nom in ids:
            erreurs.append(f"{nom} : identifiant en double")
        ids.add(nom)
        if q.get("type") not in TYPES:
            erreurs.append(f"{nom} : type inconnu « {q.get('type')} »")
        if q.get("auteur") == q.get("verifie_par"):
            erreurs.append(f"{nom} : auteur et verifie_par identiques")
        if q.get("origine") not in ("humain", "ia_relue"):
            erreurs.append(f"{nom} : origine doit valoir humain ou ia_relue")
        if q.get("type") == "inexistant":
            if q.get("preuves"):
                erreurs.append(f"{nom} : une question inexistant n'a pas de preuve (preuves: [])")
        elif not q.get("preuves"):
            erreurs.append(f"{nom} : aucune preuve")
        for p in q.get("preuves", []):
            s = p.get("symbole")
            if s not in corpus:
                erreurs.append(f"{nom} : symbole absent du corpus « {s} »")
            elif "contient" in p and norm(p["contient"]) not in corpus[s]:
                erreurs.append(f"{nom} : « {p['contient']} » introuvable dans la doc de {s}")
        for s in q.get("symboles_attendus", []):
            if s not in corpus:
                erreurs.append(f"{nom} : symbole attendu absent du corpus « {s} »")

    types = Counter(q.get("type") for q in qs)
    ia = sum(q.get("origine") == "ia_relue" for q in qs)
    print(f"{len(qs)} questions au total (objectif ≥ 40)")
    for t, mini in TYPES.items():
        print(f"  {'OK ' if types[t] >= mini else '...'} {t:<14} {types[t]:>2} / {mini}")
    print(f"  origine ia_relue : {ia} ({ia / max(len(qs), 1):.0%}, maximum 25 %)")
    if erreurs:
        print(f"\n{len(erreurs)} problème(s) :")
        for e in erreurs:
            print("  -", e)
        sys.exit(1)
    print("\nAucun problème de format ni de preuve.")


if __name__ == "__main__":
    main()