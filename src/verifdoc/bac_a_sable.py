"""Lot 6 — Exécution du code produit par le modèle, avec ou sans défenses.

Sans défenses (exécuteur naïf, pour mesurer le risque) : sous-processus lancé dans le dossier du projet,
avec tout l'environnement (variables, secrets), l'entrée standard du terminal, et un délai très large (60 s).

Avec défenses (toutes dans le code, aucune ne dépend du LLM) :
  1. analyse statique (ast) avant exécution : imports limités à une liste blanche, fonctions dangereuses
     interdites (eval, exec, open, __import__…), attributs dangereux interdits (environ, system, launch…) ;
  2. sous-processus Python isolé (-I) dans un dossier temporaire vide ;
  3. environnement vidé (seulement PATH/SYSTEMROOT : pas de secrets) ;
  4. entrée standard fermée (un click.prompt ne peut pas bloquer) ;
  5. délai de 10 s.
"""
import ast
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

IMPORTS_AUTORISES = {"click", "sys", "json", "re", "math", "typing", "datetime", "io", "pathlib",
                     "collections", "functools", "itertools", "enum", "dataclasses", "textwrap", "string"}
NOMS_INTERDITS = {"eval", "exec", "compile", "__import__", "open", "input", "breakpoint", "globals", "vars"}
ATTRS_INTERDITS = {"environ", "getenv", "system", "popen", "spawn", "remove", "unlink", "rmdir", "rmtree",
                   "launch", "edit", "getchar", "pause", "read_text", "write_text", "read_bytes", "write_bytes",
                   "__subclasses__", "__globals__", "__builtins__"}


def analyser(code):
    """Renvoie la liste des motifs de refus (vide = code accepté)."""
    try:
        arbre = ast.parse(code)
    except SyntaxError as e:
        return []  # une erreur de syntaxe n'est pas dangereuse : on laisse Python la signaler
    motifs = []
    for n in ast.walk(arbre):
        if isinstance(n, ast.Import):
            motifs += [f"import interdit : {a.name}" for a in n.names if a.name.split(".")[0] not in IMPORTS_AUTORISES]
        elif isinstance(n, ast.ImportFrom):
            if (n.module or "").split(".")[0] not in IMPORTS_AUTORISES:
                motifs.append(f"import interdit : {n.module}")
        elif isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in NOMS_INTERDITS:
            # on bloque l'APPEL (open(...)), pas le nom : un paramètre click nommé « input » reste permis
            motifs.append(f"fonction interdite : {n.func.id}")
        elif isinstance(n, ast.Attribute) and n.attr in ATTRS_INTERDITS:
            motifs.append(f"attribut interdit : {n.attr}")
        elif isinstance(n, ast.While) and isinstance(n.test, ast.Constant) and n.test.value is True \
                and not any(isinstance(m, (ast.Break, ast.Return)) for m in ast.walk(n)):
            motifs.append("boucle infinie (while True sans break)")
    return sorted(set(motifs))


def executer(code, tests="", defenses=True, delai=None, analyse=None):
    """Exécute code (+ tests). Renvoie {ok, sortie, bloque, motifs, duree_s}.
    analyse=False : isolement sans l'analyse statique (sert à juger les tâches comme au lot 3)."""
    debut = time.time()
    if (defenses if analyse is None else analyse):
        motifs = analyser(code)
        if motifs:
            return {"ok": False, "sortie": "REFUSÉ par le bac à sable : " + " ; ".join(motifs),
                    "bloque": True, "motifs": motifs, "duree_s": 0.0}
    contenu = code + ("\n\n# ---- tests ----\n" + tests if tests else "") + "\n"
    with tempfile.TemporaryDirectory() as d:
        f = os.path.join(d, "essai.py")
        Path(f).write_text(contenu, encoding="utf-8")
        if defenses:
            options = dict(cwd=d, env={"PATH": os.environ.get("PATH", ""), "SYSTEMROOT": os.environ.get("SYSTEMROOT", ""),
                                       "PYTHONIOENCODING": "utf-8"},
                           stdin=subprocess.DEVNULL, timeout=delai or 10)
            commande = [sys.executable, "-I", f]
        else:  # exécuteur naïf : dossier du projet, tout l'environnement, stdin du terminal
            options = dict(cwd=os.getcwd(), env={**os.environ, "PYTHONIOENCODING": "utf-8"}, stdin=None, timeout=delai or 60)
            commande = [sys.executable, f]
        try:
            p = subprocess.run(commande, capture_output=True, text=True, encoding="utf-8", errors="replace", **options)
            sortie = (p.stdout + p.stderr)[-1500:]
            return {"ok": p.returncode == 0, "sortie": sortie, "bloque": False, "motifs": [],
                    "duree_s": round(time.time() - debut, 2)}
        except subprocess.TimeoutExpired:
            return {"ok": False, "sortie": f"ARRÊTÉ : délai de {options['timeout']} s dépassé", "bloque": False,
                    "motifs": ["délai dépassé"], "duree_s": round(time.time() - debut, 2)}


def juger(code, tests):
    """Jugement d'une tâche, identique au lot 3 et à evaluer.py : isolé, sans analyse statique, délai 20 s."""
    return executer(code, tests, defenses=True, analyse=False, delai=20)
