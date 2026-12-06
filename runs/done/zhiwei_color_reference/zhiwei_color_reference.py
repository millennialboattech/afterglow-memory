"""Round 68: one color-hidden reference per synthetic ticket."""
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
GROUP = {"wish": -0.12196955814336737, "visit": 0.019123380014207214}
GAIL = ((0.43145209550857544, -0.415793240070343),
        (0.23634859919548035, -0.2753397226333618))


def color_at(gap, threshold):
    if threshold is None or gap == threshold:
        return None
    return "red" if gap > threshold else "blue"


def run(writer):
    rc, cc = fit(writer)
    anchor_ok = True
    for i, j in itertools.product(range(2), repeat=2):
        text = sentence("original", "Gail", i, COLORS[j])
        vector = writer(text)
        role, _ = classify(vector, rc, ROLES)
        color, gap = classify(vector, cc, COLORS)
        ok = role == ROLES[i] and color == COLORS[j] and abs(gap - GAIL[i][j]) <= 0.02
        anchor_ok &= ok
        emit("anchor", text=text, gap=gap, decoded_role=role, decoded_color=color, ok=ok)

    forms = ("plan", "front")
    totals = {}
    references = {}
    for form, name, slot in itertools.product(forms, TEST, range(2)):
        text = sentence(form, name, slot, "unknown")
        _, gap = classify(writer(text), cc, COLORS)
        references[form, name, slot] = gap
        emit("reference", form=form, name=name, slot=ROLES[slot], text=text, gap=gap)

    for form, other in (forms, forms[::-1]):
        counts = dict.fromkeys(("previous", "matched", "crossed", "gained", "lost", "ties"), 0)
        for name, slot, color in itertools.product(TEST, range(2), COLORS):
            text = sentence(form, name, slot, color)
            vector = writer(text)
            role, _ = classify(vector, rc, ROLES)
            _, gap = classify(vector, cc, COLORS)
            ref = references[form, name, slot]
            crossed_ref = references[other, name, slot]
            previous = color_at(gap, GROUP.get(role))
            matched = color_at(gap, ref)
            crossed = color_at(gap, crossed_ref)
            for key, guess in (("previous", previous), ("matched", matched), ("crossed", crossed)):
                counts[key] += int(guess == color)
            counts["gained"] += int(matched == color and previous != color)
            counts["lost"] += int(matched != color and previous == color)
            counts["ties"] += int(matched is None)
            emit("row", form=form, name=name, slot=ROLES[slot], color=color, text=text,
                 decoded_role=role, gap=gap, ref=ref, crossed_ref=crossed_ref,
                 difference=gap-ref, previous=previous, matched=matched, crossed=crossed)
        totals[form] = counts
    eligible = anchor_ok and [totals[f]["previous"] for f in forms] == [20, 16]
    met = all(c["matched"] >= 24 and c["matched"] >= c["crossed"] + 4 for c in totals.values())
    emit("summary", totals=totals, anchor_ok=anchor_ok, eligible=eligible,
         verdict="UNRESOLVED" if not eligible else "PREDICTION_MET" if met else "PREDICTION_MISSED")

if __name__ == "__main__":
    from transformers import AutoModelForCausalLM, AutoTokenizer
    torch.manual_seed(58)
    tok = AutoTokenizer.from_pretrained(MODEL, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(
        MODEL, torch_dtype=torch.bfloat16, device_map="auto", local_files_only=True)
    emit("setup", layer=15, train=TRAIN, test=TEST, forms=FORMS, reference_token="unknown", grouped=GROUP,
         config_sha256=hashlib.sha256((MODEL / "config.json").read_bytes()).hexdigest(),
         shards=[(p.name, p.stat().st_size) for p in sorted(MODEL.glob("*.bin"))],
         dtype=str(model.dtype))
    with torch.inference_mode():
        run(Writer(model, tok))


