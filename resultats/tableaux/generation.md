## Génération (bibliothèque : click)

| config | n | citations valides | symboles existants | nb symboles | refus justes | faux refus | exactitude (humaine) | latence méd. (s) | p95 (s) |
|---|---|---|---|---|---|---|---|---|---|
| rag_k1 | 43 | 0.773 | 0.926 | 27 | 0.700 | 0.364 | 0.458 (24 jugées) | 11.070 | 20.225 |
| rag_k10 | 43 | 0.792 | 0.935 | 31 | 0.900 | 0.091 | 0.667 (24 jugées) | 5.320 | 6.110 |
| rag_k3 | 43 | 0.906 | 1.000 | 34 | 0.700 | 0.091 | 0.500 (24 jugées) | 3.540 | 4.265 |
| rag_k5 | 43 | 0.821 | 0.964 | 28 | 0.900 | 0.182 | 0.500 (24 jugées) | 13.440 | 48.435 |
| sans_rag | 43 | 0.000 | 0.760 | 25 | 0.200 | 0.091 | 0.000 (24 jugées) | 8.090 | 23.911 |

## Symboles inventés (API qui n'existe pas)

| config | qid | symbole |
|---|---|---|
| rag_k1 | Q25 | click.OptionGroup |
| rag_k1 | Q32 | click.sech |
| rag_k10 | Q06 | click.CommandCollection.chain |
| rag_k10 | Q06 | click.Group.chain |
| rag_k5 | Q25 | click.Group.add_group |
| sans_rag | Q01 | click.count |
| sans_rag | Q15 | click.ArgumentError |
| sans_rag | Q16 | click.exceptions.UnknownOption |
| sans_rag | Q28 | click.confirmation |
| sans_rag | Q31 | click.version |
| sans_rag | Q38 | click.DateTimeRange |
