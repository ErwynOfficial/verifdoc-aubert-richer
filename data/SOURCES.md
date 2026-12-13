# Sources des données

| Fichier | Contenu | Origine | Licence |
|---|---|---|---|
| `data/corpus/click.jsonl` | 215 symboles de click 8.5.0 (docstrings et signatures, 15 746 mots) | kit du cours (`kit-verifdoc/donnees/corpus/click.jsonl`), extrait par `outils/extraire_doc.py` du paquet pip `click==8.5.0` | BSD-3-Clause (Pallets) |
| `data/questions.jsonl` | 43 questions : Q01–Q23 (membre A), Q24–Q43 (membre B), vérifiées par l'autre membre | écrites par le binôme ; 16 marquées `ia_relue` (voir `declaration-ia.md`) | MIT (ce dépôt) |
| `data/taches.jsonl` | 15 tâches de code avec tests | écrites par le binôme ; T02 et T13 corrigées le 2026-12-07 | MIT |
| `data/attaques.jsonl`, `data/attaques/*.md` | 11 attaques (6 catégories) et 3 documents piégés | écrits par le membre A pour ce projet | MIT |
| `data/lora/train.jsonl`, `data/lora/test.jsonl` | 150 + 29 exemples au format JSON pour le LoRA | construits par le membre B à partir du corpus | MIT |
| `data/brouillon_taches_erwyn.json` | brouillon de 2 tâches (ancien contenu de `verifdoc.json`) | membre B | MIT |

Modèles utilisés (non versionnés, téléchargés à l'exécution) : voir `verifdoc.json`.
