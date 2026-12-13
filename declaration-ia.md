# Déclaration d'usage de l'IA

Une déclaration complète n'est jamais pénalisée. Une déclaration absente ou inexacte l'est.

| Outil (nom, version) | Pour quoi faire | Fichiers ou parties concernés | Ce que nous avons vérifié, corrigé ou rejeté |
|---|---|---|---|
| Claude (Anthropic), Opus, via claude.ai — membre A | écriture d'une partie du code des lots 1, 3 à 7 | `llm_seul.py` (v1), `recherche.py`, `commun.py`, `rag.py`, `agent.py`, `bac_a_sable.py`, `defenses.py`, `scripts/reproduire.py`, `outils/verifier_questions.py` | chaque script testé sur des données réelles avant les mesures ; solutions de référence des 15 tâches passées dans le bac à sable (faux positif `input` trouvé et corrigé) ; tous les chiffres recalculés par `evaluer.py` (rejeu des tests, 1 désaccord expliqué) |
| idem — membre A | réparation des fichiers après un conflit de fusion, corrections de T02/T13, `verifdoc.json` au format du kit | `data/questions.jsonl`, `data/taches.jsonl`, `verifdoc.json` | contrôlé avec `outils/verifier_questions.py` et `verifier_depot.py` |
| idem — membre A | rédaction du journal (hypothèses écrites avant chaque mesure, puis résultats) et du rapport | `journal-decisions.md` (entrées du membre A), `rapport/` | hypothèses commitées avant les mesures (commits 289a263, 4fd3c2f) ; chiffres du rapport vérifiés contre `resultats/tableaux/` |
| (membre B : à compléter par Erwyn) | | `scripts/lot2_ppl.py`, `scripts/train_lora.py`, questions Q24–Q43 | |


## Rédaction du rapport
Le rapport a été rédigé avec l'assistant IA à partir des tableaux de `resultats/tableaux/` et du journal. Les choix de configuration et la recommandation finale ont été discutés et validés par le membre A ; les chiffres ont été vérifiés un par un contre les tableaux régénérés.

## Un exemple où l'IA s'est trompée
1. **Dans notre propre code** : la première version de l'analyse statique du bac à sable, proposée par l'assistant, interdisait tout nom `input`. Elle bloquait notre solution de référence de T07, dont le paramètre s'appelle `input` (option `--input`). Détecté en passant les 15 solutions de référence dans `analyser` avant les mesures ; corrigé en ne bloquant que les **appels** `input()`.
2. **Dans le système mesuré** : sans RAG, qwen3:1.7b a expliqué l'usage de `click.DateTimeRange`, `click.confirmation` et `click.version`, qui n'existent pas dans click 8.5.0. Détecté automatiquement par `evaluer.py generation --bib click` (introspection de click) ; c'est exactement le problème mesuré par le projet.
