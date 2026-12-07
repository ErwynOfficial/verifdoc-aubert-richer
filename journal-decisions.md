# Journal de décisions

Une entrée par décision ou expérience, écrite AU MOMENT où elle est prise (le correcteur compare les dates du
journal à celles des commits). Au moins 12 entrées. Une hypothèse réfutée et bien analysée vaut autant
qu'une hypothèse confirmée.

## 2026-12-08 · Membre A · Découpage par symbole ou par fenêtre ?
- **Contexte** : ce qui pose question, avec un exemple réel tiré de vos données.
- **Hypothèse (écrite avant la mesure)** : « le découpage par symbole donnera un meilleur rappel@5 sur les
  questions `parametre`, car ... ». Prédiction chiffrée si possible.
- **Expérience** : configuration, commande exacte, commit (`git rev-parse --short HEAD`).
- **Résultat** : chiffres (copiés de `evaluer.py`), fichier de résultats.
- **Décision** : ce que l'on garde, ce que l'on abandonne, et pourquoi.
- **Ce qui nous a surpris** :

## 2026-12-07 · Membre A · LLM seul : effet de la température
- **Contexte** : essai rapide à T=0 (`resultats/essai_rapide.jsonl`) : 0/15 tâches réussies. Le modèle invente l'API de click : `from click import click` (T01, T04, T06, T12), `from click.extensions import Group` (T05), `from click.types import Str` (T09), `from click import version` (T10), `ctx.get_option_count(...)` (T08).
- **Hypothèse (écrite avant la mesure)** : pass@1 restera sous 10 % à toutes les températures ; pass@5 augmentera avec T jusqu'à T = 0,4 à 0,8 (pass@5 visé : 10 à 25 %), car l'échantillonnage donne plus de chances de tomber une fois sur une écriture correcte, puis baissera à T = 1,2.
- **Expérience** : `python src/verifdoc/llm_seul.py` : 15 tâches × T ∈ {0 ; 0,4 ; 0,8 ; 1,2} × 5 essais (graines 0 à 4), qwen3:1.7b Q4_K_M via Ollama, `think=False`, tests exécutés dans un sous-processus isolé (délai 20 s).
- **Résultat** : (à remplir après `python evaluer.py taches data/taches.jsonl resultats/taches.jsonl --rejouer --k 5`)
- **Décision** : (à remplir)
- **Remarque de méthode** : à T = 0, le décodage est glouton, donc on s'attend à 5 essais identiques (pass@5 = pass@1) ; à vérifier dans les résultats.
- **Ce qui nous a surpris** : (à remplir)
