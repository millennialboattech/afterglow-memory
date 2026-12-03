"""Round 60: single-position teacher transplant at four prespecified decoder depths."""
import hashlib
import json
from statistics import median
from pathlib import Path

import torch

MODEL = Path(r"D:\qcr\EntropyDrivenAI\models")
NAMES = ("Gail", "Hugo", "Iris", "Jude", "Kira", "Leon", "Maya", "Noel")
ROLES = ("wish", "visit")
COLORS = ("red", "blue")


def emit(stage, **fields):
    print(json.dumps(dict(stage=stage, **fields), allow_nan=False), flush=True)


def sentence(name, role, color):
    if role == "wish":
        return f"{name} hoped to use the {color} door."
    return f"{name} actually entered the {color} door."


def question(name, role, history=""):
    query = (f"Which door did {name} hope to use?" if role == "wish"
             else f"Which door did {name} actually enter?")
    return f"[INST] {history}{query} Reply with red or blue. [/INST] Answer:"


def choice(scores):
    red, blue = scores
    if red == blue:
        return None
    return "red" if red > blue else "blue"


class Probe:
    def __init__(self, model, tokenizer):
        self.model = model.eval()
        self.tokenizer = tokenizer
        n = len(model.model.layers)
        if n != 32:
            raise ValueError("round 60 requires the registered 32-block layout")
        self.depths = (15, 23, 27, 30)
        self.last = 31
        self.device = model.get_input_embeddings().weight.device
        self.tokens = [self.ids(question("Ada", "wish") + " " + c)[-1] for c in COLORS]
        if self.tokens[0] == self.tokens[1]:
            raise ValueError("candidate tokens coincide")

    def ids(self, text):
        return [self.tokenizer.bos_token_id] + self.tokenizer.encode(text, add_special_tokens=False)

    def call(self, text, replace=None):
        # Capture the actually used post-block state, before final normalization.
        from contextlib import ExitStack
        captured = {}
        def make_hook(i):
            def hook(module, args, output):
                if i in captured:
                    raise RuntimeError("unexpected repeated block call")
                hidden = output[0] if isinstance(output, tuple) else output
                used = hidden
                if replace is not None and replace[0] == i:
                    donor = replace[1]
                    if donor.shape != hidden[0, -1].shape or donor.dtype != hidden.dtype:
                        raise ValueError("donor and recipient state incompatible")
                    used = hidden.clone()
                    used[0, -1].copy_(donor)
                    if not torch.equal(used[0, -1], donor):
                        raise RuntimeError("donor not installed exactly")
                captured[i] = used[0, -1].detach().clone()
                if used is not hidden:
                    return (used,) + output[1:] if isinstance(output, tuple) else used
            return hook

        ids = self.ids(text)
        for token, color in zip(self.tokens, COLORS):
            if self.ids(text + " " + color) != ids + [token]:
                raise ValueError("unmatched answer token in prompt")
        with ExitStack() as stack:
            for i in (*self.depths, self.last):
                handle = self.model.model.layers[i].register_forward_hook(make_hook(i))
                stack.callback(handle.remove)
            scores = self.model(input_ids=torch.tensor([ids], device=self.device),
                                use_cache=False).logits[0, -1, self.tokens].float().tolist()
        if len(captured) != len(self.depths) + 1 or not all(torch.isfinite(torch.tensor(scores))):
            raise RuntimeError("incomplete measurement")
        return captured, scores


def margin(scores):
    return scores[0] - scores[1]


def classify(valid, early, late):
    if not valid:
        return "UNRESOLVED"
    return "PREDICTION_MET" if late >= 12 and late - early >= 8 else "PREDICTION_MISSED"


def run(probe):
    full = 0
    both = dict.fromkeys(probe.depths, 0)
    shifts = {depth: [] for depth in probe.depths}
    controls = dict(sham=True, last=True, opposite=True)
    for name in NAMES:
        for role in ROLES:
            q = question(name, role)
            blank, baseline = probe.call(q)
            prompts = {c: question(name, role, sentence(name, role, c) + " ") for c in COLORS}
            donors = {c: probe.call(prompts[c]) for c in COLORS}
            full += int(all(choice(donors[c][1]) == c for c in COLORS))
            final = {}
            for c in COLORS:
                states, teacher = donors[c]
                final[c] = probe.call(q, (probe.last, states[probe.last]))[1]
                err = max(abs(a-b) for a, b in zip(teacher, final[c]))
                controls["last"] &= err <= 0.125 and choice(teacher) == choice(final[c])
            for depth in probe.depths:
                scores = {}
                for c, other in zip(COLORS, reversed(COLORS)):
                    states, teacher = donors[c]
                    rows = {"text": teacher, "last": final[c], "off": probe.call(q)[1]}
                    for arm, state in (("sham", blank[depth]), ("exact", states[depth]),
                                       ("opposite", donors[other][0][depth])):
                        rows[arm] = probe.call(q, (depth, state))[1]
                    controls["sham"] &= baseline == rows["off"] == rows["sham"]
                    scores[c] = rows
                    emit("world", name=name, role=role, gold=c, depth_zero_based=depth,
                         recipient=q, teacher=prompts[c], logits_red_blue=rows)
                r, b = scores["red"], scores["blue"]
                controls["opposite"] &= r["exact"] == b["opposite"] and b["exact"] == r["opposite"]
                both[depth] += int(choice(r["exact"]) == "red" and choice(b["exact"]) == "blue")
                shifts[depth].append(margin(r["exact"]) - margin(b["exact"]))
    valid = full >= 14 and all(controls.values())
    emit("summary", denominator=len(NAMES)*len(ROLES), text_pairs_correct=full, controls=controls,
         pairs_both_correct=both,
         positive_direction_pairs={d: sum(x > 0 for x in xs) for d, xs in shifts.items()},
         median_paired_margin_change={d: median(xs) for d, xs in shifts.items()},
         verdict=classify(valid, both[15], both[30]))


if __name__ == "__main__":
    from transformers import AutoModelForCausalLM, AutoTokenizer
    torch.manual_seed(58)
    tokenizer = AutoTokenizer.from_pretrained(MODEL, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(
        MODEL, local_files_only=True, torch_dtype=torch.bfloat16, device_map="auto")
    with torch.inference_mode():
        probe = Probe(model, tokenizer)
        emit("setup", config_sha256=hashlib.sha256((MODEL / "config.json").read_bytes()).hexdigest(),
             shards=[(p.name, p.stat().st_size) for p in sorted(MODEL.glob("*.bin"))],
             depths=probe.depths, last=probe.last, candidate_ids=probe.tokens, names=NAMES,
             dtype=str(model.dtype), prediction="zhiwei_60_prediction.md", cache=False)
        run(probe)
