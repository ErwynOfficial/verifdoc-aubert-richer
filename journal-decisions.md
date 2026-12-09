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
- **Résultat** (`resultats/taches.jsonl`, tableau dans `resultats/tableaux/taches_llm_seul.md`, 0 désaccord au rejeu) : pass@1 = 0 à T = 0 ; 0,4 ; 0,8 et 0,013 à T = 1,2 ; pass@5 = 0 sauf 0,067 à T = 1,2 ; pass^5 = 0 partout. Une seule réussite sur 300 essais (T04, T = 1,2). Causes des échecs : environ 40 % d'imports inventés (`from click import click` 62 fois, `click.extensions` 20 fois), environ 40 % de code qui s'exécute mais produit une sortie fausse, le reste en mauvais paramètres (TypeError). Latence médiane 5,5 à 7 s par essai. **Hypothèse sur pass@1 confirmée (< 10 %) ; hypothèse sur pass@5 réfutée** : aucun gain à T = 0,4 ou 0,8.
- **Décision** : la température n'est pas le bon levier. Les erreurs sont systématiques : le modèle ne connaît pas l'API de click, et tirer plus d'échantillons donne surtout d'autres façons de se tromper (4,5 à 5 codes distincts sur 5 essais dès T = 0,4, mais aucun juste). On garde T = 0 pour la suite (moins cher, plus reproductible) et on mise sur le RAG (lot 4) et l'agent avec introspection (lot 5) pour fournir les vrais noms. Cette configuration sert de point de comparaison.
- **Remarque de méthode** : à T = 0, le décodage est glouton, donc on s'attend à 5 essais identiques (pass@5 = pass@1) ; à vérifier dans les résultats.
- **Ce qui nous a surpris** : (1) à T = 0, les 5 essais ne sont pas identiques (1,9 code distinct par tâche en moyenne) : avec Ollama, la graine et le calcul en parallèle font varier le résultat même en « glouton ». (2) Monter la température fait passer les erreurs de « sortie fausse » (34 à T = 0) à « import inventé » (38 à T = 1,2) : plus le tirage est libre, plus le modèle invente de noms. (3) La seule réussite vient de la température la plus haute, ce qui relève de la chance (1 sur 75).

## 2026-12-09 · Membre A · Recherche : découpage et méthode (BM25, dense, RRF)
- **Contexte** : le lot 3 montre que le modèle seul invente l'API (0 tâche réussie sur 300 essais). Avant de lui donner des passages, on mesure si l'on retrouve les bons. Difficulté propre à notre projet : les questions sont en français, la documentation de click est en anglais. Exemple : Q02 « Mon option --tag peut être donnée plusieurs fois… » doit retrouver `click.Option`, dont la doc dit « multiple ».
- **Hypothèse (écrite avant la mesure)** : (1) BM25 sera faible sur les questions sans nom de symbole (`reformulation`), car les mots français ne correspondent pas aux mots anglais, et bon quand la question cite un nom exact (`click.confirm`, `FloatRange`) ; (2) l'encodeur dense multilingue (e5-small) fera mieux sur les reformulations ; (3) le RRF aura le meilleur MRR global : rappel@5 attendu d'environ 0,5 pour BM25, 0,6 pour le dense et 0,7 pour le RRF ; (4) le découpage par symbole battra les fenêtres fixes d'environ 0,1 de rappel@5, car une fenêtre peut couper la phrase qui contient la preuve.
- **Expérience** : `python src/verifdoc/recherche.py` : 2 découpages (`symbole` = un passage par symbole ; `fenetre` = fenêtres de 60 mots avec chevauchement de 20, préfixées par le nom du symbole) × 3 méthodes (BM25 k1 = 1,2 et b = 0,75 ; dense `intfloat/multilingual-e5-small` avec préfixes query:/passage: ; RRF k = 60), 10 passages par question. Évaluation : `python evaluer.py recherche data/questions.jsonl resultats/recherche.jsonl`.
- **Résultat** : (à remplir)
- **Décision** : (à remplir)
- **Ce qui nous a surpris** : (à remplir)
