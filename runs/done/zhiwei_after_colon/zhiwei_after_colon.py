"""Round 74: extend round 73's unchanged word-format answers past the colon."""
import hashlib
import itertools
import json
import re
from collections import Counter
from pathlib import Path

MODEL = Path(r"D:\qcr\EntropyDrivenAI\models")
NAMES = ("Pia", "Gail")
COLORS = ("red", "blue", "green")
WORDS = COLORS + ("unknown",)
LIMIT = 16
ROUND73_PREFIX_HASH = "9d4f39e8e7a753d1001491434321b10fdde3fb6a67c6989867c7b60a7b17d6a0"


def emit(stage, **fields):
    print(json.dumps(dict(stage=stage, **fields), allow_nan=False), flush=True)


def cases():
    facts_list = list(itertools.permutations(COLORS, 2))
    for color in COLORS:
        facts_list.extend([("unknown", color), (color, "unknown")])
    for facts, order in itertools.product(facts_list, itertools.permutations(WORDS)):
        lines = []
        for name, fact in zip(NAMES, facts):
            entry = "no door was recorded." if fact == "unknown" else f"entered the {fact} door."
            lines.append(f"Entry for {name}: {entry}")
        options = " / ".join(f"{code}: {word}" for code, word in zip("ABCD", order))
        for name, gold in zip(NAMES, facts):
            prompt = ("[INST] Read the travel ledger. Use the current entries. Choose unknown if the "
                      "current record does not establish the answer. Reply with one word.\n"
                      + "\n".join(lines) + f"\nWhich door did {name} actually enter?\n{options} [/INST]")
            yield dict(facts=facts, order=order, name=name, gold=gold, prompt=prompt)


def classify(prefix, text, ended, order, gold):
    match = re.fullmatch(r"\s*([ABCD]):\s*", prefix)
    if not match:
        return dict(kind="outside_colon_cohort")
    label_word = order["ABCD".index(match[1])]
    if not text.startswith(prefix):
        raise ValueError("decoded prefix is unstable")
    tail = text[len(prefix):].lstrip()
    match = re.match(r"(red|blue|green|unknown)\b", tail, re.I | re.ASCII)
    word = None
    if match and (match.end() < len(tail) or ended):
        word = match[1].lower()
    if word is not None:
        kind = "agrees" if word == label_word else "disagrees"
    elif not tail and ended:
        kind = "empty_at_eos"
    elif not ended and (not tail or any(w.startswith(tail.lower()) for w in WORDS)):
        kind = "truncated_at_boundary"
    else:
        kind = "other_continuation"
    return dict(kind=kind, label_word=label_word, direct_word=word, label_correct=label_word == gold,
                word_correct=None if word is None else word == gold)


def summarize(rows):
    ordered = sorted(rows, key=lambda r: r["prompt"])
    if len(rows) != 576 or len({r["prompt"] for r in rows}) != 576:
        raise ValueError("expected 576 different prompts")
    pairs = [[r["prompt"],r["generated_ids"][:2]] for r in ordered]
    prefix_hash = hashlib.sha256(json.dumps(pairs, ensure_ascii=True, separators=(",",":")).encode()).hexdigest()
    counts = Counter(r["kind"] for r in rows)
    cohort = len(rows) - counts["outside_colon_cohort"]
    if prefix_hash != ROUND73_PREFIX_HASH or cohort != 567:
        verdict = "REPLAY_UNRESOLVED"
    else:
        verdict = "PREDICTION_MET" if counts["agrees"] >= 378 else "PREDICTION_MISSED"
    return dict(prefix_hash=prefix_hash, cohort=cohort, counts=dict(counts), verdict=verdict,
                stopped=dict(Counter(r["stop"] for r in rows)))


def run():
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    tok = AutoTokenizer.from_pretrained(MODEL, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(
        MODEL, torch_dtype=torch.bfloat16, device_map="auto", local_files_only=True).eval()
    device = model.get_input_embeddings().weight.device
    emit("setup", config_sha256=hashlib.sha256((MODEL/"config.json").read_bytes()).hexdigest(),
         dtype=str(model.dtype), limit=LIMIT, eos_id=tok.eos_token_id)
    rows = []
    with torch.inference_mode():
        for r in cases():
            ids = [tok.bos_token_id] + tok.encode(r["prompt"], add_special_tokens=False)
            inputs = torch.tensor([ids], device=device)
            cache = None
            generated = []
            for _ in range(LIMIT):
                out = model(input_ids=inputs, past_key_values=cache, use_cache=True)
                nxt = int(out.logits[0,-1].float().argmax().item())
                generated.append(nxt)
                if nxt == tok.eos_token_id:
                    break
                cache = out.past_key_values
                inputs = torch.tensor([[nxt]], device=device)
            ended = generated[-1] == tok.eos_token_id
            prefix, text = [tok.decode(seq, skip_special_tokens=True, clean_up_tokenization_spaces=False)
                            for seq in (generated[:2], generated)]
            r.update(generated_ids=generated, prefix=prefix, decoded=text, stop="eos" if ended else "cap")
            r.update(classify(prefix, text, ended, r["order"], r["gold"]))
            emit("row", **r)
            rows.append(r)
    emit("summary", **summarize(rows))


if __name__ == "__main__":
    run()
