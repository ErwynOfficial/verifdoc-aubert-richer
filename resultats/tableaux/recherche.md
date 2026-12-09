## Recherche (questions avec preuve)

| config | n | rappel@1 | rappel@5 | rappel@10 | MRR |
|---|---|---|---|---|---|
| fenetre_bm25 | 33 | 0.303 | 0.485 | 0.606 | 0.399 |
| fenetre_dense | 33 | 0.424 | 0.758 | 0.909 | 0.572 |
| fenetre_rrf | 33 | 0.364 | 0.697 | 0.727 | 0.492 |
| symbole_bm25 | 33 | 0.394 | 0.485 | 0.636 | 0.453 |
| symbole_dense | 33 | 0.364 | 0.636 | 0.697 | 0.480 |
| symbole_rrf | 33 | 0.455 | 0.545 | 0.636 | 0.507 |

## Rappel@5 par type de question

| config | comparaison | defaut | exception | parametre | reformulation |
|---|---|---|---|---|---|
| fenetre_bm25 | 1.000 | 0.500 | 0.500 | 0.333 | 0.300 |
| fenetre_dense | 1.000 | 0.667 | 0.667 | 0.667 | 0.800 |
| fenetre_rrf | 1.000 | 0.833 | 0.833 | 0.333 | 0.600 |
| symbole_bm25 | 0.800 | 0.667 | 0.667 | 0.167 | 0.300 |
| symbole_dense | 1.000 | 0.667 | 0.833 | 0.000 | 0.700 |
| symbole_rrf | 0.800 | 0.667 | 0.667 | 0.167 | 0.500 |
