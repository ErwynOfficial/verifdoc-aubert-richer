"""Lot 3 — Courbe température (pass@1, pass@5) et tableau quantification (Q4_K_M vs Q8_0).

Lit uniquement les fichiers bruts de `resultats/` (aucun appel Ollama).
Appelé par `scripts/reproduire.py --rapide`.

Sorties :
    resultats/figures/temperature.png
    resultats/tableaux/quantification.md
"""
import json
import math
import statistics
from collections import defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
TACHES_PATH = ROOT / "resultats" / "taches.jsonl"
Q4_DEBIT_PATH = ROOT / "resultats" / "taches_q4_debit.jsonl"
Q8_DEBIT_PATH = ROOT / "resultats" / "taches_q8_debit.jsonl"
FIG_TEMP = ROOT / "resultats" / "figures" / "temperature.png"
TAB_QUANT = ROOT / "resultats" / "tableaux" / "quantification.md"


def lire_jsonl(path):
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]


def pass_at_k(n, c, k):
    if n < k:
        return float("nan")
    return 1.0 - math.comb(n - c, k) / math.comb(n, k)


def pass_hat_k(n, c, k):
    if n < k:
        return float("nan")
    return math.comb(c, k) / math.comb(n, k)


def tracer_temperature():
    rows = lire_jsonl(TACHES_PATH)
    configs = [
        (0.0, "llm_seul_T0.0"),
        (0.4, "llm_seul_T0.4"),
        (0.8, "llm_seul_T0.8"),
        (1.2, "llm_seul_T1.2"),
    ]
    ts, p1s, p5s, distincts = [], [], [], []
    for t_val, conf in configs:
        by_tid = defaultdict(list)
        for r in rows:
            if r.get("config") == conf:
                by_tid[r["tid"]].append(r)
        if not by_tid:
            continue
        p1, p5, dist = [], [], []
        for essais in by_tid.values():
            n = len(essais)
            c = sum(1 for e in essais if e.get("reussi"))
            p1.append(c / n)
            p5.append(pass_at_k(n, c, 5))
            dist.append(len({(e.get("code") or "").strip() for e in essais}))
        ts.append(t_val)
        p1s.append(statistics.mean(p1))
        p5s.append(statistics.mean(p5))
        distincts.append(statistics.mean(dist))

    FIG_TEMP.parent.mkdir(parents=True, exist_ok=True)
    fig, ax1 = plt.subplots(figsize=(7.2, 4.0))
    ax1.plot(ts, p1s, marker="o", linewidth=2, color="#2a6f97", label="pass@1")
    ax1.plot(ts, p5s, marker="s", linewidth=2, color="#c8553d", label="pass@5")
    ax1.set_xticks(ts)
    ax1.set_ylim(-0.005, 0.10)
    ax1.set_xlabel("Température T")
    ax1.set_ylabel("Taux de réussite (0 à 1)")
    ax1.set_title("LLM seul (qwen3:1.7b Q4_K_M) : pass@1, pass@5 et diversité selon T")
    ax1.grid(True, alpha=0.3)

    ax2 = ax1.twinx()
    ax2.plot(ts, distincts, marker="^", linewidth=1.8, linestyle="--", color="#6a994e", label="Codes distincts / 5")
    ax2.set_ylim(0, 5.5)
    ax2.set_ylabel("Codes distincts moyens (sur 5 essais)", color="#6a994e")
    ax2.tick_params(axis="y", labelcolor="#6a994e")

    h1, l1 = ax1.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    ax1.legend(h1 + h2, l1 + l2, loc="upper left", fontsize=8.5)
    fig.tight_layout()
    fig.savefig(FIG_TEMP, dpi=160)
    plt.close(fig)
    print(f"Courbe enregistrée : {FIG_TEMP}")


def tableau_quantification():
    if not (Q4_DEBIT_PATH.exists() and Q8_DEBIT_PATH.exists()):
        return
    entrees = [
        ("qwen3:1.7b (Q4_K_M)", Q4_DEBIT_PATH, "~0,96 Go (1,7e9 × 4,5 b / 8)", "1,7 Go"),
        ("qwen3:1.7b-q8_0 (Q8_0)", Q8_DEBIT_PATH, "~1,70 Go (1,7e9 × 8 b / 8)", "2,4 Go"),
    ]
    lignes = [
        "## Lot 3 — Quantification (qwen3:1.7b, T = 0, 15 tâches × 5 essais, même machine)",
        "",
        "| Modèle | pass@1 | pass@5 | pass^5 | Débit moy. (tok/s) | Latence méd. (s) | Poids théoriques | Mémoire mesurée (Ollama) |",
        "|---|---:|---:|---:|---:|---:|---|---|",
    ]
    for nom, path, theo, mem in entrees:
        rows = lire_jsonl(path)
        by_tid = defaultdict(list)
        for r in rows:
            by_tid[r["tid"]].append(r)
        p1 = statistics.mean(sum(e["reussi"] for e in v) / len(v) for v in by_tid.values())
        p5 = statistics.mean(pass_at_k(len(v), sum(e["reussi"] for e in v), 5) for v in by_tid.values())
        ph5 = statistics.mean(pass_hat_k(len(v), sum(e["reussi"] for e in v), 5) for v in by_tid.values())
        deb = statistics.mean(r["debit_tokens_s"] for r in rows if "debit_tokens_s" in r)
        lat = statistics.median(r["latence_s"] for r in rows)
        lignes.append(f"| {nom} | {p1:.3f} | {p5:.3f} | {ph5:.3f} | {deb:.2f} | {lat:.2f} | {theo} | {mem} |")
    lignes.append("")
    lignes.append(
        "L'écart entre le calcul théorique des poids seuls et la mémoire occupée (~0,7 Go) "
        "correspond au cache KV, aux buffers d'activation et au moteur Ollama."
    )
    TAB_QUANT.parent.mkdir(parents=True, exist_ok=True)
    TAB_QUANT.write_text("\n".join(lignes) + "\n", encoding="utf-8")
    print(f"Tableau enregistré : {TAB_QUANT}")


def tracer_lora_loss():
    hist_path = ROOT / "resultats" / "lora_losses.jsonl"
    if not hist_path.exists():
        return
    history = lire_jsonl(hist_path)
    if not history:
        return
    fig_path = ROOT / "resultats" / "figures" / "lora_loss.png"
    fig_path.parent.mkdir(parents=True, exist_ok=True)
    epochs = [row["epoch"] for row in history]
    plt.figure(figsize=(7, 4))
    plt.plot(epochs, [row["train_loss"] for row in history], marker="o", linewidth=2, label="Entraînement")
    plt.plot(epochs, [row["validation_loss"] for row in history], marker="s", linewidth=2, label="Validation")
    plt.xlabel("Époque")
    plt.ylabel("Perte (entropie croisée, nats/token)")
    plt.title("SmolLM2-360M-Instruct — adaptation LoRA (r = 8, q_proj / v_proj)")
    plt.xticks(epochs)
    plt.grid(True, alpha=0.3)
    plt.legend()
    plt.tight_layout()
    plt.savefig(fig_path, dpi=160)
    plt.close()
    print(f"Courbe enregistrée : {fig_path}")


if __name__ == "__main__":
    tracer_temperature()
    tableau_quantification()
    tracer_lora_loss()
