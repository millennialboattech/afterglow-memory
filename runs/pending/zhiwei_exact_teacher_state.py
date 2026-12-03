"""Round 59: transplant the exact single-sentence teacher used by round 58."""
import hashlib
import json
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
        self.mid, self.last = n // 2 - 1, n - 1
        if self.mid < 0 or self.mid == self.last:
            raise ValueError("two distinct decoder layers required")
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
            for i in (self.mid, self.last):
                handle = self.model.model.layers[i].register_forward_hook(make_hook(i))
                stack.callback(handle.remove)
            scores = self.model(input_ids=torch.tensor([ids], device=self.device),
                                use_cache=False).logits[0, -1, self.tokens].float().tolist()
        if len(captured) != 2 or not all(torch.isfinite(torch.tensor(scores))):
            raise RuntimeError("incomplete measurement")
        return captured, scores


def verdict(valid, correct, directional):
    if not valid:
        return "UNRESOLVED"
    if correct <= 7 and directional >= 12:
        return "PREDICTION_MET"
    return "PREDICTION_MISSED"


def run(probe):
    arms = ("text", "off", "sham", "exact_mid", "opposite_mid", "exact_last")
    pairs = dict.fromkeys(arms, 0)
    directional = dict.fromkeys(arms, 0)
    sham_ok = last_ok = True
    for name in NAMES:
        for role in ROLES:
            q = question(name, role)
            blank, baseline = probe.call(q)
            donors = {}
            for color in COLORS:
                text = question(name, role, sentence(name, role, color) + " ")
                donors[color] = probe.call(text)
            by_color = {}
            for color, other in zip(COLORS, reversed(COLORS)):
                teacher, scores = donors[color]
                # Patching the true state directly equals adding (teacher - bare)
                # to bare in exact arithmetic and avoids an extra BF16 rounding.
                rows = dict(text=scores, off=probe.call(q)[1])
                for arm, layer, state in (
                    ("sham", probe.mid, blank[probe.mid]),
                    ("exact_mid", probe.mid, teacher[probe.mid]),
                    ("opposite_mid", probe.mid, donors[other][0][probe.mid]),
                    ("exact_last", probe.last, teacher[probe.last]),
                ):
                    rows[arm] = probe.call(q, (layer, state))[1]
                sham_ok &= rows["off"] == rows["sham"] == baseline
                last_error = max(abs(a-b) for a, b in zip(scores, rows["exact_last"]))
                last_ok &= last_error <= 0.125 and choice(scores) == choice(rows["exact_last"])
                by_color[color] = rows
                emit("world", name=name, role=role, gold=color, recipient=q,
                     teacher=question(name, role, sentence(name, role, color) + " "),
                     logits_red_blue=rows, final_control_max_abs_error=last_error)
            for arm in arms:
                r, b = (by_color[c][arm] for c in COLORS)
                pairs[arm] += int(choice(r) == "red" and choice(b) == "blue")
                directional[arm] += int(r[0]-r[1] > b[0]-b[1])
    valid = pairs["text"] >= 14 and sham_ok and last_ok
    emit("summary", denominator=16, pairs_both_correct=pairs, directional_pairs=directional,
         sham_exact=sham_ok, last_control_ok=last_ok, eligible=valid,
         verdict=verdict(valid, pairs["exact_mid"], directional["exact_mid"]))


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
             middle=probe.mid, last=probe.last, candidate_ids=probe.tokens, names=NAMES,
             dtype=str(model.dtype), prediction="zhiwei_59_prediction.md", cache=False)
        run(probe)
