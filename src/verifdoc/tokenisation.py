"""Lot 2 — Tokenisation : comparer les tokenizers de Qwen3 et SmolLM2 sur nos textes.

Usage (depuis la racine du dépôt) :
    pip install transformers matplotlib
    python src/verifdoc/tokenisation.py

Trois types de textes (consigne du sujet) :
  - doc_anglais  : la documentation de click (champ « doc » du corpus) ;
  - questions_fr : nos questions françaises (data/questions.jsonl) ;
  - code         : les exemples de code de la documentation (blocs après « :: ») + les signatures des symboles.

Sorties :
  resultats/tokenisation.json            mesures brutes + découpages d'exemples
  resultats/tableaux/tokenisation.md     tableau pour le rapport
  resultats/figures/tokenisation.png     tokens par mot, par tokenizer et par type de texte
"""
import json
import re
import statistics
from pathlib import Path

from transformers import AutoTokenizer

TOKENIZERS = {"Qwen3": "Qwen/Qwen3-1.7B", "SmolLM2": "HuggingFaceTB/SmolLM2-135M"}
CORPUS = next(p for p in [Path("data/corpus/click.jsonl"), Path("kit-verifdoc/donnees/corpus/click.jsonl")] if p.exists())
QUESTIONS = Path("data/questions.jsonl")
EXEMPLES = [  # découpages à commenter dans le rapport
    "auto_envvar_prefix",
    "Comment récupérer toutes les valeurs d'une option répétée ?",
    "@click.option('--count', default=1, show_default=True)",
    "click.IntRange(0, 10, clamp=True)",
    "Défaut : la valeur n'est pas affichée dans l'aide.",
]


def lire_jsonl(p):
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]


def blocs_de_code(doc):
    """Extrait les blocs indentés qui suivent une ligne terminée par « :: » (exemples reStructuredText)."""
    blocs, courant, dans_bloc = [], [], False
    for ligne in doc.splitlines():
        if ligne.rstrip().endswith("::"):
            dans_bloc, courant = True, []
            continue
        if dans_bloc:
            if ligne.strip() == "" or ligne.startswith((" ", "\t")):
                courant.append(ligne)
            else:
                dans_bloc = False
                if "".join(courant).strip():
                    blocs.append("\n".join(courant).strip("\n"))
    if dans_bloc and "".join(courant).strip():
        blocs.append("\n".join(courant).strip("\n"))
    return blocs


def textes():
    corpus = lire_jsonl(CORPUS)
    doc = [d["doc"] for d in corpus if d.get("doc")]
    code = [b for d in corpus for b in blocs_de_code(d.get("doc", ""))]
    # + les signatures Python des symboles, écrites comme une ligne de code : def option(*param_decls, ...)
    code += [f"def {d['id'].split('.')[-1]}{d['signature']}" for d in corpus if d.get("signature", "").startswith("(")]
    questions = [q["question"] for q in lire_jsonl(QUESTIONS)] if QUESTIONS.exists() else []
    return {"doc_anglais": doc, "questions_fr": questions, "code": code}


def mesurer(tok, morceaux):
    n_tok = sum(len(tok.encode(t, add_special_tokens=False)) for t in morceaux)
    n_mots = sum(len(re.findall(r"\S+", t)) for t in morceaux)
    n_car = sum(len(t) for t in morceaux)
    return {"textes": len(morceaux), "tokens": n_tok, "mots": n_mots, "caracteres": n_car,
            "tokens_par_mot": round(n_tok / n_mots, 3), "caracteres_par_token": round(n_car / n_tok, 3)}


def main():
    T = textes()
    resultats = {"corpus": str(CORPUS), "mesures": {}, "exemples": {}, "cout_prompt_rag": {}}
    for nom, ref in TOKENIZERS.items():
        tok = AutoTokenizer.from_pretrained(ref)
        resultats["mesures"][nom] = {"modele": ref, "vocabulaire": len(tok)}
        for categorie, morceaux in T.items():
            if morceaux:
                resultats["mesures"][nom][categorie] = mesurer(tok, morceaux)
        resultats["exemples"][nom] = {e: tok.convert_ids_to_tokens(tok.encode(e, add_special_tokens=False)) for e in EXEMPLES}
        # Coût d'un prompt RAG : consignes (~60 mots) + 5 passages de taille médiane + une question médiane.
        long_doc = [len(tok.encode(t, add_special_tokens=False)) for t in T["doc_anglais"]]
        long_q = [len(tok.encode(t, add_special_tokens=False)) for t in T["questions_fr"]] or [0]
        consignes = len(tok.encode("Tu es un assistant qui répond sur la bibliothèque click. Réponds uniquement à partir "
                                   "des passages ci-dessous, cite-les entre crochets, et réponds « cette fonction "
                                   "n'existe pas » si la documentation ne contient pas ce qui est demandé.",
                                   add_special_tokens=False))
        resultats["cout_prompt_rag"][nom] = {
            "consignes": consignes, "passage_median": statistics.median(long_doc), "passage_max": max(long_doc),
            "question_mediane": statistics.median(long_q),
            "prompt_5_passages_median": consignes + 5 * statistics.median(long_doc) + statistics.median(long_q),
            "corpus_entier": sum(long_doc)}

    Path("resultats/tokenisation.json").write_text(json.dumps(resultats, ensure_ascii=False, indent=2), encoding="utf-8")

    # Tableau Markdown
    lignes = ["| Tokenizer | Type de texte | Textes | Mots | Tokens | Tokens/mot | Caractères/token |",
              "|---|---|---|---|---|---|---|"]
    for nom in TOKENIZERS:
        for cat in T:
            m = resultats["mesures"][nom].get(cat)
            if m:
                lignes.append(f"| {nom} | {cat} | {m['textes']} | {m['mots']} | {m['tokens']} | {m['tokens_par_mot']} | {m['caracteres_par_token']} |")
    lignes += ["", "| Tokenizer | Vocabulaire | Passage médian | Prompt RAG (5 passages) | Corpus entier |", "|---|---|---|---|---|"]
    for nom in TOKENIZERS:
        c = resultats["cout_prompt_rag"][nom]
        lignes.append(f"| {nom} | {resultats['mesures'][nom]['vocabulaire']} | {c['passage_median']} | {c['prompt_5_passages_median']} | {c['corpus_entier']} |")
    lignes += ["", "Découpages d'exemples :", ""]
    for e in EXEMPLES:
        lignes.append(f"- `{e}`")
        for nom in TOKENIZERS:
            toks = resultats["exemples"][nom][e]
            lignes.append(f"  - {nom} ({len(toks)}) : " + " | ".join(t.replace("|", "\\|") for t in toks))
    Path("resultats/tableaux/tokenisation.md").write_text("\n".join(lignes) + "\n", encoding="utf-8")

    # Figure
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        cats = [c for c in T if T[c]]
        x = range(len(cats))
        fig, ax = plt.subplots(figsize=(6, 3.5))
        for i, nom in enumerate(TOKENIZERS):
            ax.bar([v + i * 0.38 for v in x], [resultats["mesures"][nom][c]["tokens_par_mot"] for c in cats], 0.38, label=nom)
        ax.set_xticks([v + 0.19 for v in x], cats)
        ax.set_ylabel("tokens par mot")
        ax.set_title("Coût de tokenisation selon le type de texte (click)")
        ax.legend()
        fig.tight_layout()
        fig.savefig("resultats/figures/tokenisation.png", dpi=150)
    except ImportError:
        print("matplotlib absent : pas de figure (pip install matplotlib)")

    print(Path("resultats/tableaux/tokenisation.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
