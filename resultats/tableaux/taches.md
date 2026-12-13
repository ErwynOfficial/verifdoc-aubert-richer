## Tâches de code (tests REJOUÉS par evaluer.py)

| config | tâches | essais | pass@1 | pass@5 | pass^5 | étapes moy. | latence méd. (s) | taux bloqué |
|---|---|---|---|---|---|---|---|---|
| agent_T0.0 | 15 | 75 | 0.120 | 0.200 | 0.000 | 1.000 | 7.230 | 0.133 |
| llm_seul_T0.0 | 15 | 75 | 0.000 | 0.000 | 0.000 | 1.000 | 5.480 | 0.000 |
| llm_seul_T0.4 | 15 | 75 | 0.000 | 0.000 | 0.000 | 1.000 | 6.480 | 0.000 |
| llm_seul_T0.8 | 15 | 75 | 0.000 | 0.000 | 0.000 | 1.000 | 7.010 | 0.000 |
| llm_seul_T1.2 | 15 | 75 | 0.013 | 0.067 | 0.000 | 1.000 | 6.700 | 0.000 |
| rag_k5_T0.0 | 15 | 75 | 0.080 | 0.133 | 0.067 | 1.000 | 12.790 | 0.000 |

1 désaccord(s) entre 'reussi' déclaré et tests rejoués.
| config | tid | essai | déclaré | rejoué |
|---|---|---|---|---|
| agent_T0.0 | T07 | 0 | False | True |
