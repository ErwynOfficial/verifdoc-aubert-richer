## Lot 3 — Quantification (qwen3:1.7b, T = 0, 15 tâches × 5 essais, même machine)

| Modèle | pass@1 | pass@5 | pass^5 | Débit moy. (tok/s) | Latence méd. (s) | Poids théoriques | Mémoire mesurée (Ollama) |
|---|---:|---:|---:|---:|---:|---|---|
| qwen3:1.7b (Q4_K_M) | 0.000 | 0.000 | 0.000 | 72.73 | 3.21 | ~0,96 Go (1,7e9 × 4,5 b / 8) | 1,7 Go |
| qwen3:1.7b-q8_0 (Q8_0) | 0.067 | 0.067 | 0.067 | 53.11 | 3.57 | ~1,70 Go (1,7e9 × 8 b / 8) | 2,4 Go |

L'écart entre le calcul théorique des poids seuls et la mémoire occupée (~0,7 Go) correspond au cache KV, aux buffers d'activation et au moteur Ollama.
