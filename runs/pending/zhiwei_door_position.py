"""Round 69: track one fixed color projection at door and at the final token."""
import hashlib
import itertools
import json
from pathlib import Path

import torch

MODEL = Path(r"D:\qcr\EntropyDrivenAI\models")
TRAIN = ("Ada", "Ben", "Cora", "Drew", "Eve", "Finn")
TEST = ("Opal", "Pia", "Quinn", "Ruth", "Seth", "Tara", "Uma", "Vera")
ROLES = ("wish", "visit")
COLORS = ("red", "blue")
FORMS = {
    "original": ("{n} hoped to use the {c} door.", "{n} actually entered the {c} door."),
    "plan": ("{n} planned to enter the {c} door.", "{n} passed through the {c} door."),
    "front": ("The {c} door was {n}'s intended entrance.", "The {c} door was {n}'s actual entrance."),
}


def emit(stage, **fields):
    print(json.dumps(dict(stage=stage, **fields), allow_nan=False), flush=True)


class Writer:
    def __init__(self, model, tokenizer):
        self.model = model.eval()
        self.tokenizer = tokenizer
        self.device = model.get_input_embeddings().weight.device
        if len(model.model.layers) != 32:
            raise ValueError("expected a 32-layer checkpoint")

    def __call__(self, text):
        ids = [self.tokenizer.bos_token_id] + self.tokenizer.encode(text, add_special_tokens=False)
        if text.count(" door") != 1:
            raise ValueError("expected one door")
        prefix = text[:text.index(" door") + len(" door")]
        prefix_ids = [ids[0]] + self.tokenizer.encode(prefix, add_special_tokens=False)
        if ids[:len(prefix_ids)] != prefix_ids or len(prefix_ids) >= len(ids):
            raise ValueError("door boundary not separable")
        door_index = len(prefix_ids)-1
        saved = []
        def capture(module, args, output):
            hidden = output[0] if isinstance(output, tuple) else output
            saved.append(hidden[0, [door_index, len(ids)-1]].float().cpu().clone())
        handle = self.model.model.layers[15].register_forward_hook(capture)
        try:
            self.model(input_ids=torch.tensor([ids], device=self.device), use_cache=False)
        finally:
            handle.remove()
        if len(saved) != 1 or not torch.isfinite(saved[0]).all():
            raise ValueError("invalid writer output")
        return saved[0], tuple(prefix_ids), len(ids)-1


def sentence(form, name, slot, color):
    return FORMS[form][slot].format(n=name, c=color)


def fit(writer):
    centers = []
    for color in COLORS:
        ends = [writer(sentence("original", name, slot, color))[0][1]
                for name, slot in itertools.product(TRAIN, range(2))]
        centers.append(torch.stack(ends).mean(0))
    return torch.stack(centers)


def ordering(scores):
    blue, unknown, red = (scores[word] for word in ("blue", "unknown", "red"))
    if red <= blue:
        return "color_order_unresolved"
    if blue < unknown < red:
        return "inside"
    if unknown < blue:
        return "below"
    if unknown > red:
        return "above"
    return "tie"


def run(writer):
    centers = fit(writer)
    midpoint = centers.mean(0)
    direction = centers[0] - centers[1]
    gail = ((0.43145209550857544, -0.415793240070343),
            (0.23634859919548035, -0.2753397226333618))
    anchor_ok = True
    for slot, j in itertools.product(range(2), repeat=2):
        text = sentence("original", "Gail", slot, COLORS[j])
        states, _, _ = writer(text)
        score = ((states[1] - midpoint) @ direction).item()
        anchor_ok &= abs(score-gail[slot][j]) <= 0.02
        emit("anchor", text=text, end=score, expected=gail[slot][j])

    from collections import Counter
    counts = {}
    front_prefixes = set()
    for form in ("plan", "front"):
        counts[form] = {p: Counter() for p in ("door", "end")}
        for name, slot in itertools.product(TEST, range(2)):
            scores = {p: {} for p in ("door", "end")}
            prefixes = []
            for word in ("blue", "unknown", "red"):
                text = sentence(form, name, slot, word)
                states, prefix, end_index = writer(text)
                prefixes.append(prefix)
                for index, position in enumerate(("door", "end")):
                    scores[position][word] = ((states[index] - midpoint) @ direction).item()
                emit("row", form=form, name=name, slot=ROLES[slot], word=word, text=text,
                     prefix_ids=prefix, door_index=len(prefix)-1, end_index=end_index,
                     door=scores["door"][word], end=scores["end"][word])
            if form == "front":
                front_prefixes.add(tuple(prefixes))
            for p in scores:
                counts[form][p][ordering(scores[p])] += 1
    front = counts["front"]["door"]
    eligible = (anchor_ok and len(front_prefixes) == 1 and counts["plan"]["end"]["inside"] == 16
                and counts["front"]["end"]["below"] == 16 and len(front) == 1
                and front["color_order_unresolved"] == 0 and front["tie"] == 0)
    verdict = "UNRESOLVED" if not eligible else (
        "PREDICTION_MET" if front["inside"] == 16 else "PREDICTION_MISSED")
    emit("summary", counts=counts, distinct_front_prefix_triples=len(front_prefixes),
         anchor_ok=anchor_ok, eligible=eligible, verdict=verdict)

if __name__ == "__main__":
    from transformers import AutoModelForCausalLM, AutoTokenizer
    torch.manual_seed(58)
    tok = AutoTokenizer.from_pretrained(MODEL, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(
        MODEL, torch_dtype=torch.bfloat16, device_map="auto", local_files_only=True)
    emit("setup", layer=15, train=TRAIN, test=TEST, forms=FORMS, reference_token="unknown", positions=["door", "end"],
         config_sha256=hashlib.sha256((MODEL / "config.json").read_bytes()).hexdigest(),
         shards=[(p.name, p.stat().st_size) for p in sorted(MODEL.glob("*.bin"))],
         dtype=str(model.dtype))
    with torch.inference_mode():
        run(Writer(model, tok))


