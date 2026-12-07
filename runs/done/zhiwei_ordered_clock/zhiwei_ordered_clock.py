"""Round 77: separate reporting an ordered timestamp from reporting its event color."""
import hashlib
import itertools
import json
import re
from pathlib import Path

MODEL = Path(r"D:\qcr\EntropyDrivenAI\models")
NAMES = ("Pia", "Gail")
COLORS = ("red", "blue", "green")
CLOCKS = {"minutes": ("09:10", "09:45")}
ASKS = ("at_early", "at_late", "first", "last")
REFERENCE_HASH = "664fdf3b98c36327b0f7d7e0e520b67dd202c14aee014e459ffc9cba3b57d0ac"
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



def experiment_cases():
    for old in cases("minutes"):
        yield dict(old, task="color")
        if old["ask"] not in ("first", "last"):
            continue
        first = old["ask"] == "first"
        header, line1, line2, _ = old["prompt"].split("\n")
        header = header.replace("only the door color", "only the time in HH:MM format")
        order = "earlier" if first else "later"
        name = old["name"]
        questions = {
            "clock": f"Which recorded time is {order}?",
            "event_time": f"At what time did {name} enter a door {old['ask']}?",
        }
        for task, question in questions.items():
            yield dict(old, task=task, gold=CLOCKS["minutes"][0 if first else 1],
                       prompt="\n".join((header, line1, line2, question + " [/INST]")))


def time_answer(text, ended):
    if not ended:
        return "cap", "other"
    match = re.fullmatch(r"([01][0-9]|2[0-3]):([0-5][0-9])\.?", text.strip(), re.ASCII)
    if match:
        return "clock", match[1] + ":" + match[2]
    return "other_form", "other"


def compare(rows):
    expected = {r["prompt"] for r in experiment_cases()}
    if len(rows) != 192 or {r["prompt"] for r in rows} != expected:
        raise ValueError("unexpected, duplicated or missing prompts")
    replay = sorted([r["prompt"], r["generated_ids"], r["decoded"], r["stop"]]
                    for r in rows if r["task"] == "color")
    digest = hashlib.sha256(json.dumps(replay, ensure_ascii=True, separators=(",", ":")).encode()).hexdigest()
    results = {}
    details = []
    for layout in ("ascending", "descending"):
        lookup = {(r["name"], r["early"], r["late"], r["task"], r["ask"]): r
                  for r in rows if r["layout"] == layout}
        counts = dict(clock=0, event_time=0, color=0, direct_color=0, clock_only=0)
        valid = dict(clock=0, event_time=0)
        for name, (early, late) in itertools.product(NAMES, itertools.permutations(COLORS, 2)):
            passed = {}
            for key in ("clock", "event_time", "color", "direct_color"):
                asks = ("at_early", "at_late") if key == "direct_color" else ("first", "last")
                task = "color" if key == "direct_color" else key
                pair = [lookup[name, early, late, task, ask] for ask in asks]
                passed[key] = all(r["answer"] == r["gold"] for r in pair)
                counts[key] += int(passed[key])
                if key in valid:
                    valid[key] += int(all(r["form"] == "clock" for r in pair))
            counts["clock_only"] += int(passed["clock"] and not passed["color"])
            details.append(dict(layout=layout, name=name, early=early, late=late, passed=passed))
        results[layout] = dict(counts=counts, valid_time_pairs=valid)
    rev = results["descending"]
    if digest != REFERENCE_HASH:
        verdict = "REPLAY_UNRESOLVED"
    elif min(results[k]["valid_time_pairs"]["clock"] for k in results) < 9:
        verdict = "CLOCK_FORMAT_UNRESOLVED"
    else:
        verdict = "PREDICTION_MET" if rev["counts"]["clock_only"] >= 8 else "PREDICTION_MISSED"
    return dict(replay_hash=digest, layouts=results, pairs=details, verdict=verdict)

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
        for r in experiment_cases():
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
            if r["task"] == "color":
                form, answer = color_answer(text, ended, r["name"], r["when"])
            else:
                form, answer = time_answer(text, ended)
            r.update(decoded=text, generated_ids=generated, stop="eos" if ended else "cap",
                     form=form, answer=answer)
            emit("row", **r)
            rows.append(r)
    emit("summary", **compare(rows))


if __name__ == "__main__":
    run()
