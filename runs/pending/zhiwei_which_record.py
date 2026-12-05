"""Round 65: decode role and color from the delivered vector alone."""
import hashlib
import itertools
import json
from pathlib import Path

import torch

MODEL = Path(r"D:\qcr\EntropyDrivenAI\models")
TRAIN = ("Ada", "Ben", "Cora", "Drew", "Eve", "Finn")
TEST = ("Gail", "Hugo", "Iris", "Jude", "Kira", "Leon", "Maya", "Noel")
ROLES = ("wish", "visit")
COLORS = ("red", "blue")
FORMS = {
    "original": ("{n} hoped to use the {c} door.", "{n} actually entered the {c} door."),
    "verb": ("{n} wanted to go through the {c} door.", "{n} went through the {c} door."),
    "reordered": ("The {c} door was the one {n} had in mind.",
                  "The {c} door was the one {n} walked through."),
    "ambiguous": ("{n}: the {c} door.", "{n}: the {c} door."),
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


def run(writer):
    role_centers, color_centers = fit(writer)
    # Include both ambiguous ledger roles even though their bytes are identical.
    banks = {(form, n, i, c): writer(sentence(form, n, i, c))
             for form, n, i, c in itertools.product(FORMS, TEST, range(2), COLORS)}
    stats = {}
    for form in FORMS:
        ok_by_name = dict.fromkeys(TEST, True)
        role_correct = color_correct = 0
        n_accept = n_false_accept = n_clean_correct = 0
        for idx, n in enumerate(TEST):
            for world_idx, world in enumerate(itertools.product(COLORS, repeat=2)):
                order = (0, 1) if (idx + world_idx) % 2 == 0 else (1, 0)
                bank = [banks[form, n, i, world[i]] for i in order]
                for q, swap in itertools.product(range(2), (False, True)):
                    selected = order.index(q) ^ int(swap)
                    vector = bank[selected]
                    role, rgap = classify(vector, role_centers, ROLES)
                    color, cgap = classify(vector, color_centers, COLORS)
                    accept = role == ROLES[q] and color is not None
                    actual = order[selected]
                    role_correct += int(role == ROLES[actual])
                    color_correct += int(color == world[actual])
                    accurate = role == ROLES[actual] and color == world[actual]
                    ok_by_name[n] &= accurate
                    n_accept += int(not swap and accept)
                    n_clean_correct += int(not swap and accept and color == world[q])
                    n_false_accept += int(swap and accept)
                    emit("row", form=form, name=n, wish=world[0], visit=world[1], request=ROLES[q],
                         swapped=swap, physical_slot=selected, delivered=ROLES[actual],
                         source_text=sentence(form,n,actual,world[actual]), decoded_role=role,
                         decoded_color=color, role_gap=rgap, color_gap=cgap, accept=accept)
        stats[form] = dict(perfect_names=sum(ok_by_name.values()), role_correct=role_correct,
                           color_correct=color_correct, clean_accept=n_accept,
                           clean_correct=n_clean_correct, wrong_accept=n_false_accept)
    neutral_equal = all(torch.equal(banks["ambiguous", n, 0, c], banks["ambiguous", n, 1, c])
                        for n,c in itertools.product(TEST,COLORS))
    eligible = stats["original"]["perfect_names"] >= 6 and neutral_equal
    met = all(stats[f]["perfect_names"] >= 6 for f in ("verb","reordered"))
    emit("summary", counts=stats, neutral_equal=neutral_equal, eligible=eligible,
         verdict="UNRESOLVED" if not eligible else "PREDICTION_MET" if met else "PREDICTION_MISSED")


if __name__ == "__main__":
    from transformers import AutoModelForCausalLM, AutoTokenizer
    torch.manual_seed(58)
    tok = AutoTokenizer.from_pretrained(MODEL, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(
        MODEL, torch_dtype=torch.bfloat16, device_map="auto", local_files_only=True)
    emit("setup", layer=15, train=TRAIN, test=TEST, dtype=str(model.dtype),
         config_sha256=hashlib.sha256((MODEL / "config.json").read_bytes()).hexdigest(),
         shards=[(p.name,p.stat().st_size) for p in sorted(MODEL.glob("*.bin"))])
    with torch.inference_mode():
        run(Writer(model,tok))
