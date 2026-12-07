"""Round 73: paired first-word readout of unchanged synthetic ledgers."""
import hashlib
import itertools
import json
import re
from collections import Counter
from pathlib import Path

MODEL = Path(r"D:\qcr\EntropyDrivenAI\models")
COLORS = ("red", "blue", "green")
WORDS = COLORS + ("unknown",)
NAMES = ("Pia", "Gail")
FORMATS = ("letter", "word")
ORDERS = tuple(itertools.permutations(WORDS))
LIMIT = 8


def emit(stage, **fields):
    print(json.dumps(dict(stage=stage, **fields), allow_nan=False), flush=True)


def ledgers():
    yield from itertools.permutations(COLORS, 2)
    for color in COLORS:
        yield ("unknown", color)
        yield (color, "unknown")


def cases():
    for facts, order in itertools.product(ledgers(), ORDERS):
        lines = []
        for n, fact in zip(NAMES, facts):
            entry = "no door was recorded." if fact == "unknown" else f"entered the {fact} door."
            lines.append(f"Entry for {n}: {entry}")
        options = " / ".join(f"{code}: {word}" for code, word in zip("ABCD", order))
        for fmt, n in itertools.product(FORMATS, NAMES):
            instruction = "Reply with one letter." if fmt == "letter" else "Reply with one word."
            prompt = ("[INST] Read the travel ledger. Use the current entries. Choose unknown if the "
                      "current record does not establish the answer. " + instruction + "\n"
                      + "\n".join(lines) + f"\nWhich door did {n} actually enter?\n{options} [/INST]")
            yield dict(facts=facts, order=order, fmt=fmt, name=n, prompt=prompt)


def first_word(text, finished):
    """None = need more tokens. Empty = no qualifying leading word."""
    s = text.lstrip()
    if not s:
        return "" if finished else None
    match = re.match(r"[A-Za-z]+", s)
    if not match:
        return ""
    if match.end() == len(s) and not finished:
        return None
    return match.group()


def answer(word, fmt, order):
    if fmt == "letter" and word in tuple("ABCD"):
        return order["ABCD".index(word)]
    if fmt == "word" and word.lower() in WORDS:
        return word.lower()
    return "other"


def summarize(rows):
    values = {(tuple(r["facts"]), tuple(r["order"]), r["fmt"], r["name"]): r["answer"] for r in rows}
    if len(values) != 1152 or len(rows) != len(values):
        raise ValueError("missing or duplicate trials")
    counts = Counter()
    detail = []
    transitions = Counter()
    for facts in ledgers():
        arm = "missing" if "unknown" in facts else "known"
        hits = Counter()
        for order in ORDERS:
            pairs = {fmt: tuple(values[facts, order, fmt, n] for n in NAMES) for fmt in FORMATS}
            transitions[arm, pairs["letter"] == facts, pairs["word"] == facts] += 1
            for fmt, pair in pairs.items():
                hits[fmt] += int(pair == facts)
        for fmt in FORMATS:
            counts[arm, fmt] += int(hits[fmt] >= 13)
        detail.append(dict(facts=facts, correct_pairs=dict(hits)))
    gap = counts["known","word"] - counts["known","letter"]
    verdict = "WORD_BETTER" if gap >= 2 else "WORD_WORSE" if gap <= -2 else "WITHIN_MARGIN"
    return dict(ledgers=detail, passed={f"{a}_{f}": v for (a,f),v in counts.items()},
                transitions=[dict(arm=a, letter_correct=l, word_correct=w, n=v)
                             for (a,l,w),v in sorted(transitions.items())], gap=gap, verdict=verdict)


def run():
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    tok = AutoTokenizer.from_pretrained(MODEL, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(
        MODEL, local_files_only=True, torch_dtype=torch.bfloat16, device_map="auto").eval()
    device = model.get_input_embeddings().weight.device
    emit("setup", config_sha256=hashlib.sha256((MODEL/"config.json").read_bytes()).hexdigest(),
         dtype=str(model.dtype), limit=LIMIT, stop="EOS or first ASCII word boundary")
    rows = []
    with torch.inference_mode():
        for r in cases():
            prompt = r["prompt"]
            prefix = tok.encode(prompt, add_special_tokens=False)
            inputs = torch.tensor([[tok.bos_token_id] + prefix], device=device)
            cache = None
            generated = []
            text = ""
            word = None
            for step in range(LIMIT):
                out = model(input_ids=inputs, past_key_values=cache, use_cache=True)
                logits = out.logits[0,-1].float()
                if step == 0:
                    ids = []
                    for code in "ABCD":
                        full = tok.encode(prompt + " " + code, add_special_tokens=False)
                        if full[:-1] != prefix:
                            raise ValueError("letter continuation is not one token")
                        ids.append(full[-1])
                    if len(set(ids)) != 4:
                        raise ValueError("letter ids overlap")
                    r.update(ids_ABCD=ids, logits_ABCD=logits[ids].tolist())
                nxt = int(logits.argmax().item())
                generated.append(nxt)
                eos = nxt == tok.eos_token_id
                text = tok.decode(generated, skip_special_tokens=True, clean_up_tokenization_spaces=False)
                word = first_word(text, eos)
                if word is not None:
                    break
                cache = out.past_key_values
                inputs = torch.tensor([[nxt]], device=device)
            r.update(generated_ids=generated, decoded=text, first_word=word,
                     answer=answer(word or "", r["fmt"], r["order"]))
            emit("row", **r)
            rows.append(r)
    emit("summary", **summarize(rows))


if __name__ == "__main__":
    run()
