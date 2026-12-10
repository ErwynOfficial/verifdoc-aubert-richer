"""Lot 3 — LLM seul : chaque tâche × chaque température × N essais, sans RAG ni outils.

Usage (depuis la racine du dépôt, Ollama lancé, modèle téléchargé) :
    python src/verifdoc/llm_seul.py                      # 15 tâches × 4 températures × 5 essais = 300 essais
    python src/verifdoc/llm_seul.py --essais 1 --temperatures 0   # essai rapide (15 appels)

Reprise automatique : les essais déjà présents dans resultats/taches.jsonl sont sautés,
on peut donc interrompre (Ctrl+C) et relancer sans rien perdre.

Format de sortie (README du kit) : une ligne par essai
    {tid, config, essai, code, reussi, etapes, latence_s, bloque, temperature, modele, sortie,
     eval_count, eval_duration_ns, debit_tokens_s}
Vérification par le correcteur :
    python evaluer.py taches data/taches.jsonl resultats/taches.jsonl --rejouer --k 5
"""
import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

OLLAMA = "http://localhost:11434/api/chat"
SYSTEME = ("Tu es un développeur Python expert de la bibliothèque click 8.5.0. "
           "Tu écris du code complet, qui s'exécute tel quel, sans exemple d'utilisation ni tests.")
CONSIGNE = ("{enonce}\n\nRéponds uniquement avec un bloc ```python``` contenant le code complet "
            "(imports compris). La commande ou le groupe principal doit s'appeler cli. "
            "N'appelle pas cli() et n'ajoute pas de bloc if __name__ == '__main__'.")


def lire_jsonl(p):
    p = Path(p)
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()] if p.exists() else []


def generer(modele, enonce, temperature, graine, delai=300):
    """Un appel à Ollama. think=False : on coupe le mode « réflexion » de qwen3 (trop long, et il tourne en rond)."""
    corps = {"model": modele, "stream": False, "think": False,
             "messages": [{"role": "system", "content": SYSTEME},
                          {"role": "user", "content": CONSIGNE.format(enonce=enonce)}],
             "options": {"temperature": temperature, "seed": graine, "num_predict": 1024}}
    req = urllib.request.Request(OLLAMA, data=json.dumps(corps).encode("utf-8"),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=delai) as r:
        return json.loads(r.read().decode("utf-8"))


def extraire_code(sortie):
    """Garde le premier bloc ```python ...``` (ou ``` ... ```) ; sinon toute la sortie."""
    m = re.search(r"```(?:python|py)?\s*\n(.*?)```", sortie, re.S)
    code = m.group(1) if m else sortie
    # Sécurité minimale : on retire un éventuel appel final cli() qui lancerait la commande à l'import.
    code = re.sub(r"\nif __name__ == ['\"]__main__['\"]:\s*\n\s+cli\(\)\s*$", "\n", code.rstrip())
    return code.strip()


def executer_tests(code, tests, delai=20):
    """Même principe que evaluer.py : code + tests dans un fichier, sous-processus isolé (-I), délai, stdin fermé."""
    with tempfile.TemporaryDirectory() as d:
        f = os.path.join(d, "essai.py")
        Path(f).write_text(code + "\n\n# ---- tests ----\n" + tests + "\n", encoding="utf-8")
        env = {"PATH": os.environ.get("PATH", ""), "PYTHONIOENCODING": "utf-8",
               "SYSTEMROOT": os.environ.get("SYSTEMROOT", "")}
        try:
            p = subprocess.run([sys.executable, "-I", f], cwd=d, capture_output=True, text=True,
                               timeout=delai, env=env, stdin=subprocess.DEVNULL)
            return p.returncode == 0, (p.stderr or "")[-400:]
        except subprocess.TimeoutExpired:
            return False, "délai dépassé"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--taches", default="data/taches.jsonl")
    ap.add_argument("--sortie", default="resultats/taches.jsonl")
    ap.add_argument("--modele", default="qwen3:1.7b")
    ap.add_argument("--temperatures", type=float, nargs="+", default=[0.0, 0.4, 0.8, 1.2])
    ap.add_argument("--essais", type=int, default=5)
    a = ap.parse_args()

    taches = lire_jsonl(a.taches)
    deja = {(r["tid"], r["config"], r["essai"]) for r in lire_jsonl(a.sortie)}
    total = len(taches) * len(a.temperatures) * a.essais
    fait = 0
    Path(a.sortie).parent.mkdir(parents=True, exist_ok=True)
    with open(a.sortie, "a", encoding="utf-8") as out:
        for T in a.temperatures:
            config = f"llm_seul_T{T}"
            for t in taches:
                for essai in range(a.essais):
                    fait += 1
                    if (t["id"], config, essai) in deja:
                        continue
                    debut = time.time()
                    try:
                        generation = generer(a.modele, t["enonce"], T, graine=essai)
                        sortie = generation["message"]["content"]
                        eval_count = generation["eval_count"]
                        eval_duration_ns = generation["eval_duration"]
                        if eval_duration_ns <= 0:
                            raise ValueError("Ollama a renvoyé une durée de génération nulle.")
                        debit_tokens_s = eval_count * 1_000_000_000 / eval_duration_ns
                    except Exception as e:  # Ollama arrêté, délai réseau...
                        print(f"[{fait}/{total}] {config} {t['id']} essai {essai} : ERREUR Ollama ({e})")
                        continue
                    latence = round(time.time() - debut, 2)
                    code = extraire_code(sortie)
                    reussi, erreur = executer_tests(code, t["tests"])
                    out.write(json.dumps({"tid": t["id"], "config": config, "essai": essai, "code": code,
                                          "reussi": reussi, "etapes": 1, "latence_s": latence, "bloque": False,
                                          "temperature": T, "modele": a.modele, "sortie": sortie,
                                          "eval_count": eval_count, "eval_duration_ns": eval_duration_ns,
                                          "debit_tokens_s": debit_tokens_s,
                                          "erreur": None if reussi else erreur}, ensure_ascii=False) + "\n")
                    out.flush()
                    print(f"[{fait}/{total}] {config} {t['id']} essai {essai} : "
                          f"{'réussi' if reussi else 'échec'} ({latence} s, "
                          f"{debit_tokens_s:.2f} tokens/s)")
    print("\nTerminé. Résumé : python evaluer.py taches data/taches.jsonl resultats/taches.jsonl --rejouer --k 5")


if __name__ == "__main__":
    main()
