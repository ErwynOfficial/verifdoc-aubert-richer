import json
from pathlib import Path

import torch
import torch.nn.functional as F
from transformers import AutoModelForCausalLM, AutoTokenizer

ROOT = Path(__file__).resolve().parent.parent
MODEL_NAME = "HuggingFaceTB/SmolLM2-135M"
MAX_TOKENS = 512
DEVICE = torch.device("cpu")

PAIRS = [
    ("click.command", "click.run_command"),
    ("click.option", "click.command_option"),
    ("click.argument", "click.position_argument"),
    ("click.group", "click.command_group"),
    ("click.Choice", "click.BoundedChoice"),
    ("click.IntRange", "click.IntegerRange"),
    ("click.FloatRange", "click.RealRange"),
    ("click.Path", "click.FilePath"),
    ("click.File", "click.OpenFile"),
    ("click.prompt", "click.ask_input"),
    ("click.confirm", "click.ask_confirmation"),
    ("click.echo", "click.write_message"),
    ("click.secho", "click.style_echo"),
    ("click.style", "click.text_style"),
    ("click.version_option", "click.show_version"),
    ("click.pass_context", "click.get_context"),
    ("click.ClickException", "click.ApplicationError"),
    ("click.BadParameter", "click.InvalidParameter"),
    ("click.ParameterSource", "click.ParameterOrigin"),
    ("click.DateTime", "click.DateRange"),
]


def read_jsonl(path):
    rows = []
    skipped = 0

    with path.open(encoding="utf-8") as file:
        for line in file:
            if not line.strip():
                continue
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                skipped += 1

    if skipped:
        print(f"Attention : {skipped} ligne(s) JSONL invalide(s) ignorée(s) dans {path.name}")

    return rows


def write_jsonl(path, rows):
    with path.open("w", encoding="utf-8") as file:
        for row in rows:
            file.write(json.dumps(row, ensure_ascii=False) + "\n")


print("Chargement du tokenizer et du modèle…")
tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)
model = AutoModelForCausalLM.from_pretrained(MODEL_NAME).to(DEVICE)
model.eval()


def score_text(text):
    encoded = tokenizer(
        text,
        return_tensors="pt",
        truncation=True,
        max_length=MAX_TOKENS,
    )
    input_ids = encoded["input_ids"].to(DEVICE)

    if input_ids.shape[1] < 2:
        return None

    with torch.no_grad():
        logits = model(input_ids).logits[:, :-1, :]
        labels = input_ids[:, 1:]
        loss_sum = F.cross_entropy(
            logits.reshape(-1, logits.shape[-1]),
            labels.reshape(-1),
            reduction="sum",
        )

    return labels.numel(), -float(loss_sum.item())


def continuation_logprob(prefix, candidate):
    prefix_ids = tokenizer(prefix, add_special_tokens=False)["input_ids"]
    full_ids = tokenizer(prefix + candidate, add_special_tokens=False)["input_ids"]

    start = len(prefix_ids)
    if len(full_ids) <= start:
        raise ValueError(f"Aucun token candidat à évaluer pour {candidate}")

    input_ids = torch.tensor([full_ids], dtype=torch.long, device=DEVICE)

    with torch.no_grad():
        logits = model(input_ids).logits[0]
        candidate_logits = logits[start - 1 : len(full_ids) - 1]
        candidate_ids = input_ids[0, start:]
        logprobs = F.log_softmax(candidate_logits, dim=-1)
        selected = logprobs.gather(1, candidate_ids.unsqueeze(1)).squeeze(1)

    return float(selected.sum().item())


corpus = read_jsonl(ROOT / "data" / "corpus" / "click.jsonl")
lora_train = read_jsonl(ROOT / "data" / "lora" / "train.jsonl")


def count_tokens(text):
    ids = tokenizer(
        text,
        truncation=True,
        max_length=MAX_TOKENS,
    )["input_ids"]
    return max(0, len(ids) - 1)


def take_until_5000(texts):
    selected = []
    total = 0

    for text in texts:
        if not text.strip():
            continue
        selected.append(text)
        total += count_tokens(text)
        if total >= 5000:
            break

    return selected, total


doc_candidates = [
    row.get("doc", "")
    for row in corpus
    if row.get("doc")
]

french_candidates = []
code_candidates = []

for row in lora_train:
    messages = row.get("messages", [])
    user_message = next(
        (m.get("content", "") for m in messages if m.get("role") == "user"),
        "",
    )
    assistant_message = next(
        (m.get("content", "") for m in messages if m.get("role") == "assistant"),
        "",
    )

    try:
        answer = json.loads(assistant_message)
    except json.JSONDecodeError:
        continue

    question = user_message.split("\nSources", 1)[0].strip()
    response = answer.get("reponse", "")
    french_text = "\n".join(part for part in (question, response) if part)
    if french_text:
        french_candidates.append(french_text)

    code = answer.get("code", "")
    if code.strip():
        code_candidates.append(code)

categories = []
for category, candidates in (
    ("docstrings", doc_candidates),
    ("francais", french_candidates),
    ("code", code_candidates),
):
    texts, token_total = take_until_5000(candidates)
    print(f"{category} : {token_total} tokens, {len(texts)} textes")
    if token_total < 5000:
        raise RuntimeError(
            f"Pas assez de tokens pour {category} : {token_total} (minimum 5000)"
        )
    categories.append((category, texts))

ppl_rows = []
for category, texts in categories:
    for text in texts:
        result = score_text(text)
        if result is None:
            continue
        token_count, logprob_sum = result
        ppl_rows.append({
            "modele": MODEL_NAME,
            "categorie": category,
            "nb_tokens": token_count,
            "somme_logprob": logprob_sum,
        })

result_dir = ROOT / "resultats"
result_dir.mkdir(exist_ok=True)
write_jsonl(result_dir / "ppl.jsonl", ppl_rows)

prefix = "Nom de l'API Click : "
pair_rows = []
for number, (true_name, fake_name) in enumerate(PAIRS, start=1):
    pair_rows.append({
        "modele": MODEL_NAME,
        "paire": f"P{number:02d}_{true_name}",
        "logprob_vrai": continuation_logprob(prefix, true_name),
        "logprob_faux": continuation_logprob(prefix, fake_name),
    })

write_jsonl(result_dir / "vrai_faux.jsonl", pair_rows)

print(f"Textes de perplexité écrits : {len(ppl_rows)}")
print(f"Paires vrai/inventé écrites : {len(pair_rows)}")
print("Fichiers créés dans resultats/")