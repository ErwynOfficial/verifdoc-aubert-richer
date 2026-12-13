## Perplexité par modèle et catégorie de texte (log naturel)

| modèle | catégorie | tokens | NLL moy. (nats/token) | perplexité |
|---|---|---|---|---|
| HuggingFaceTB/SmolLM2-135M | code | 5017 | 2.153 | 8.611 |
| HuggingFaceTB/SmolLM2-135M | docstrings | 5108 | 2.862 | 17.502 |
| HuggingFaceTB/SmolLM2-135M | francais | 5057 | 3.894 | 49.088 |

## Le modèle préfère-t-il le vrai nom d'API au nom inventé ?

| modèle | paires | taux vrai > inventé |
|---|---|---|
| HuggingFaceTB/SmolLM2-135M | 20 | 0.850 |
