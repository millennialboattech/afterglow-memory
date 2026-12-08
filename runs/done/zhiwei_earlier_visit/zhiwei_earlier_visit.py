"""Round 78. Same visit ledger, two ways to specify the target event."""
import hashlib
import itertools
import json
import re
from pathlib import Path

MODEL = Path(r"D:\qcr\EntropyDrivenAI\models")
REPLAY = "3662ba93133c30c5feb85ce074268563bfe1c19b9a30f9e4736435d9dad6c105"
TIMES = ("09:10", "09:45")
LIMIT = 40
STAMP = r"(?P<time>(?:[01][0-9]|2[0-3]):[0-5][0-9])"
REL = r"(?P<rel>earlier|later)"
PHRASE = "at the {} of the two recorded times"


def cases():
    for name, colors in itertools.product(("Pia", "Gail"), itertools.permutations(("red", "blue", "green"), 2)):
        lines = [f"{t} - {name} entered the {c} door." for t, c in zip(TIMES, colors)]
        for layout, ledger in (("ascending", lines), ("descending", lines[::-1])):
            for i, (ordinal, relation) in enumerate((("first", "earlier"), ("last", "later"))):
                for arm, phrase in (("old", ordinal), ("explicit", PHRASE.format(relation))):
                    question = f"At what time did {name} enter a door {phrase}? [/INST]"
                    header = "[INST] The following visits took place on the same day. Reply with only the time in HH:MM format."
                    yield dict(name=name, early=colors[0], late=colors[1], layout=layout, ordinal=ordinal,
                               arm=arm, gold_time=TIMES[i], gold_color=colors[i],
                               prompt="\n".join([header, *ledger, question]))


def parse(text, ended):
    if not ended:
        return dict(form="cap")
    forms = [
        ("time", r"(?:at )?" + STAMP),
        ("comparison", r"(?:the )?" + REL + r"(?: of the two recorded times| recorded time| time)? is " + STAMP),
        ("comparison", STAMP + r" is (?:the )?" + REL + r"(?: of the two recorded times| recorded time| time)?"),
        ("event", r"(?P<who>Pia|Gail) entered the (?P<color>red|blue|green) door"
                  r"(?: (?P<ord>first|last)| at the " + REL + r" of the two recorded times)? at " + STAMP),
    ]
    for form, pattern in forms:
        m = re.fullmatch(pattern + r"\.?", text.strip(), re.I | re.ASCII)
        if m:
            return dict(form=form, **{k: v.lower() for k, v in m.groupdict().items() if v is not None})
    return dict(form="other_form")


def assess(r):
    a = parse(r["decoded"], r["stop"] == "eos")
    valid = "time" in a
    direction = "earlier" if r["ordinal"] == "first" else "later"
    consistent = (a.get("who", r["name"].lower()) == r["name"].lower()
                  and a.get("ord", r["ordinal"]) == r["ordinal"]
                  and a.get("rel", direction) == direction)
    time_ok = valid and consistent and a["time"] == r["gold_time"]
    return dict(parsed=a, valid=valid, time_ok=time_ok, color_reported="color" in a,
                event_ok=time_ok and a.get("color") == r["gold_color"])


def summarize(rows):
    if len(rows) != 96 or {r["prompt"] for r in rows} != {r["prompt"] for r in cases()}:
        raise ValueError("incomplete or duplicated prompt set")
    old = sorted([r["prompt"], r["generated_ids"], r["decoded"], r["stop"]] for r in rows if r["arm"] == "old")
    digest = hashlib.sha256(json.dumps(old, separators=(",", ":")).encode()).hexdigest()
    groups = {}
    for r in rows:
        key = (r["layout"], r["name"], r["early"], r["late"])
        groups.setdefault(key, {}).setdefault(r["arm"], []).append(assess(r))
    stats = {layout: dict(valid=0, gained=0, lost=0, old_correct=0, explicit_correct=0,
                          both_colors_reported=0, both_events_correct=0) for layout in ("ascending", "descending")}
    for (layout, *_), arms in groups.items():
        s = stats[layout]
        old_ok = all(a["time_ok"] for a in arms["old"])
        new_ok = all(a["time_ok"] for a in arms["explicit"])
        s["valid"] += all(a["valid"] for a in arms["explicit"])
        s["gained"] += new_ok and not old_ok
        s["lost"] += old_ok and not new_ok
        s["old_correct"] += old_ok
        s["explicit_correct"] += new_ok
        s["both_colors_reported"] += all(a["color_reported"] for a in arms["explicit"])
        s["both_events_correct"] += all(a["event_ok"] for a in arms["explicit"])
    rev = stats["descending"]
    if digest != REPLAY:
        verdict = "REPLAY_UNRESOLVED"
    elif rev["valid"] < 9:
        verdict = "FORMAT_UNRESOLVED"
    else:
        verdict = "PREDICTION_MET" if rev["gained"] >= 8 else "PREDICTION_MISSED"
    return dict(replay_hash=digest, layouts=stats, verdict=verdict)


def emit(stage, **data):
    print(json.dumps(dict(stage=stage, **data)), flush=True)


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
            r.update(decoded=text, generated_ids=generated, stop="eos" if ended else "cap")
            r.update(assess(r))
            emit("row", **r)
            rows.append(r)
    emit("summary", **summarize(rows))


if __name__ == "__main__":
    run()
