"""Round 76: rerun old clocks and test same-hour timestamps using a fixed whole-answer grammar."""
import hashlib
import itertools
import json
import re
from collections import Counter
from pathlib import Path

MODEL = Path(r"D:\qcr\EntropyDrivenAI\models")
NAMES = ("Pia", "Gail")
COLORS = ("red", "blue", "green")
CLOCKS = {"reference": ("09:00", "15:00"), "minutes": ("09:10", "09:45")}
ASKS = ("at_early", "at_late", "first", "last")
REFERENCE_HASH = "70aae09e680acf127d94f754f8731b5d2b91ba64bd61844f726fafc502b1cf7e"
LIMIT = 16


def emit(stage, **data):
    print(json.dumps(dict(stage=stage, **data), allow_nan=False), flush=True)


def cases(condition):
    clocks = CLOCKS[condition]
    for name, (early, late) in itertools.product(NAMES, itertools.permutations(COLORS, 2)):
        chronological = [f"{clock} - {name} entered the {color} door."
                         for clock, color in zip(clocks, (early, late))]
        for layout in ("ascending", "descending"):
            lines = chronological if layout == "ascending" else chronological[::-1]
            header = "[INST] The following visits took place on the same day. Reply with only the door color.\n"
            for ask, when in zip(ASKS, (f"at {clocks[0]}", f"at {clocks[1]}", "first", "last")):
                question = f"Which color door did {name} enter {when}?"
                yield dict(condition=condition, name=name, early=early, late=late, layout=layout, ask=ask, when=when,
                           gold=early if ask in ("at_early", "first") else late,
                           prompt=header + "\n".join(lines) + "\n" + question + " [/INST]")


def color_answer(text, ended, name, when):
    if not ended:
        return "cap", "other"
    text = text.strip()
    color = r"(red|blue|green)"
    match = re.fullmatch(color + r"\.?", text, re.I | re.ASCII)
    if match:
        return "short", match[1].lower()
    sentence = re.escape(name) + " entered the " + color + " door " + re.escape(when) + r"\.?"
    match = re.fullmatch(sentence, text, re.I | re.ASCII)
    if match:
        return "sentence", match[1].lower()
    return "other_form", "other"


def summarize(rows):
    outputs = {(r["name"], r["early"], r["late"], r["layout"], r["ask"]): r["answer"] for r in rows}
    if len(outputs) != 96 or len(rows) != len(outputs):
        raise ValueError("missing or duplicate rows")
    totals = Counter()
    patterns = Counter()
    blocks = []
    for name, colors in itertools.product(NAMES, itertools.combinations(COLORS, 2)):
        reverse_clock = []
        reverse_lines = []
        for early, late in itertools.permutations(colors):
            for layout in ("ascending", "descending"):
                answers = [outputs[name,early,late,layout,ask] for ask in ASKS]
                truth = [early, late]
                totals[layout + "_lookup"] += int(answers[:2] == truth)
                pair = answers[2:]
                totals[layout + "_sequence"] += int(pair == truth)
                if layout == "descending":
                    reverse_clock.append(pair == truth)
                    reverse_lines.append(pair == truth[::-1])
                    if pair == truth:
                        pattern = "clock_order"
                    elif pair == truth[::-1]:
                        pattern = "line_order"
                    elif pair[0] == pair[1] and pair[0] in truth:
                        pattern = "repeats_one_event"
                    else:
                        pattern = "other_pair"
                    patterns[pattern] += 1
        blocks.append(dict(name=name, colors=colors, clock_both_assignments=all(reverse_clock),
                           lines_both_assignments=all(reverse_lines)))
    count = sum(b["clock_both_assignments"] for b in blocks)
    if min(totals["ascending_lookup"], totals["descending_lookup"], totals["ascending_sequence"]) < 9:
        verdict = "BASELINE_UNRESOLVED"
    else:
        verdict = "PREDICTION_MET" if count >= 4 else "PREDICTION_MISSED"
    return dict(totals=dict(totals), reverse_patterns=dict(patterns), blocks=blocks,
                clock_blocks=count, verdict=verdict)


def run():
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    tok = AutoTokenizer.from_pretrained(MODEL, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(
        MODEL, torch_dtype=torch.bfloat16, device_map="auto", local_files_only=True).eval()
    device = model.get_input_embeddings().weight.device
    emit("setup", config_sha256=hashlib.sha256((MODEL/"config.json").read_bytes()).hexdigest(),
         dtype=str(model.dtype), eos=tok.eos_token_id, limit=LIMIT)
    rows = []
    with torch.inference_mode():
        for r in itertools.chain.from_iterable(cases(c) for c in CLOCKS):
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
            text = tok.decode(generated, skip_special_tokens=True, clean_up_tokenization_spaces=False)
            form, answer = color_answer(text, ended, r["name"], r["when"])
            r.update(decoded=text, generated_ids=generated, stop="eos" if ended else "cap",
                     form=form, answer=answer)
            emit("row", **r)
            rows.append(r)
    emit("summary", **compare(rows))


def compare(rows):
    if len(rows) != 192:
        raise ValueError("expected 192 rows")
    groups = {c: [r for r in rows if r["condition"] == c] for c in CLOCKS}
    replay = sorted([r["prompt"], r["generated_ids"], r["decoded"], r["stop"]]
                    for r in groups["reference"])
    digest = hashlib.sha256(json.dumps(replay, ensure_ascii=True, separators=(",", ":")).encode()).hexdigest()
    results = {c: summarize(group) for c, group in groups.items()}
    verdict = results["minutes"]["verdict"] if digest == REFERENCE_HASH else "REPLAY_UNRESOLVED"
    return dict(replay_hash=digest, conditions=results, verdict=verdict)


if __name__ == "__main__":
    run()
