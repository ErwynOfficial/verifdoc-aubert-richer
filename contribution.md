# Fiche de contribution

Chaque membre remplit SA partie, seul, et la signe (nom + date). Elle doit être cohérente avec l'historique git.

## Membre A : Mathis AUBERT
- Lots dont j'étais responsable : 1 (tokenisation), 3 (LLM seul : températures), 4 (recherche et génération RAG), 5 (agent et bac à sable), 6 (attaques et défenses), 7 (analyse des échecs), reproduction et rapport.
- Fichiers et fonctions que j'ai écrits (chemins) : `src/verifdoc/tokenisation.py`, `llm_seul.py` (première version), `recherche.py` (`decouper_par_symbole`, `decouper_par_fenetre`, `BM25`, `Dense`, `rrf`), `commun.py` (`chat`, `Index`), `rag.py`, `agent.py` (`agent`, outils `rechercher_doc`, `signature`, `lister_membres`, `executer_python`), `bac_a_sable.py` (`analyser`, `executer`, `juger`), `defenses.py` (`reussie`), `scripts/reproduire.py`, `outils/verifier_questions.py` ; données `data/attaques.jsonl`, `data/attaques/*.md`. Ces fichiers ont été écrits avec un assistant IA (voir `declaration-ia.md`).
- Questions et tâches que j'ai rédigées (identifiants) / que j'ai vérifiées : rédigées Q01 à Q23 ; vérifiées Q24 à Q43 et les tâches T01 à T15 (correction de T02 et T13). Réparation de `data/questions.jsonl` après le conflit de fusion (43 questions restaurées).
- Une décision du journal que j'ai portée, et pourquoi : passer aux fenêtres + dense (2026-12-09), contre notre hypothèse de départ, parce que les docs longues (`click.Option`, `click.Parameter`) étaient tronquées par l'encodeur et rendaient les questions `parametre` introuvables.
- Une chose que je referais autrement : tester plus tôt l'appel d'outils de qwen3:1.7b sur quelques tâches ; on aurait vu avant le lot 5 que le modèle ne s'en sert presque jamais, et on aurait choisi une boucle « générer → tester → corriger » pilotée par le code.
- Part estimée du travail total : 60 %

Signé : Mathis AUBERT (2026-12-13)

## Membre B : Erwyn RICHER
(même plan)

Signé : A (date), B (date). Les deux membres approuvent la répartition ci-dessus.
