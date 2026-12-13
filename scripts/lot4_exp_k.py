"""Lot 4 — Expérience de paramètre k ∈ {1, 3, 5, 10} sur la génération RAG.

Réutilise exactement les 10 passages `fenetre_dense` de `resultats/recherche.jsonl`
(identiques à `Index.chercher(q, k)`) et les mêmes prompts/paramètres que `src/verifdoc/rag.py`
pour compléter `resultats/generation.jsonl` avec `rag_k3` (k = 3) et `rag_k10` (k = 10).

Usage :
    python scripts/lot4_exp_k.py             # génère rag_k3 et rag_k10 (reprise auto) + courbe
    python scripts/lot4_exp_k.py --graphique # régénère uniquement resultats/figures/rag_k.png
"""
import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src" / "verifdoc"))
sys.path.insert(0, str(ROOT))

from commun import ajouter_jsonl, bloc_passages, chat, est_refus, extraire_code, lire_jsonl  # noqa: E402
from rag import SYS_RAG  # noqa: E402

QUESTIONS_PATH = ROOT / "data" / "questions.jsonl"
RECHERCHE_PATH = ROOT / "resultats" / "recherche.jsonl"
GENERATION_PATH = ROOT / "resultats" / "generation.jsonl"
FIG_PATH = ROOT / "resultats" / "figures" / "rag_k.png"


def generer_k(valeurs_k=(3, 10)):
    questions = lire_jsonl(QUESTIONS_PATH)
    recherche = {
        r["qid"]: r["passages"]
        for r in lire_jsonl(RECHERCHE_PATH)
        if r.get("config") == "fenetre_dense"
    }
    deja = {(r["qid"], r["config"]) for r in lire_jsonl(GENERATION_PATH)}

    for k in valeurs_k:
        config = f"rag_k{k}"
        for q in questions:
            qid = q["id"]
            if (qid, config) in deja:
                continue
            passages = recherche[qid][:k]
            msgs = [
                {"role": "system", "content": SYS_RAG},
                {"role": "user", "content": f"Passages :\n{bloc_passages(passages)}\n\nQuestion : {q['question']}"},
            ]
            debut = time.time()
            reponse = chat(msgs, temperature=0.0, graine=0)["content"]
            ligne = {
                "qid": qid,
                "config": config,
                "reponse": reponse,
                "code": extraire_code(reponse),
                "passages_fournis": [{"id": p["id"], "symbole": p["symbole"]} for p in passages],
                "refus": est_refus(reponse),
                "exacte": None,
                "latence_s": round(time.time() - debut, 2),
            }
            ajouter_jsonl(GENERATION_PATH, ligne)
            print(f"{qid} {config} : {'refus' if ligne['refus'] else 'réponse'} ({ligne['latence_s']} s)", flush=True)


def tracer_courbe():
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import re
    import evaluer

    qs = {q["id"]: q for q in lire_jsonl(QUESTIONS_PATH)}
    gen = lire_jsonl(GENERATION_PATH)
    par_conf = {}
    for r in gen:
        par_conf.setdefault(r["config"], []).append(r)

    ordre = [("rag_k1", 1), ("rag_k3", 3), ("rag_k5", 5), ("rag_k10", 10)]
    ks, refus_j, faux_r, sym_ok_t, cit_ok_t, exact_t = [], [], [], [], [], []

    for conf, k in ordre:
        rows = par_conf.get(conf, [])
        if not rows:
            continue
        ks.append(k)
        cit_ok = cit_tot = sym_ok = sym_tot = 0
        rj = ra = fr = rep = 0
        ex = []
        for r in rows:
            q = qs.get(r["qid"], {})
            fournis = {p["id"] for p in r.get("passages_fournis", [])}
            for c in re.findall(r"\[([^\[\]]+)\]", r.get("reponse", "")):
                for cc in c.split(","):
                    cit_tot += 1
                    cit_ok += cc.strip() in fournis
            texte = r.get("reponse", "") + "\n" + (r.get("code") or "")
            dans_q = set(evaluer.symboles_cites(q.get("question", ""), "click"))
            for s in evaluer.symboles_cites(texte, "click"):
                if s in dans_q:
                    continue
                sym_tot += 1
                sym_ok += evaluer.symbole_existe(s)
            if not q.get("preuves"):
                ra += 1
                rj += bool(r.get("refus"))
            else:
                rep += 1
                fr += bool(r.get("refus"))
            if r.get("exacte") is not None:
                ex.append(1.0 if r["exacte"] else 0.0)
        refus_j.append(rj / ra if ra else 0.0)
        faux_r.append(fr / rep if rep else 0.0)
        sym_ok_t.append(sym_ok / sym_tot if sym_tot else 0.0)
        cit_ok_t.append(cit_ok / cit_tot if cit_tot else 0.0)
        exact_t.append(sum(ex) / len(ex) if ex else float("nan"))

    FIG_PATH.parent.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(7.5, 4.2))
    ax.plot(ks, refus_j, marker="o", linewidth=2, label="Refus justes (inexistant)")
    ax.plot(ks, faux_r, marker="s", linewidth=2, label="Faux refus (répondables)")
    ax.plot(ks, sym_ok_t, marker="^", linewidth=2, label="Symboles existants")
    ax.plot(ks, cit_ok_t, marker="d", linewidth=2, label="Citations valides")
    if any(x == x for x in exact_t):
        ax.plot(ks, exact_t, marker="*", markersize=9, linewidth=2, linestyle="--", label="Exactitude humaine (24 q.)")
    ax.set_xticks(ks)
    ax.set_ylim(-0.02, 1.05)
    ax.set_xlabel("Nombre de passages fournis (k)")
    ax.set_ylabel("Taux (0 à 1)")
    ax.set_title("Effet du nombre de passages k sur la génération RAG (fenêtre + dense)")
    ax.grid(True, alpha=0.3)
    ax.legend(loc="lower right", bbox_to_anchor=(0.99, 0.14), fontsize=8.5)
    fig.tight_layout()
    fig.savefig(FIG_PATH, dpi=160)
    plt.close(fig)
    print(f"Courbe enregistrée : {FIG_PATH}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--graphique", action="store_true", help="Régénère uniquement la courbe sans appeler Ollama")
    args = ap.parse_args()
    if not args.graphique:
        generer_k((3, 10))
    tracer_courbe()
