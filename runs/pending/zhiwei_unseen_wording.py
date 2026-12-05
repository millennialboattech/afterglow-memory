"""Round 67: frozen thresholds on unseen phrasings and names."""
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
        saved = []
        def capture(module, args, output):
            hidden = output[0] if isinstance(output, tuple) else output
            saved.append(hidden[0, -1].float().cpu().clone())
        handle = self.model.model.layers[15].register_forward_hook(capture)
        try:
            self.model(input_ids=torch.tensor([ids], device=self.device), use_cache=False)
        finally:
            handle.remove()
        if len(saved) != 1 or not torch.isfinite(saved[0]).all():
            raise ValueError("invalid writer output")
        return saved[0]


def sentence(form, name, slot, color):
    return FORMS[form][slot].format(n=name, c=color)


def fit(writer):
    rows = [(i, j, writer(sentence("original", n, i, c)))
            for n, i, (j, c) in itertools.product(TRAIN, range(2), enumerate(COLORS))]
    def centroids(column):
        return torch.stack([torch.stack([r[2] for r in rows if r[column] == label]).mean(0)
                            for label in range(2)])
    return centroids(0), centroids(1)


def classify(vector, centers, labels):
    gap = ((vector - centers.mean(0)) @ (centers[0] - centers[1])).item()
    return (None if gap == 0 else labels[int(gap < 0)]), gap


# Means of 96 unique color gaps in the pinned round 66 results (three forms).
POOLED = -0.051423089064580076
GROUP = {"wish": -0.12196955814336737, "visit": 0.019123380014207214}
GAIL = ((0.43145209550857544, -0.415793240070343),
        (0.23634859919548035, -0.2753397226333618))


def color_at(gap, threshold):
    if threshold is None or gap == threshold:
        return None
    return "red" if gap > threshold else "blue"


def read(vector, role_centers, color_centers):
    role, rgap = classify(vector, role_centers, ROLES)
    zero, gap = classify(vector, color_centers, COLORS)
    other = {"wish": "visit", "visit": "wish"}.get(role)
    return dict(decoded=role, role_gap=rgap, gap=gap, zero=zero,
                pooled=color_at(gap, POOLED), grouped=color_at(gap, GROUP.get(role)),
                swapped=color_at(gap, GROUP.get(other)))


def run(writer):
    rc, cc = fit(writer)
    anchor_ok = True
    for i, j in itertools.product(range(2), repeat=2):
        text = sentence("original", "Gail", i, COLORS[j])
        out = read(writer(text), rc, cc)
        match = (out["decoded"] == ROLES[i] and out["zero"] == COLORS[j]
                 and abs(out["gap"] - GAIL[i][j]) <= 0.02)
        emit("anchor", text=text, expected_gap=GAIL[i][j], ok=match, **out)
        anchor_ok = anchor_ok and match

    totals = {}
    for form in FORMS:
        counts = dict.fromkeys(("zero", "pooled", "grouped", "swapped", "role",
                                "ordered", "gained", "lost"), 0)
        for name, i in itertools.product(TEST, range(2)):
            gaps = []
            for color in COLORS:
                text = sentence(form, name, i, color)
                out = read(writer(text), rc, cc)
                gaps.append(out["gap"])
                for key in ("zero", "pooled", "grouped", "swapped"):
                    counts[key] += int(out[key] == color)
                counts["role"] += int(out["decoded"] == ROLES[i])
                counts["gained"] += int(out["grouped"] == color and out["pooled"] != color)
                counts["lost"] += int(out["grouped"] != color and out["pooled"] == color)
                emit("row", form=form, name=name, actual_role=ROLES[i], color=color, text=text, **out)
            counts["ordered"] += int(gaps[0] > gaps[1])
        totals[form] = counts
    eligible = anchor_ok and totals["original"]["zero"] >= 28
    met = all(totals[f]["grouped"] >= 24 and totals[f]["gained"] - totals[f]["lost"] >= 2
              for f in ("plan", "front"))
    emit("summary", totals=totals, anchor_ok=anchor_ok, eligible=eligible,
         verdict="UNRESOLVED" if not eligible else "PREDICTION_MET" if met else "PREDICTION_MISSED")


if __name__ == "__main__":
    from transformers import AutoModelForCausalLM, AutoTokenizer
    torch.manual_seed(58)
    tok = AutoTokenizer.from_pretrained(MODEL, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(
        MODEL, torch_dtype=torch.bfloat16, device_map="auto", local_files_only=True)
    emit("setup", layer=15, train=TRAIN, test=TEST, forms=FORMS, pooled=POOLED, grouped=GROUP,
         config_sha256=hashlib.sha256((MODEL / "config.json").read_bytes()).hexdigest(),
         shards=[(p.name, p.stat().st_size) for p in sorted(MODEL.glob("*.bin"))],
         dtype=str(model.dtype))
    with torch.inference_mode():
        run(Writer(model, tok))


