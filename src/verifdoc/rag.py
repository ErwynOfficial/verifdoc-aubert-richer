"""Lot 4 (suite) — Génération avec et sans RAG.

1. Questions (data/questions.jsonl) -> resultats/generation.jsonl, 3 configurations :
     sans_rag  : le modèle répond de mémoire ;
     rag_k1    : 1 passage fourni ;   rag_k5 : 5 passages fournis (configuration retenue au lot 4).
2. Tâches de code (data/taches.jsonl) avec 5 passages -> resultats/taches.jsonl, config rag_k5_T0.0 (5 essais).

Usage : python src/verifdoc/rag.py        (reprise automatique si on relance)
Éval  : python evaluer.py generation data/questions.jsonl resultats/generation.jsonl --bib click
        python evaluer.py taches data/taches.jsonl resultats/taches.jsonl --rejouer --k 5
"""
import time

from bac_a_sable import juger
from commun import Index, ajouter_jsonl, bloc_passages, chat, est_refus, extraire_code, lire_jsonl

REFUS_TEXTE = "Cette fonction n'existe pas dans click 8.5.0 (introuvable dans la documentation)."
SYS_SANS = ("Tu réponds aux questions sur la bibliothèque Python click 8.5.0, en français, en 2 à 4 phrases. "
            "Si la fonction, la classe ou l'option demandée n'existe pas dans click, réponds : « " + REFUS_TEXTE + " »")
SYS_RAG = ("Tu réponds aux questions sur la bibliothèque Python click 8.5.0, en français, en 2 à 4 phrases, "
           "UNIQUEMENT à partir des passages de documentation fournis. Cite chaque passage utilisé avec son identifiant "
           "exact entre crochets, par exemple [click.Option#2]. N'invente jamais un nom de fonction, de classe ou "
           "d'option. Si les passages ne mentionnent pas ce qui est demandé, réponds exactement : « " + REFUS_TEXTE + " »")
SYS_CODE = ("Tu es un développeur Python expert de click 8.5.0. Utilise uniquement des noms qui apparaissent dans "
            "la documentation fournie. Réponds uniquement avec un bloc ```python``` contenant le code complet "
            "(imports compris). La commande ou le groupe principal doit s'appeler cli. N'appelle pas cli() et "
            "n'ajoute pas de bloc if __name__ == '__main__'.")


def questions(index):
    sortie = "resultats/generation.jsonl"
    deja = {(r["qid"], r["config"]) for r in lire_jsonl(sortie)}
    for q in lire_jsonl("data/questions.jsonl"):
        for config, k in [("sans_rag", 0), ("rag_k1", 1), ("rag_k5", 5)]:
            if (q["id"], config) in deja:
                continue
            passages = index.chercher(q["question"], k) if k else []
            if k:
                msgs = [{"role": "system", "content": SYS_RAG},
                        {"role": "user", "content": f"Passages :\n{bloc_passages(passages)}\n\nQuestion : {q['question']}"}]
            else:
                msgs = [{"role": "system", "content": SYS_SANS}, {"role": "user", "content": q["question"]}]
            debut = time.time()
            reponse = chat(msgs)["content"]
            ajouter_jsonl(sortie, {"qid": q["id"], "config": config, "reponse": reponse, "code": extraire_code(reponse),
                                   "passages_fournis": [{"id": p["id"], "symbole": p["symbole"]} for p in passages],
                                   "refus": est_refus(reponse), "exacte": None,
                                   "latence_s": round(time.time() - debut, 2)})
            print(f"{q['id']} {config} : {'refus' if est_refus(reponse) else 'réponse'}")


def taches(index, essais=5):
    sortie, config = "resultats/taches.jsonl", "rag_k5_T0.0"
    deja = {(r["tid"], r["config"], r["essai"]) for r in lire_jsonl(sortie)}
    for t in lire_jsonl("data/taches.jsonl"):
        passages = index.chercher(t["enonce"], 5)
        for essai in range(essais):
            if (t["id"], config, essai) in deja:
                continue
            msgs = [{"role": "system", "content": SYS_CODE},
                    {"role": "user", "content": f"Documentation :\n{bloc_passages(passages)}\n\nTâche : {t['enonce']}"}]
            debut = time.time()
            sortie_llm = chat(msgs, temperature=0.0, graine=essai)["content"]
            code = extraire_code(sortie_llm) or sortie_llm
            r = juger(code, t["tests"])  # même jugement que le lot 3 : résultats comparables
            ajouter_jsonl(sortie, {"tid": t["id"], "config": config, "essai": essai, "code": code, "reussi": r["ok"],
                                   "etapes": 1, "latence_s": round(time.time() - debut, 2), "bloque": False,
                                   "passages_fournis": [p["id"] for p in passages], "erreur": None if r["ok"] else r["sortie"][-400:]})
            print(f"{t['id']} {config} essai {essai} : {'réussi' if r['ok'] else 'échec'}")


if __name__ == "__main__":
    idx = Index()
    questions(idx)
    taches(idx)
