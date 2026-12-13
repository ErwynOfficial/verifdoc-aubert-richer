"""Lot 3 — Évaluation avant/après LoRA sur les 30 exemples de data/lora/test.jsonl.

Produit `resultats/format.jsonl` au format attendu par `evaluer.py format` :
    {"id": "L01", "config": "avant_lora"|"apres_lora", "sortie": "<texte brut généré>"}

Usage :
    python scripts/eval_lora.py
    python evaluer.py format resultats/format.jsonl --bib click
"""
import json
import time
from pathlib import Path

import torch
from peft import PeftModel
from transformers import AutoModelForCausalLM, AutoTokenizer

ROOT = Path(__file__).resolve().parents[1]
MODEL_NAME = "HuggingFaceTB/SmolLM2-360M-Instruct"
TEST_FILE = ROOT / "data" / "lora" / "test.jsonl"
ADAPTER_DIR = ROOT / "sorties_lora" / "smollm2-360m-click"
OUT_FILE = ROOT / "resultats" / "format.jsonl"
MAX_NEW_TOKENS = 200
BATCH_SIZE = 5


def read_jsonl(path):
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def append_jsonl(path, row):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")


def evaluate_config(config_name, model, tokenizer, rows, device, done):
    model.eval()
    model.config.use_cache = True
    pending = [(f"L{idx:02d}", row) for idx, row in enumerate(rows, start=1) if (f"L{idx:02d}", config_name) not in done]
    for start in range(0, len(pending), BATCH_SIZE):
        batch = pending[start : start + BATCH_SIZE]
        prompts = [
            tokenizer.apply_chat_template(row["messages"][:-1], tokenize=False, add_generation_prompt=True)
            for _, row in batch
        ]
        inputs = tokenizer(prompts, return_tensors="pt", padding=True).to(device)
        prompt_len = inputs["input_ids"].shape[1]
        t0 = time.time()
        with torch.no_grad():
            output_ids = model.generate(
                **inputs,
                max_new_tokens=MAX_NEW_TOKENS,
                do_sample=False,
                pad_token_id=tokenizer.pad_token_id,
                use_cache=True,
            )
        dt = round((time.time() - t0) / len(batch), 2)
        for i, (ex_id, _) in enumerate(batch):
            gen_ids = output_ids[i, prompt_len:]
            text = tokenizer.decode(gen_ids, skip_special_tokens=True).strip()
            append_jsonl(
                OUT_FILE,
                {
                    "id": ex_id,
                    "config": config_name,
                    "sortie": text,
                    "latence_s": dt,
                },
            )
            ok_json = False
            try:
                obj = json.loads(text)
                ok_json = isinstance(obj, dict) and all(k in obj for k in ("reponse", "symboles", "code"))
            except Exception:
                pass
            print(f"[{config_name}] {ex_id}/{len(rows)} : json_ok={ok_json} ({dt} s/ex)", flush=True)


def main():
    torch.set_num_threads(min(6, torch.get_num_threads()))
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    dtype = torch.bfloat16 if device.type == "cuda" else torch.float32
    rows = read_jsonl(TEST_FILE)
    done = {(r["id"], r["config"]) for r in read_jsonl(OUT_FILE)}

    tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)
    tokenizer.padding_side = "left"
    if tokenizer.pad_token_id is None:
        tokenizer.pad_token = tokenizer.eos_token
    base_model = AutoModelForCausalLM.from_pretrained(MODEL_NAME, dtype=dtype).to(device)

    need_before = any((f"L{i:02d}", "avant_lora") not in done for i in range(1, len(rows) + 1))
    if need_before:
        print("=== Évaluation AVANT LoRA (modèle de base) ===", flush=True)
        evaluate_config("avant_lora", base_model, tokenizer, rows, device, done)

    need_after = any((f"L{i:02d}", "apres_lora") not in done for i in range(1, len(rows) + 1))
    if need_after:
        if not ADAPTER_DIR.exists():
            raise FileNotFoundError(f"Adaptateur introuvable : {ADAPTER_DIR}. Lancer scripts/train_lora.py d'abord.")
        print("=== Évaluation APRÈS LoRA (adaptateur PEFT) ===", flush=True)
        lora_model = PeftModel.from_pretrained(base_model, ADAPTER_DIR).to(device)
        evaluate_config("apres_lora", lora_model, tokenizer, rows, device, done)

    print(f"Terminé : {OUT_FILE}", flush=True)
    print("Évaluation : python evaluer.py format resultats/format.jsonl --bib click", flush=True)


if __name__ == "__main__":
    main()
