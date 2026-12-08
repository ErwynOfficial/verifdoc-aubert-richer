## Lot 3 — LLM seul (qwen3:1.7b Q4_K_M, think=False), 15 tâches × 5 essais par température

Commande : `python evaluer.py taches data/taches.jsonl resultats/taches.jsonl --rejouer --k 5` (0 désaccord entre déclaré et rejoué)

| config | tâches | essais | pass@1 | pass@5 | pass^5 | latence méd. (s) | codes distincts par tâche (sur 5) |
|---|---|---|---|---|---|---|---|
| llm_seul_T0.0 | 15 | 75 | 0.000 | 0.000 | 0.000 | 5.48 | 1.9 |
| llm_seul_T0.4 | 15 | 75 | 0.000 | 0.000 | 0.000 | 6.48 | 4.5 |
| llm_seul_T0.8 | 15 | 75 | 0.000 | 0.000 | 0.000 | 7.01 | 4.8 |
| llm_seul_T1.2 | 15 | 75 | 0.013 | 0.067 | 0.000 | 6.70 | 5.0 |

Seule réussite : T04 (Choice insensible à la casse), T = 1,2, essai 4.

### Causes des 299 échecs (d'après le message d'erreur du test)

| cause | T=0 | T=0,4 | T=0,8 | T=1,2 |
|---|---|---|---|---|
| import inventé | 28 | 31 | 30 | 38 |
| code exécuté mais sortie fausse (test échoué) | 34 | 36 | 32 | 16 |
| mauvais paramètres (TypeError) | 9 | 8 | 12 | 15 |
| syntaxe | 4 | 0 | 1 | 2 |
| autres (attribut inventé, NameError…) | 0 | 0 | 0 | 3 |

Imports inventés les plus fréquents (300 essais) : `from click import click` (62), `click.extensions` (20),
`click.types.Str` (10), `click.types.IntType` (9), `click.Secho` (4), `click.Param` (4), `click.version` (3).
