"""Fine-tune SmolLM2-360M-Instruct with LoRA on the project's JSONL data."""

import json
import math
import random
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
LEARNING_RATE = 2e-4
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


def batch_tensors(example, device):
    input_ids = torch.tensor([example["input_ids"]], dtype=torch.long, device=device)
    labels = torch.tensor([example["labels"]], dtype=torch.long, device=device)
    attention_mask = torch.ones_like(input_ids)
    return input_ids, attention_mask, labels


def evaluate_loss(model, examples, device):
    model.eval()
    weighted_loss = 0.0
    target_tokens = 0
    with torch.no_grad():
        for example in examples:
            input_ids, attention_mask, labels = batch_tensors(example, device)
            count = int((labels != -100).sum().item())
            output = model(input_ids=input_ids, attention_mask=attention_mask, labels=labels)
            weighted_loss += float(output.loss.item()) * count
            target_tokens += count
    model.train()
    if not target_tokens:
        raise RuntimeError("Aucun token cible disponible pour calculer la perte de validation.")
    return weighted_loss / target_tokens


def write_jsonl(path, rows):
    with path.open("w", encoding="utf-8") as file:
        for row in rows:
            file.write(json.dumps(row, ensure_ascii=False) + "\n")


def plot_losses(history):
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    epochs = [row["epoch"] for row in history]
    plt.figure(figsize=(7, 4))
    plt.plot(epochs, [row["train_loss"] for row in history], marker="o", label="Entraînement")
    plt.plot(epochs, [row["validation_loss"] for row in history], marker="o", label="Validation")
    plt.xlabel("Époque")
    plt.ylabel("Perte (cross-entropy)")
    plt.title("SmolLM2-360M-Instruct — adaptation LoRA")
    plt.xticks(epochs)
    plt.grid(True, alpha=0.3)
    plt.legend()
    plt.tight_layout()
    plt.savefig(FIGURES_DIR / "lora_loss.png", dpi=160)
    plt.close()


def main():
    random.seed(SEED)
    torch.manual_seed(SEED)
    torch.set_num_threads(min(4, torch.get_num_threads()))
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"Appareil d'entraînement : {device}")

    rows = read_jsonl(TRAIN_FILE)
    if len(rows) < 2:
        raise RuntimeError("Il faut au moins deux exemples JSONL valides pour créer train et validation.")

    print(f"Chargement de {MODEL_NAME} (le téléchargement initial peut prendre quelques minutes)…")
    tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)
    base_model = AutoModelForCausalLM.from_pretrained(MODEL_NAME)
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
        f"{skipped} ignoré(s); le jeu test n'est pas utilisé."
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
    print(f"Couches ciblées : {matched_layers}")
    print(f"Paramètres LoRA calculés à la main : {manual_count:,}")
    print(f"Paramètres entraînables comptés par PEFT : {trainable_count:,}")
    model.print_trainable_parameters()
    if manual_count != trainable_count:
        raise RuntimeError("Le compte manuel et le compte PEFT diffèrent; vérifier les couches ciblées.")

    optimizer = torch.optim.AdamW(
        (parameter for parameter in model.parameters() if parameter.requires_grad),
        lr=LEARNING_RATE,
    )
    history = []
    model.train()
    for epoch in range(1, EPOCHS + 1):
        order = list(range(len(training)))
        random.Random(SEED + epoch).shuffle(order)
        weighted_loss = 0.0
        target_tokens = 0

        for index in order:
            input_ids, attention_mask, labels = batch_tensors(training[index], device)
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

        train_loss = weighted_loss / target_tokens
        validation_loss = evaluate_loss(model, validation, device)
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
            f"validation_loss={validation_loss:.4f}"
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
                "target_modules": list(TARGET_MODULES),
                "matched_layers": matched_layers,
                "manual_trainable_parameters": manual_count,
                "peft_trainable_parameters": trainable_count,
                "train_examples": len(training),
                "validation_examples": len(validation),
                "test_examples_used_for_training_or_validation": 0,
                "max_length": MAX_LENGTH,
                "epochs": EPOCHS,
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    print(f"Adaptateur sauvegardé dans {ADAPTER_DIR}")
    print(f"Courbe : {FIGURES_DIR / 'lora_loss.png'}")
    print(f"Historique : {HISTORY_FILE}")


if __name__ == "__main__":
    main()
