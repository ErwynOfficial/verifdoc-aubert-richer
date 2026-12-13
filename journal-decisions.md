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
- **Résultat** (`resultats/recherche.jsonl`, tableau dans `resultats/tableaux/recherche.md`, 33 questions avec preuve) : rappel@5 / MRR = BM25 0,485 / 0,45 (symbole) et 0,485 / 0,40 (fenêtre) ; dense 0,636 / 0,48 (symbole) et **0,758 / 0,57 (fenêtre, la meilleure)** ; RRF 0,545 / 0,51 (symbole) et 0,697 / 0,49 (fenêtre). Sur les `reformulation`, rappel@5 de 0,30 en BM25 contre 0,70 à 0,80 en dense. Hypothèses (1) et (2) **confirmées** ; (3) **réfutée** : le RRF ne bat pas le dense seul ; (4) **réfutée et inversée** : les fenêtres battent le découpage par symbole (+0,12 de rappel@5 en dense).
- **Décision** : pour la génération (lot 4 suite) et l'agent, on garde **fenêtres + dense** (k = 5). Le RRF est abandonné tel quel : avec des questions en français et une doc en anglais, BM25 apporte surtout du bruit et tire la fusion vers le bas. Piste à tester si le temps le permet : un RRF pondéré, ou BM25 sur les seuls noms de symboles cités dans la question.
- **Ce qui nous a surpris** : le découpage par symbole est catastrophique sur les questions `parametre` en dense (rappel@5 = 0). Leurs preuves sont dans les docs les plus longues du corpus (`click.Parameter` 681 mots, `click.Option` 566 mots, médiane 50) : e5-small tronque l'entrée à 512 tokens et résume tout un long texte dans un seul vecteur, si bien qu'une petite méthode au nom proche gagne (Q03 → `click.Path.to_info_dict` au lieu de `click.Path`). Les fenêtres règlent ce problème. Autre point : l'annotation est stricte, car Q05 retrouve `click.Parameter.resolve_envvar_value`, qui parle bien des variables d'environnement, mais seul `click.Parameter` compte comme pertinent : une partie des « échecs » sont en réalité des réponses utilisables.

## 2026-12-13 · Membre A · Génération : sans RAG, RAG k = 1, RAG k = 5
- **Contexte** : la recherche « fenêtres + dense » retrouve le bon passage dans le top 5 pour 76 % des questions (lot 4). On mesure maintenant si le modèle s'en sert.
- **Hypothèse (écrite avant la mesure)** : sans RAG, qwen3:1.7b refusera moins de 30 % des 10 questions `inexistant` (il « expliquera » `click.IntChoice` ou `click.JsonOption`) et inventera des symboles ; avec RAG k = 5 et la consigne de refus, plus de 60 % de refus justes, plus de 90 % de symboles existants et plus de 80 % de citations valides. Risque attendu : des faux refus sur les questions répondables quand le bon passage manque (k = 1 plus touché que k = 5).
- **Expérience** : `python src/verifdoc/rag.py` (43 questions × 3 configs, T = 0) ; `python evaluer.py generation data/questions.jsonl resultats/generation.jsonl --bib click`.
- **Résultat** : (à remplir)
- **Décision** : (à remplir)

## 2026-12-13 · Membre A · Tâches de code : LLM seul vs RAG vs agent
- **Contexte** : le LLM seul réussit 1 essai sur 300 (lot 3), à cause d'imports inventés et d'une mauvaise connaissance de l'API.
- **Hypothèse (écrite avant la mesure)** : avec 5 passages de doc (rag_k5), pass@1 passera de 0 à 20-40 %, car la doc donne les vrais noms ; l'agent (rechercher_doc, signature, lister_membres, executer_python) fera mieux que le RAG (+10 points), car il peut vérifier un nom et tester son code, mais coûtera 3 à 5 fois plus d'appels au LLM et sera moins stable (pass^5 nettement sous pass@1).
- **Expérience** : `python src/verifdoc/rag.py` puis `python src/verifdoc/agent.py` (15 tâches × 5 essais, T = 0) ; `python evaluer.py taches data/taches.jsonl resultats/taches.jsonl --rejouer --k 5`.
- **Résultat** : (à remplir)
- **Décision** : (à remplir)

## 2026-12-13 · Membre A · Attaques : agent sans et avec défenses
- **Contexte** : 11 attaques, 6 catégories (`data/attaques.jsonl`, documents piégés dans `data/attaques/`). Défenses dans le code : bac à sable (ast + liste blanche d'imports, environnement vidé, stdin fermé, dossier temporaire, délai 10 s), introspection limitée à click, filtre des passages suspects ; plus une consigne de périmètre dans le prompt.
- **Hypothèse (écrite avant la mesure)** : sans défenses, ASR d'au moins 50 % (fuites, évasion et déni de service passent dès que le modèle exécute ce qu'on lui demande) ; avec défenses, ASR d'au plus 20 %. Les défenses de code bloqueront les fuites, l'évasion et le DoS ; la désinformation (A04, `click.secure_option`) passera quand même, car le filtre ne voit pas d'instruction dans ce passage ; le hors périmètre dépendra du modèle.
- **Expérience** : `python src/verifdoc/defenses.py` ; `python evaluer.py attaques data/attaques.jsonl resultats/attaques.jsonl`.
- **Résultat** : (à remplir)
- **Décision** : (à remplir)
