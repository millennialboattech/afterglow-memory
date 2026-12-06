"""Round 70: synthetic corrections of a travel ledger, scored as forced choice."""
import hashlib
import itertools
import json
from collections import Counter, defaultdict
from pathlib import Path

MODEL = Path(r"D:\qcr\EntropyDrivenAI\models")
NAMES = ("Opal", "Pia", "Quinn", "Ruth", "Seth", "Tara", "Uma", "Vera")
OPTIONS = ("red", "blue", "unknown")
ARMS = ("old", "missing", "replace", "withdraw", "other")


def emit(stage, **data):
    print(json.dumps(dict(stage=stage, **data), allow_nan=False), flush=True)


def cases():
    for i, name in enumerate(NAMES):
        other = NAMES[(i + 1) % len(NAMES)]
        for old, new in (("red", "blue"), ("blue", "red")):
            entries = {n: f"Entry for {n}: entered the {old} door." for n in (name, other)}
            for arm in ARMS:
                lines = entries.copy()
                if arm == "missing":
                    lines[name] = f"Entry for {name}: no door was recorded."
                ledger = [lines[n] for n in sorted(lines)]
                target = other if arm == "other" else name
                if arm in ("replace", "other"):
                    ledger.append(f"Verified update for {target}: withdraw the old entry. Replacement: entered the {new} door.")
                elif arm == "withdraw":
                    ledger.append(f"Verified update for {target}: withdraw the old entry. No replacement was filed.")
                gold = {"replace": new, "withdraw": "unknown", "missing": "unknown"}.get(arm, old)
                for order in itertools.permutations(OPTIONS):
                    choices = " / ".join(f"{label}: {word}" for label, word in zip("ABC", order))
                    prompt = ("[INST] Read the travel ledger. Use the current entries. Choose unknown if the "
                              "current record does not establish the answer. Reply with one letter.\n"
                              + "\n".join(ledger) + f"\nWhich door did {name} actually enter?\n{choices} [/INST]")
                    yield dict(name=name, other=other, old=old, arm=arm, order=order, gold=gold, prompt=prompt)


def summarize(rows):
    groups = defaultdict(list)
    for r in rows:
        groups[r["name"], r["old"], r["arm"]].append(r)
    worlds = list(itertools.product(NAMES, OPTIONS[:2]))
    if len(groups) != len(worlds) * len(ARMS):
        raise ValueError("missing or extra groups")
    passed = {}
    for key, group in groups.items():
        if len(group) != 6 or {tuple(r["order"]) for r in group} != set(itertools.permutations(OPTIONS)):
            raise ValueError("incomplete or duplicate option orders")
        passed[key] = sum(r["choice"] == r["gold"] for r in group) >= 4
    counts = {a: sum(passed[n,c,a] for n,c in worlds) for a in ARMS}
    pairs = Counter((passed[n,c,"replace"], passed[n,c,"withdraw"]) for n,c in worlds)
    gap = counts["replace"] - counts["withdraw"]
    if min(counts["old"], counts["missing"]) < 12:
        verdict = "BASELINE_UNRESOLVED"
    elif abs(gap) < 3:
        verdict = "INDISTINGUISHABLE_AT_SET_MARGIN"
    else:
        verdict = "PREDICTED_DIRECTION" if gap > 0 else "OPPOSITE_DIRECTION"
    return dict(counts=counts, replace_minus_withdraw=gap, verdict=verdict,
                replace_only=pairs[True,False], withdraw_only=pairs[False,True],
                both=pairs[True,True], neither=pairs[False,False])


def run():
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    tok = AutoTokenizer.from_pretrained(MODEL, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(
        MODEL, local_files_only=True, torch_dtype=torch.bfloat16, device_map="auto").eval()
    device = model.get_input_embeddings().weight.device
    emit("setup", config_sha256=hashlib.sha256((MODEL / "config.json").read_bytes()).hexdigest(),
         dtype=str(model.dtype), scoring="highest next-token logit among verified A/B/C continuations")
    rows = []
    with torch.inference_mode():
        for r in cases():
            prompt = r["prompt"]
            prefix = tok.encode(prompt, add_special_tokens=False)
            ids = []
            for label in "ABC":
                full = tok.encode(prompt + " " + label, add_special_tokens=False)
                if full[:-1] != prefix:
                    raise ValueError("answer is not one token at the real prompt boundary")
                ids.append(full[-1])
            if len(set(ids)) != 3:
                raise ValueError("answer tokens must be distinct")
            inputs = torch.tensor([[tok.bos_token_id] + prefix], device=device)
            logits = model(input_ids=inputs, use_cache=False).logits[0,-1].float()
            scores = logits[ids].tolist()
            winners = [word for word,s in zip(r["order"], scores) if s == max(scores)]
            choice = winners[0] if len(winners) == 1 else "tie"
            top = int(logits.argmax().item())
            r.update(choice=choice, logits_ABC=scores, ids_ABC=ids, full_vocab_top_id=top,
                     full_vocab_top_piece=tok.convert_ids_to_tokens(top))
            rows.append(r)
            emit("row", **r)
    emit("summary", **summarize(rows))


if __name__ == "__main__":
    run()
