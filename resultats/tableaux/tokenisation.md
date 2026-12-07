| Tokenizer | Type de texte | Textes | Mots | Tokens | Tokens/mot | Caractères/token |
|---|---|---|---|---|---|---|
| Qwen3 | doc_anglais | 215 | 15746 | 24743 | 1.571 | 4.399 |
| Qwen3 | questions_fr | 23 | 336 | 473 | 1.408 | 4.307 |
| Qwen3 | code | 206 | 2804 | 6644 | 2.369 | 3.301 |
| SmolLM2 | doc_anglais | 215 | 15746 | 26512 | 1.684 | 4.106 |
| SmolLM2 | questions_fr | 23 | 336 | 659 | 1.961 | 3.091 |
| SmolLM2 | code | 206 | 2804 | 7623 | 2.719 | 2.877 |

| Tokenizer | Vocabulaire | Passage médian | Prompt RAG (5 passages) | Corpus entier |
|---|---|---|---|---|
| Qwen3 | 151669 | 64 | 399 | 24743 |
| SmolLM2 | 49152 | 71 | 455 | 26512 |

Découpages d'exemples :

- `auto_envvar_prefix`
  - Qwen3 (4) : auto | _env | var | _prefix
  - SmolLM2 (6) : auto | _ | env | var | _ | prefix
- `Comment récupérer toutes les valeurs d'une option répétée ?`
  - Qwen3 (14) : Comment | ĠrÃ©cup | Ã©rer | Ġtoutes | Ġles | Ġvaleurs | Ġd | 'une | Ġoption | ĠrÃ© | p | Ã©t | Ã©e | Ġ?
  - SmolLM2 (22) : Comment | Ġr | Ã© | cup | Ã© | rer | Ġtout | es | Ġles | Ġval | e | urs | Ġd | ' | une | Ġoption | Ġr | Ã© | p | Ã©t | Ã©e | Ġ?
- `@click.option('--count', default=1, show_default=True)`
  - Qwen3 (13) : @click | .option | ('-- | count | ', | Ġdefault | = | 1 | , | Ġshow | _default | =True | )
  - SmolLM2 (17) : @ | click | . | option | ('-- | count | ', | Ġdefault | = | 1 | , | Ġshow | _ | default | = | True | )
- `click.IntRange(0, 10, clamp=True)`
  - Qwen3 (13) : click | .Int | Range | ( | 0 | , | Ġ | 1 | 0 | , | Ġclamp | =True | )
  - SmolLM2 (15) : click | . | Int | Range | ( | 0 | , | Ġ | 1 | 0 | , | Ġclamp | = | True | )
- `Défaut : la valeur n'est pas affichée dans l'aide.`
  - Qwen3 (17) : DÃ© | f | aut | Ġ: | Ġla | Ġvaleur | Ġn | 'est | Ġpas | Ġaff | ich | Ã©e | Ġdans | Ġl | 'a | ide | .
  - SmolLM2 (21) : D | Ã© | f | aut | Ġ: | Ġla | Ġval | eur | Ġn | ' | est | Ġpas | Ġaff | ich | Ã©e | Ġdans | Ġl | ' | a | ide | .
