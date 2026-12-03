"""Round 58. Synthetic two-slot numeric memory. Predictions in zhiwei_58_prediction.md."""
import hashlib
import itertools
import json
from pathlib import Path

import torch

MODEL = Path(r"D:\qcr\EntropyDrivenAI\models")
COLORS = ("red", "blue")
ROLES = ("wish", "visit")
TRAIN = ("Ada", "Ben", "Cora", "Drew", "Eve", "Finn")
TEST = ("Gail", "Hugo", "Iris", "Jude", "Kira", "Leon", "Maya", "Noel")
WORLDS = tuple(itertools.product(COLORS, repeat=2))


def emit(stage, **data):
    print(json.dumps(dict(stage=stage, **data), allow_nan=False), flush=True)


def record(name, role, color):
    if role == "wish":
        return f"{name} hoped to use the {color} door."
    return f"{name} actually entered the {color} door."


def question(name, role, history=""):
    query = (f"Which door did {name} hope to use?" if role == "wish"
             else f"Which door did {name} actually enter?")
    return f"[INST] {history}{query} Reply with red or blue. [/INST] Answer:"


class Interface:
    def __init__(self, model, tokenizer):
        self.model = model.eval()
        self.tokenizer = tokenizer
        self.index = len(model.model.layers) // 2 - 1
        self.layer = model.model.layers[self.index]
        self.device = model.get_input_embeddings().weight.device
        self.colors = []
        for color in COLORS:
            prefix = self.encode(question("Ada", "wish"))
            full = self.encode(question("Ada", "wish") + " " + color)
            if full[:-1] != prefix:
                raise ValueError("color is not a single next token in this tokenizer")
            self.colors.append(full[-1])
        if len(set(self.colors)) != 2:
            raise ValueError("color tokens coincide")

    def encode(self, text):
        return [self.tokenizer.bos_token_id] + self.tokenizer.encode(text, add_special_tokens=False)

    def call(self, text, intervention=None):
        seen = []
        def hook(module, args, output):
            hidden = output[0] if isinstance(output, tuple) else output
            current = hidden[0, -1].float().clone()
            seen.append(current)
            if intervention is None:
                return None
            delta = intervention(current)
            patched = hidden.clone()
            patched[0, -1] = (current + delta).to(hidden.dtype)
            return (patched,) + output[1:] if isinstance(output, tuple) else patched

        handle = self.layer.register_forward_hook(hook)
        try:
            encoded = self.encode(text)
            if text.endswith("Answer:") and any(self.encode(text + " " + color) != encoded + [token]
                    for color, token in zip(COLORS, self.colors)):
                raise ValueError("candidate continuation differs for this prompt")
            ids = torch.tensor([encoded], device=self.device)
            logits = self.model(input_ids=ids, use_cache=False).logits[0, -1, self.colors]
        finally:
            handle.remove()
        if len(seen) != 1:
            raise RuntimeError("expected exactly one read of decoder layer")
        return seen[0], logits.float().tolist()


def learn(port):
    # Train only on six names. Writer is a frozen model encoding each statement
    # separately. Fixed schema slot keys; role routing calibrated from bare queries.
    queries = [[], []]
    fits = [[], []]
    for name in TRAIN:
        for i, role in enumerate(ROLES):
            bare, _ = port.call(question(name, role))
            queries[i].append(bare)
            for color in COLORS:
                sentence = record(name, role, color)
                value, _ = port.call(sentence)
                teacher, _ = port.call(question(name, role, sentence + " "))
                fits[i].append((value, teacher - bare))
    keys = torch.stack([torch.stack(q).mean(0) for q in queries])
    models = []
    for rows in fits:
        x, y = (torch.stack(col) for col in zip(*rows))
        xm, ym = x.mean(0), y.mean(0)
        xc, yc = x - xm, y - ym
        gram = xc @ xc.T
        penalty = 0.05 * gram.diag().mean().clamp_min(1e-8)
        alpha = torch.linalg.solve(gram + penalty * torch.eye(len(x), device=x.device), yc)
        models.append((xm, ym, xc, alpha))
    return keys, models


def reader(keys, models, bank, swapped, log):
    def intervene(query):
        # Difference of squared distances to two fixed centroids (dot-product attention).
        span = keys[0] - keys[1]
        score = (query - keys.mean(0)) @ span / span.square().sum().clamp_min(1e-8)
        weights = torch.softmax(torch.stack([score, -score]) * 6, dim=0)
        log.append(weights.tolist())
        values = []
        for value, (xm, ym, xc, alpha) in zip(bank, models):
            values.append(ym + ((value - xm) @ xc.T) @ alpha)
        if swapped:
            values.reverse()
        return weights @ torch.stack(values)
    return intervene


def run(port, names=TEST):
    keys, models = learn(port)
    totals = {arm: 0 for arm in ("text", "off", "vector", "wrong_keys")}
    complete = dict.fromkeys(totals, 0)
    conflicts = dict.fromkeys(totals, 0)
    invariant = True
    for name in names:
        baseline = {}
        correct = {arm: [] for arm in totals}
        bank_values = {(role, color): port.call(record(name, role, color))[0]
                       for role in ROLES for color in COLORS}
        for world in WORLDS:
            bank = [bank_values[role, color] for role, color in zip(ROLES, world)]
            sentences = [record(name, role, color) for role, color in zip(ROLES, world)]
            if names.index(name) % 2:
                sentences.reverse()
            for i, role in enumerate(ROLES):
                q = question(name, role)
                for arm in totals:
                    log = []
                    intervention = (reader(keys, models, bank, arm == "wrong_keys", log)
                                    if arm in ("vector", "wrong_keys") else None)
                    prompt = question(name, role, " ".join(sentences) + " ") if arm == "text" else q
                    _, logits = port.call(prompt, intervention)
                    if arm == "off":
                        invariant &= logits == baseline.setdefault(role, logits)
                    prediction = None if logits[0] == logits[1] else COLORS[int(logits[1] > logits[0])]
                    ok = prediction == world[i]
                    totals[arm] += int(ok)
                    correct[arm].append(ok)
                    emit("row", traveler=name, wish=world[0], visit=world[1], query=role,
                         arm=arm, prompt=prompt, gold=world[i], logits_red_blue=logits,
                         prediction=prediction, attention_wish_visit=log)
        for arm, flags in correct.items():
            complete[arm] += int(all(flags))
            conflicts[arm] += int(all(flags[2:6]))
    eligible = invariant and complete["text"] >= 6
    success = (complete["vector"] >= 5 and complete["vector"] - complete["wrong_keys"] >= 3)
    emit("summary", travelers=len(names), correct_out_of_8_times_travelers=totals,
         all_eight_correct_travelers=complete, all_four_conflict_answers_correct=conflicts,
         blank_invariant=invariant, verdict=("UNRESOLVED" if not eligible else
         "PREDICTION_MET" if success else "PREDICTION_MISSED"))


if __name__ == "__main__":
    from transformers import AutoModelForCausalLM, AutoTokenizer
    torch.manual_seed(58)
    tokenizer = AutoTokenizer.from_pretrained(MODEL, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(
        MODEL, local_files_only=True, torch_dtype=torch.bfloat16, device_map="auto")
    with torch.inference_mode():
        port = Interface(model, tokenizer)
        emit("setup", config_sha256=hashlib.sha256((MODEL / "config.json").read_bytes()).hexdigest(),
             shards=[(p.name, p.stat().st_size) for p in sorted(MODEL.glob("*.bin"))],
             layer_zero_based=port.index, answer_tokens=port.colors, train=TRAIN, test=TEST,
             roles=ROLES, worlds=WORLDS, dtype=str(model.dtype), torch=torch.__version__,
             scope="Fixed two-role schema; separate episode encodings; binary next-token readout only.")
        run(port)
