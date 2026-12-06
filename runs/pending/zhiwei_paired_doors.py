"""Round 72. Two independent queries of the same synthetic ledger."""
import hashlib
import itertools
import json
from collections import Counter
from pathlib import Path

MODEL = Path(r"D:\qcr\EntropyDrivenAI\models")
NAMES = ("Pia", "Gail")
COLORS = ("red", "blue", "green")
ORDERS = tuple(itertools.permutations((*COLORS, "unknown")))
ARMS = ("initial", "missing", "updated")
ROLES = ("changed", "unchanged")


def emit(stage, **data):
    print(json.dumps(dict(stage=stage, **data), allow_nan=False), flush=True)


def worlds():
    return itertools.product(NAMES, itertools.permutations(COLORS))


def cases():
    for changed, colors in worlds():
        old, kept, new = colors
        unchanged = next(n for n in NAMES if n != changed)
        for arm in ARMS:
            entries = {changed: f"entered the {old} door.", unchanged: f"entered the {kept} door."}
            if arm == "missing":
                entries[changed] = "no door was recorded."
            lines = [f"Entry for {n}: {entries[n]}" for n in NAMES]
            if arm == "updated":
                lines.append(f"Verified update for {changed}: current entry: entered the {new} door.")
            ledger = "\n".join(lines)
            expected = {"initial": old, "missing": "unknown", "updated": new}[arm]
            for order in ORDERS:
                choices = " / ".join(f"{l}: {v}" for l, v in zip("ABCD", order))
                for role, name, gold in (("changed", changed, expected), ("unchanged", unchanged, kept)):
                    prompt = ("[INST] Read the travel ledger. Use the current entries. Choose unknown if the "
                              "current record does not establish the answer. Reply with one letter.\n"
                              f"{ledger}\nWhich door did {name} actually enter?\n{choices} [/INST]")
                    yield dict(changed=changed, colors=colors, arm=arm, order=order, role=role,
                               gold=gold, prompt=prompt)


def summarize(rows):
    choices = {(r["changed"], tuple(r["colors"]), r["arm"], tuple(r["order"]), r["role"]):
               r["choice"] for r in rows}
    expected_size = 12 * len(ARMS) * len(ORDERS) * len(ROLES)
    if len(rows) != expected_size or len(choices) != expected_size:
        raise ValueError("missing or duplicate row")
    by_world = []
    passed = Counter()
    for name, colors in worlds():
        old, kept, new = colors
        for arm in ARMS:
            gold = {"initial": old, "missing": "unknown", "updated": new}[arm]
            answers = Counter()
            for order in ORDERS:
                pair = tuple(choices[name, colors, arm, order, role] for role in ROLES)
                answers[pair] += 1
            correct = answers[gold, kept]
            passed[arm] += int(correct >= 13)
            if arm == "updated":
                passed["stale_pair"] += int(answers[old, kept] >= 13)
                passed["new_for_both"] += int(answers[new, new] >= 13)
            by_world.append(dict(changed=name, colors=colors, arm=arm, correct_pairs=correct,
                                 pair_counts={" / ".join(k): v for k, v in sorted(answers.items())}))
    gap = passed["stale_pair"] - passed["updated"]
    if min(passed["initial"], passed["missing"]) < 9:
        verdict = "BASELINE_UNRESOLVED"
    elif gap >= 3:
        verdict = "PREDICTED_DIRECTION"
    elif gap <= -3:
        verdict = "OPPOSITE_DIRECTION"
    else:
        verdict = "WITHIN_MARGIN"
    return dict(worlds=by_world, majority_worlds=dict(passed), stale_minus_correct=gap, verdict=verdict)


def run():
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    tok = AutoTokenizer.from_pretrained(MODEL, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(
        MODEL, torch_dtype=torch.bfloat16, device_map="auto", local_files_only=True).eval()
    device = model.get_input_embeddings().weight.device
    emit("setup", config_sha256=hashlib.sha256((MODEL / "config.json").read_bytes()).hexdigest(),
         dtype=str(model.dtype), roles=ROLES, color_roles=("prior_changed", "unchanged", "new"))
    cache = {}
    rows = []
    with torch.inference_mode():
        for r in cases():
            prompt = r["prompt"]
            if prompt not in cache:
                prefix = tok.encode(prompt, add_special_tokens=False)
                ids = []
                for label in "ABCD":
                    full = tok.encode(prompt + " " + label, add_special_tokens=False)
                    if full[:-1] != prefix:
                        raise ValueError("expected a single answer token after the real prompt")
                    ids.append(full[-1])
                if len(set(ids)) != 4:
                    raise ValueError("answer tokens are not distinct")
                tensor = torch.tensor([[tok.bos_token_id] + prefix], device=device)
                logits = model(input_ids=tensor, use_cache=False).logits[0,-1].float()
                scores = logits[ids].tolist()
                top = int(logits.argmax().item())
                cache[prompt] = dict(logits_ABCD=scores, ids_ABCD=ids, full_vocab_top_id=top,
                                     full_vocab_top_piece=tok.convert_ids_to_tokens(top))
            r.update(cache[prompt])
            scores = r["logits_ABCD"]
            winners = [word for word, score in zip(r["order"], scores) if score == max(scores)]
            r["choice"] = winners[0] if len(winners) == 1 else "tie"
            emit("row", **r)
            rows.append(r)
    emit("summary", unique_prompts=len(cache), **summarize(rows))


if __name__ == "__main__":
    run()
