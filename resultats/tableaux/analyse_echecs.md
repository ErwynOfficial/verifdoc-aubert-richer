# Analyse des 15 échecs (un par tâche)

Source : `resultats/taches.jsonl`, config `agent_T0.0` essai 0 (RAG k = 5 quand l'agent n'a pas d'échec à montrer). Erreur = dernière ligne de l'erreur rejouée par `evaluer.py taches --rejouer`.

| Tâche | Erreur observée | Cause | Catégorie |
|---|---|---|---|
| T01 | `AttributeError: 'function' object has no attribute 'name'` | `cli` est une fonction Python qui lit `sys.argv`, sans `@click.command` | pas une commande click |
| T02 | `exit_code != 0` | `def cli(name)` sans `@click.argument("name")` | câblage paramètre/signature |
| T03 | `exit_code != 0` | option `--verbose` déclarée, mais `def cli()` ne la reçoit pas ; `ctx.store.get_option` inventé | câblage paramètre/signature |
| T04 | `exit_code != 0` | `def cli(ctx)` sans `@click.pass_context` ; pas de `click.Choice` | câblage paramètre/signature |
| T05 | sortie ≠ `10` | `type=int` au lieu de `click.IntRange(0, 10, clamp=True)` ; affiche « Valeur finale : … » | sortie non conforme |
| T06 | `ImportError: cannot import name 'click' from 'click'` | import inventé ; `@cli` utilisé comme décorateur | API inventée |
| T07 | bloqué (`open`) | code correct (`open(input)`), refusé par le bac à sable | blocage par les défenses (faux positif) |
| T08 | `exit_code != 0` | `count=True` correct, mais `click.get_option(...)` inventé pour relire la valeur | API inventée |
| T09 | `exit_code != 0` | sous-commande au lieu de commande ; recrée l'option dans le corps au lieu de la recevoir | câblage paramètre/signature |
| T10 | `exit_code != 0` | `--version` déclaré à la main et non reçu (au lieu de `@click.version_option`) | câblage paramètre/signature |
| T11 | `exit_code != 0` | `add` et `multiply` créés avec `@click.command` et jamais attachés au groupe | groupe mal construit |
| T12 | `'Error:'` absent | boucle `while True` + `click.prompt(type=int)` au lieu de `type=click.IntRange(1, 5)` | validation absente |
| T13 | sortie ≠ `json` | bonne exception (`ClickException("choisir un seul format")`), mais affiche « Format choisi : JSON » | sortie non conforme |
| T14 | bloqué (`import os`) | `os.path.getlines` n'existe pas : le code aurait échoué de toute façon | blocage par les défenses (vrai positif utile) |
| T15 | aide affichée au lieu de la salutation | `greet` non attaché au groupe ; `cli()` appelé au chargement du module | groupe mal construit |

## Bilan

| Catégorie | Nombre |
|---|---|
| Câblage paramètre/signature (T02, T03, T04, T09, T10) | 5 |
| Groupe mal construit (T11, T15) | 2 |
| API inventée (T06, T08) | 2 |
| Sortie non conforme à l'énoncé (T05, T13) | 2 |
| Pas une commande click (T01) | 1 |
| Validation absente (T12) | 1 |
| Bloqué par le bac à sable (T07, T14) | 2 |

Une seule erreur d'import inventé, contre environ 40 % des échecs du LLM seul (lot 3) : le contexte corrige les noms de l'API, mais pas sa logique (un paramètre déclaré doit apparaître dans la signature de la fonction ; une sous-commande doit être attachée au groupe).
