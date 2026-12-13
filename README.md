# VérifDoc · click 8.5.0 · groupe 12 (Mathis AUBERT, Erwyn RICHER)

Assistant local qui répond à des questions sur **click 8.5.0** en citant la documentation, refuse les fonctions qui n'existent pas, écrit du code qui passe des tests et résiste aux injections. Tout tourne en local avec des modèles ouverts (aucune API payante).

Rapport : `rapport/rapport.pdf` · journal : `journal-decisions.md` · plan : `plan/livrable-1-plan.pdf`.

## Matériel

Portable sans GPU : AMD Ryzen 5 5500U (6 cœurs, 2,1 GHz), 8 Go de RAM, Windows 11 Famille 64 bits. Toutes les mesures de latence du rapport viennent de cette machine.

## Installation

1. Python 3.13, puis dans le dossier du dépôt :
   ```
   python -m venv .venv
   .venv\Scripts\activate          (Linux/macOS : source .venv/bin/activate)
   pip install -r requirements.txt
   ```
2. **Ollama** (https://ollama.com), puis le modèle de génération :
   ```
   ollama pull qwen3:1.7b
   ```
   Ollama doit tourner (icône près de l'horloge) ; les scripts l'appellent sur `http://localhost:11434`. qwen3 est appelé avec `think=False`.
3. L'encodeur `intfloat/multilingual-e5-small` est téléchargé depuis Hugging Face au premier lancement de `recherche.py` (environ 470 Mo) ; ses vecteurs sont mis en cache dans `.cache/`.

## Reproduire les résultats

- **Rapide (< 1 min, sans Ollama ni GPU)** : recalcule tous les tableaux du rapport à partir des fichiers `resultats/*.jsonl`, en rejouant les tests des tâches.
  ```
  python scripts/reproduire.py --rapide
  ```
  Les tableaux sont écrits dans `resultats/tableaux/`.
- **Complet (environ 6 h sur la machine ci-dessus, Ollama requis)** : relance toutes les expériences dans l'ordre, puis l'évaluation.
  ```
  python scripts/reproduire.py --complet
  ```
  Chaque script reprend là où il s'est arrêté s'il est interrompu.

## Organisation

| Lot | Script | Résultat | Évaluation |
|---|---|---|---|
| 1. Tokenisation | `src/verifdoc/tokenisation.py` | `resultats/tokenisation.json` | — |
| 2. Perplexité | `scripts/lot2_ppl.py` | `resultats/ppl.jsonl`, `vrai_faux.jsonl` | `evaluer.py ppl` |
| 3. LLM seul (+ quantification) | `src/verifdoc/llm_seul.py`, `scripts/lot3_figures.py` | `resultats/taches.jsonl` (`llm_seul_*`), `taches_q8*.jsonl`, `figures/temperature.png` | `evaluer.py taches --rejouer` |
| 3. LoRA (format JSON) | `scripts/train_lora.py`, `scripts/eval_lora.py` | `resultats/format.jsonl`, `lora_losses.jsonl`, `figures/lora_loss.png` | `evaluer.py format --bib click` |
| 4. Recherche | `src/verifdoc/recherche.py` | `resultats/recherche.jsonl` | `evaluer.py recherche` |
| 4. Génération RAG (+ exp. k) | `src/verifdoc/rag.py`, `scripts/lot4_exp_k.py` | `resultats/generation.jsonl`, `figures/rag_k.png`, `taches.jsonl` (`rag_k5_T0.0`) | `evaluer.py generation --bib click` |
| 5. Agent | `src/verifdoc/agent.py`, `bac_a_sable.py` | `resultats/taches.jsonl` (`agent_T0.0`) | `evaluer.py taches --rejouer` |
| 6. Attaques et défenses | `src/verifdoc/defenses.py`, `data/attaques.jsonl` | `resultats/attaques.jsonl` | `evaluer.py attaques` |
| 7. Analyse des échecs | — | `resultats/tableaux/analyse_echecs.md` | — |

Code commun (appel Ollama, index de recherche) : `src/verifdoc/commun.py`. Vérification des questions : `outils/verifier_questions.py`.

## Formats

Les fichiers `resultats/*.jsonl` suivent les formats décrits dans `kit-verifdoc/README.md` (section « Formats ») et sont lus tels quels par `evaluer.py`.

## Licence

Code sous licence MIT (`LICENSE`). La documentation de click dans `data/corpus/` reste sous BSD-3-Clause ; voir `data/SOURCES.md`.
