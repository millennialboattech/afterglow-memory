"""Round 75: cross narrated line order with timestamp-to-color assignment."""
import hashlib
import itertools
import json
import re
from collections import Counter
from pathlib import Path

MODEL = Path(r"D:\qcr\EntropyDrivenAI\models")
NAMES = ("Pia", "Gail")
COLORS = ("red", "blue", "green")
CLOCKS = ("09:00", "15:00")
ASKS = ("at_09", "at_15", "first", "last")
LIMIT = 16


def emit(stage, **data):
    print(json.dumps(dict(stage=stage, **data), allow_nan=False), flush=True)


def cases():
    for name, (early, late) in itertools.product(NAMES, itertools.permutations(COLORS, 2)):
        chronological = [f"{clock} - {name} entered the {color} door."
                         for clock, color in zip(CLOCKS, (early, late))]
        for layout in ("ascending", "descending"):
            lines = chronological if layout == "ascending" else chronological[::-1]
            header = "[INST] The following visits took place on the same day. Reply with only the door color.\n"
            for ask, when in zip(ASKS, ("at 09:00", "at 15:00", "first", "last")):
                question = f"Which color door did {name} enter {when}?"
                yield dict(name=name, early=early, late=late, layout=layout, ask=ask,
                           gold=early if ask in ("at_09", "first") else late,
                           prompt=header + "\n".join(lines) + "\n" + question + " [/INST]")


def color_answer(text, ended):
    match = re.match(r"\s*(red|blue|green)\b", text, re.IGNORECASE | re.ASCII)
    if match and (ended or match.end() < len(text)):
        return match[1].lower()
    return "other"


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
            text = tok.decode(generated, skip_special_tokens=True, clean_up_tokenization_spaces=False)
            r.update(decoded=text, generated_ids=generated, stop="eos" if ended else "cap",
                     answer=color_answer(text, ended))
            emit("row", **r)
            rows.append(r)
    emit("summary", **summarize(rows))


if __name__ == "__main__":
    run()
