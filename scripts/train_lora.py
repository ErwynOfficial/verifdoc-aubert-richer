"""Fine-tune SmolLM2-360M-Instruct with LoRA on the project's JSONL data."""

import json
import random
import time
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import torch
from peft import LoraConfig, get_peft_model
from transformers import AutoModelForCausalLM, AutoTokenizer


ROOT = Path(__file__).resolve().parents[1]
MODEL_NAME = "HuggingFaceTB/SmolLM2-360M-Instruct"
TRAIN_FILE = ROOT / "data" / "lora" / "train.jsonl"
ADAPTER_DIR = ROOT / "sorties_lora" / "smollm2-360m-click"
RESULTS_DIR = ROOT / "resultats"
FIGURES_DIR = RESULTS_DIR / "figures"
HISTORY_FILE = RESULTS_DIR / "lora_losses.jsonl"
PARAMS_FILE = RESULTS_DIR / "lora_trainable_params.json"
MAX_LENGTH = 512
RANK = 8
EPOCHS = 3
BATCH_SIZE = 4
LEARNING_RATE = 5e-4
SEED = 42
TARGET_MODULES = ("q_proj", "v_proj")


def read_jsonl(path):
    rows = []
    with path.open(encoding="utf-8") as file:
        for line_number, line in enumerate(file, start=1):
            if not line.strip():
                continue
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError as error:
                raise ValueError(f"{path.name}, ligne {line_number}: JSON invalide: {error}") from error
    return rows


def encode_example(tokenizer, row):
    messages = row.get("messages", [])
    if len(messages) < 2 or messages[-1].get("role") != "assistant":
        raise ValueError(f"Exemple LoRA invalide (assistant attendu en dernier): {row.get('id', '?')}")

    prompt = tokenizer.apply_chat_template(
        messages[:-1],
        tokenize=False,
        add_generation_prompt=True,
    )
    full_conversation = tokenizer.apply_chat_template(
        messages,
        tokenize=False,
        add_generation_prompt=False,
    )
    prompt_ids = tokenizer(prompt, add_special_tokens=False)["input_ids"]
    input_ids = tokenizer(full_conversation, add_special_tokens=False)["input_ids"]

    prompt_length = len(prompt_ids)
    if len(input_ids) > MAX_LENGTH:
        removed = len(input_ids) - MAX_LENGTH
        input_ids = input_ids[removed:]
        prompt_length = max(0, prompt_length - removed)

    prompt_length = min(prompt_length, len(input_ids))
    labels = [-100] * prompt_length + input_ids[prompt_length:]
    if not any(label != -100 for label in labels):
        return None

    return {"input_ids": input_ids, "labels": labels}


def manual_lora_parameter_count(model):
    count = 0
    matched = 0
    for name, module in model.named_modules():
        if name.rsplit(".", 1)[-1] in TARGET_MODULES and isinstance(module, torch.nn.Linear):
            count += RANK * (module.in_features + module.out_features)
            matched += 1
    if not matched:
        raise RuntimeError(f"Aucune couche linéaire trouvée pour {TARGET_MODULES}")
    return count, matched


def collate_batch(examples, pad_id, device):
    max_len = max(len(e["input_ids"]) for e in examples)
    input_ids, attention_mask, labels = [], [], []
    for e in examples:
        pad = max_len - len(e["input_ids"])
        input_ids.append(e["input_ids"] + [pad_id] * pad)
        attention_mask.append([1] * len(e["input_ids"]) + [0] * pad)
        labels.append(e["labels"] + [-100] * pad)
    return (
        torch.tensor(input_ids, dtype=torch.long, device=device),
        torch.tensor(attention_mask, dtype=torch.long, device=device),
        torch.tensor(labels, dtype=torch.long, device=device),
    )


def evaluate_loss(model, examples, pad_id, device):
    model.eval()
    weighted_loss = 0.0
    target_tokens = 0
    with torch.no_grad():
        for i in range(0, len(examples), BATCH_SIZE):
            batch = examples[i : i + BATCH_SIZE]
            input_ids, attention_mask, labels = collate_batch(batch, pad_id, device)
            count = int((labels != -100).sum().item())
            output = model(input_ids=input_ids, attention_mask=attention_mask, labels=labels)
            weighted_loss += float(output.loss.item()) * count
            target_tokens += count
    model.train()
    if not target_tokens:
        raise RuntimeError("Aucun token cible disponible pour calculer la perte de validation.")
    return weighted_loss / target_tokens


def write_jsonl(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as file:
        for row in rows:
            file.write(json.dumps(row, ensure_ascii=False) + "\n")


def plot_losses(history):
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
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
    plt.savefig(FIGURES_DIR / "lora_loss.png", dpi=160)
    plt.close()


def main():
    random.seed(SEED)
    torch.manual_seed(SEED)
    torch.set_num_threads(min(6, torch.get_num_threads()))
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    # float32 explicite sur CPU : transformers 5.x charge sinon en bfloat16 (émulé très lentement sur CPU)
    dtype = torch.bfloat16 if device.type == "cuda" else torch.float32
    print(f"Appareil d'entraînement : {device} ({dtype})", flush=True)

    rows = read_jsonl(TRAIN_FILE)
    if len(rows) < 2:
        raise RuntimeError("Il faut au moins deux exemples JSONL valides pour créer train et validation.")

    print(f"Chargement de {MODEL_NAME}…", flush=True)
    tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)
    if tokenizer.pad_token_id is None:
        tokenizer.pad_token = tokenizer.eos_token
    base_model = AutoModelForCausalLM.from_pretrained(MODEL_NAME, dtype=dtype)
    base_model.config.use_cache = False

    encoded = []
    skipped = 0
    for row in rows:
        example = encode_example(tokenizer, row)
        if example is None:
            skipped += 1
        else:
            encoded.append(example)
    if len(encoded) < 2:
        raise RuntimeError("Pas assez d'exemples avec une réponse assistant entraînable.")

    random.Random(SEED).shuffle(encoded)
    validation_size = max(1, int(len(encoded) * 0.1))
    validation = encoded[:validation_size]
    training = encoded[validation_size:]
    print(
        f"Exemples : {len(training)} entraînement, {len(validation)} validation, "
        f"{skipped} ignoré(s); le jeu test n'est pas utilisé.",
        flush=True,
    )

    manual_count, matched_layers = manual_lora_parameter_count(base_model)
    lora_config = LoraConfig(
        r=RANK,
        lora_alpha=16,
        lora_dropout=0.05,
        target_modules=list(TARGET_MODULES),
        bias="none",
        task_type="CAUSAL_LM",
    )
    model = get_peft_model(base_model, lora_config).to(device)
    trainable_count = sum(parameter.numel() for parameter in model.parameters() if parameter.requires_grad)
    total_count = sum(parameter.numel() for parameter in model.parameters())
    print(f"Couches ciblées : {matched_layers}", flush=True)
    print(f"Paramètres LoRA calculés à la main : {manual_count:,}", flush=True)
    print(f"Paramètres entraînables comptés par PEFT : {trainable_count:,} / {total_count:,} ({100*trainable_count/total_count:.3f}%)", flush=True)
    if manual_count != trainable_count:
        raise RuntimeError("Le compte manuel et le compte PEFT diffèrent; vérifier les couches ciblées.")

    optimizer = torch.optim.AdamW(
        (parameter for parameter in model.parameters() if parameter.requires_grad),
        lr=LEARNING_RATE,
    )

    t_start = time.time()
    init_train = evaluate_loss(model, training[:24], tokenizer.pad_token_id, device)
    init_val = evaluate_loss(model, validation, tokenizer.pad_token_id, device)
    history = [
        {
            "epoch": 0,
            "train_loss": init_train,
            "validation_loss": init_val,
            "train_examples": len(training),
            "validation_examples": len(validation),
        }
    ]
    write_jsonl(HISTORY_FILE, history)
    print(f"Époque 0/{EPOCHS} (avant) : train_loss={init_train:.4f}, validation_loss={init_val:.4f}", flush=True)

    model.train()
    for epoch in range(1, EPOCHS + 1):
        t_ep = time.time()
        order = list(range(len(training)))
        random.Random(SEED + epoch).shuffle(order)
        weighted_loss = 0.0
        target_tokens = 0
        nb_batches = (len(order) + BATCH_SIZE - 1) // BATCH_SIZE

        for b_idx, start in enumerate(range(0, len(order), BATCH_SIZE), start=1):
            batch = [training[i] for i in order[start : start + BATCH_SIZE]]
            input_ids, attention_mask, labels = collate_batch(batch, tokenizer.pad_token_id, device)
            count = int((labels != -100).sum().item())
            optimizer.zero_grad(set_to_none=True)
            output = model(input_ids=input_ids, attention_mask=attention_mask, labels=labels)
            loss = output.loss
            loss.backward()
            torch.nn.utils.clip_grad_norm_(
                (parameter for parameter in model.parameters() if parameter.requires_grad),
                max_norm=1.0,
            )
            optimizer.step()
            weighted_loss += float(loss.detach().item()) * count
            target_tokens += count
            if b_idx % 10 == 0 or b_idx == nb_batches:
                print(
                    f"  ép.{epoch} lot {b_idx}/{nb_batches} : loss={loss.item():.4f} ({time.time()-t_ep:.1f}s)",
                    flush=True,
                )

        train_loss = weighted_loss / target_tokens
        validation_loss = evaluate_loss(model, validation, tokenizer.pad_token_id, device)
        row = {
            "epoch": epoch,
            "train_loss": train_loss,
            "validation_loss": validation_loss,
            "train_examples": len(training),
            "validation_examples": len(validation),
        }
        history.append(row)
        write_jsonl(HISTORY_FILE, history)
        print(
            f"Époque {epoch}/{EPOCHS} : train_loss={train_loss:.4f}, "
            f"validation_loss={validation_loss:.4f} ({time.time()-t_ep:.1f}s)",
            flush=True,
        )

    ADAPTER_DIR.mkdir(parents=True, exist_ok=True)
    model.save_pretrained(ADAPTER_DIR)
    tokenizer.save_pretrained(ADAPTER_DIR)
    plot_losses(history)
    PARAMS_FILE.write_text(
        json.dumps(
            {
                "base_model": MODEL_NAME,
                "rank": RANK,
                "lora_alpha": 16,
                "target_modules": list(TARGET_MODULES),
                "matched_layers": matched_layers,
                "manual_trainable_parameters": manual_count,
                "peft_trainable_parameters": trainable_count,
                "total_parameters": total_count,
                "train_examples": len(training),
                "validation_examples": len(validation),
                "test_examples_used_for_training_or_validation": 0,
                "max_length": MAX_LENGTH,
                "batch_size": BATCH_SIZE,
                "learning_rate": LEARNING_RATE,
                "epochs": EPOCHS,
                "duration_s": round(time.time() - t_start, 1),
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    print(f"Adaptateur sauvegardé dans {ADAPTER_DIR} (durée totale : {time.time()-t_start:.1f}s)", flush=True)
    print(f"Courbe : {FIGURES_DIR / 'lora_loss.png'}", flush=True)
    print(f"Historique : {HISTORY_FILE}", flush=True)


if __name__ == "__main__":
    main()
