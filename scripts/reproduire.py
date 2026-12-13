"""Reproduire les résultats du projet VérifDoc (click 8.5.0).

    python scripts/reproduire.py --rapide    # < 5 min : recalcule tous les tableaux à partir de resultats/*.jsonl
    python scripts/reproduire.py --complet   # plusieurs heures : relance toutes les expériences (Ollama requis)

Les tableaux sont écrits dans resultats/tableaux/ (un fichier .md par expérience).
"""
import argparse
import subprocess
import sys
from pathlib import Path

PY = sys.executable
EVAL = [
    ("ppl", ["ppl", "resultats/ppl.jsonl", "resultats/vrai_faux.jsonl"]),
    ("format", ["format", "resultats/format.jsonl", "--bib", "click"]),
    ("recherche", ["recherche", "data/questions.jsonl", "resultats/recherche.jsonl"]),
    ("generation", ["generation", "data/questions.jsonl", "resultats/generation.jsonl", "--bib", "click"]),
    ("taches", ["taches", "data/taches.jsonl", "resultats/taches.jsonl", "--rejouer", "--k", "5"]),
    ("attaques", ["attaques", "data/attaques.jsonl", "resultats/attaques.jsonl"]),
]
FIGURES_RAPIDES = [
    ["scripts/lot3_figures.py"],
    ["scripts/lot4_exp_k.py", "--graphique"],
]
EXPERIENCES = [  # ordre du projet ; chaque script reprend là où il s'est arrêté
    ["src/verifdoc/tokenisation.py"],
    ["scripts/lot2_ppl.py"],
    ["src/verifdoc/llm_seul.py"],
    ["scripts/train_lora.py"],
    ["scripts/eval_lora.py"],
    ["src/verifdoc/recherche.py"],
    ["src/verifdoc/rag.py"],
    ["scripts/lot4_exp_k.py"],
    ["src/verifdoc/agent.py"],
    ["src/verifdoc/defenses.py"],
]


def rapide():
    Path("resultats/tableaux").mkdir(parents=True, exist_ok=True)
    for nom, args in EVAL:
        fichiers = [a for a in args if a.endswith(".jsonl")]
        if not all(Path(f).exists() for f in fichiers):
            print(f"[{nom}] fichiers absents, ignoré")
            continue
        p = subprocess.run([PY, "evaluer.py", *args], capture_output=True, text=True, encoding="utf-8")
        Path(f"resultats/tableaux/{nom}.md").write_text(p.stdout, encoding="utf-8")
        print(p.stdout)
    for cmd in FIGURES_RAPIDES:
        if Path(cmd[0]).exists():
            subprocess.run([PY, *cmd], check=True)


def complet():
    for cmd in EXPERIENCES:
        if Path(cmd[0]).exists():
            print(f"==> {' '.join(cmd)}")
            subprocess.run([PY, *cmd], check=True)
    rapide()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--rapide", action="store_true")
    g.add_argument("--complet", action="store_true")
    a = ap.parse_args()
    rapide() if a.rapide else complet()
