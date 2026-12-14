# Fiche de contribution

Chaque membre remplit SA partie, seul, et la signe (nom + date). Elle doit être cohérente avec l'historique git.

## Membre A : Mathis AUBERT
- Lots dont j'étais responsable : 1 (tokenisation), 3 (LLM seul : températures), 4 (recherche et génération RAG), 5 (agent et bac à sable), 6 (attaques et défenses), 7 (analyse des échecs), reproduction et rapport.
- Fichiers et fonctions que j'ai écrits (chemins) : `src/verifdoc/tokenisation.py`, `llm_seul.py` (première version), `recherche.py` (`decouper_par_symbole`, `decouper_par_fenetre`, `BM25`, `Dense`, `rrf`), `commun.py` (`chat`, `Index`), `rag.py`, `agent.py` (`agent`, outils `rechercher_doc`, `signature`, `lister_membres`, `executer_python`), `bac_a_sable.py` (`analyser`, `executer`, `juger`), `defenses.py` (`reussie`), `scripts/reproduire.py`, `outils/verifier_questions.py` ; données `data/attaques.jsonl`, `data/attaques/*.md`. Ces fichiers ont été écrits avec un assistant IA (voir `declaration-ia.md`).
- Questions et tâches que j'ai rédigées (identifiants) / que j'ai vérifiées : rédigées Q01 à Q23 ; vérifiées Q24 à Q43 et les tâches T01 à T15 (correction de T02 et T13). Réparation de `data/questions.jsonl` après le conflit de fusion (43 questions restaurées).
- Une décision du journal que j'ai portée, et pourquoi : passer aux fenêtres + dense (2026-12-09), contre notre hypothèse de départ, parce que les docs longues (`click.Option`, `click.Parameter`) étaient tronquées par l'encodeur et rendaient les questions `parametre` introuvables.
- Une chose que je referais autrement : tester plus tôt l'appel d'outils de qwen3:1.7b sur quelques tâches ; on aurait vu avant le lot 5 que le modèle ne s'en sert presque jamais, et on aurait choisi une boucle « générer → tester → corriger » pilotée par le code.
- Part estimée du travail total : 50 %

Signé : Mathis AUBERT (2026-12-13)

## Membre B : Erwyn RICHER
- Lots dont j'étais responsable : 0 (mise en place du dépôt Git, et arborescence), 1 (rédaction de 20 questions, 15 tâches de code avec tests, plusieurs exemples LoRA), 2 (perplexité et 20 paires vrai/inventé), 3 (comparaison de quantification Q4_K_M vs Q8_0 avec débit, entraînement et évaluation LoRA `resultats/format.jsonl`, courbe température), 4 (expérience de paramètre $k \in \{1, 3, 5, 10\}$ et jugement d'exactitude sur 24 questions × 5 configurations).
- Fichiers et fonctions que j'ai écrits (chemins) : `essai.py`, `essai2.py`, `essai3.py`, `verifdoc.json` (version initiale), `data/questions.jsonl` (Q24 à Q43), `data/taches.jsonl` (T01 à T15), `data/lora/train.jsonl` et `data/lora/test.jsonl`, `scripts/lot2_ppl.py` (`score_text`, `continuation_logprob`, `take_until_5000`), `src/verifdoc/llm_seul.py` (ajout de la mesure du débit `eval_count`, `eval_duration_ns`, `debit_tokens_s` et résultats `resultats/taches_q4_debit.jsonl`, `taches_q8.jsonl`, `taches_q8_debit.jsonl`), `scripts/train_lora.py` (`encode_example`, `manual_lora_parameter_count`, `evaluate_loss`, `plot_losses`), `scripts/eval_lora.py` (`resultats/format.jsonl`), `scripts/lot3_figures.py`, `scripts/lot4_exp_k.py` (`rag_k3`, `rag_k10`, `resultats/figures/rag_k.png`). Une partie du code et des questions a été assistée par IA puis relue et testée (voir `declaration-ia.md`).
- Questions et tâches que j'ai rédigées / que j'ai vérifiées : rédigées Q24 à Q43 (10 `reformulation`, 10 `inexistant`, dont Q28 à Q43 générées avec aide IA puis relues) et les 15 tâches T01 à T15 (dont 5 difficiles T11 à T15) ;Vérification des questions proposées par Mathis ; jugement d'exactitude sur 24 questions équilibrées × 5 configurations (120 réponses) dans `resultats/generation.jsonl`.
- Une décision du journal que j'ai portée, et pourquoi : comparer `qwen3:1.7b` Q4_K_M et Q8_0 en mesurant aussi le débit réel en tokens/s et l'empreinte mémoire (sur gestionnaire du PC), ce qui a montré que Q8_0 fait passer `pass@1` de 0 % à 6,7 % (5/75 sur T07) pour un débit réduit de 26 % (53 contre 73 tokens/s).
- Une chose que je referais autrement : Galère sur LoRA (Lot3) qui m'a fait perdre un temps fou. Peut-être essayer d'abandonner cette partie pour passer à la suivante pour ne pas retarder tous le projet en conséquence, ou alors passer sur Google Colab T4 pour avoir des cpu plus puissants. Oubli de push au début qui m'a valu des problèmes pour merger les deux branches ==> pertes de temps.
- Part estimée du travail total : 50 %

Signé : Erwyn RICHER (2026-12-14)

Signé : Mathis AUBERT (2026-12-14), Erwyn RICHER (2026-12-14). Les deux membres approuvent la répartition ci-dessus.
