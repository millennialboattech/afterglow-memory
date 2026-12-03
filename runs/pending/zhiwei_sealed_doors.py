"""Round 61: write two vectors before asking either question; read at layer 23."""
import hashlib
import itertools
import json
from pathlib import Path

from contextlib import ExitStack
from tempfile import TemporaryDirectory

import numpy as np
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


class Port:
    def __init__(self, model, tok):
        self.model = model.eval()
        self.tok = tok
        self.device = model.get_input_embeddings().weight.device
        if len(model.model.layers) != 32:
            raise ValueError("expected the 32-block checkpoint")
        self.colors = [self.ids(question("Ada", "wish") + " " + c)[-1] for c in COLORS]
        if self.colors[0] == self.colors[1]:
            raise ValueError("candidate tokens coincide")

    def ids(self, text):
        return [self.tok.bos_token_id] + self.tok.encode(text, add_special_tokens=False)

    def call(self, text, intervention=None):
        ids = self.ids(text)
        if text.endswith("Answer:") and any(self.ids(text + " " + c) != ids + [t]
                for c, t in zip(COLORS, self.colors)):
            raise ValueError("candidate is not a matched single-token continuation")
        seen = {}
        def hook(i):
            def apply(module, args, out):
                hidden = out[0] if isinstance(out, tuple) else out
                if i in seen:
                    raise RuntimeError("repeated hook")
                seen[i] = hidden[0, -1].float().clone()
                if intervention is None or i != intervention[0]:
                    return None
                mode, value = intervention[1:]
                if mode == "add":
                    value = seen[i] + value
                elif mode != "replace":
                    raise ValueError(mode)
                patched = hidden.clone()
                patched[0, -1] = value.to(hidden)
                return (patched,) + out[1:] if isinstance(out, tuple) else patched
            return apply
        with ExitStack() as stack:
            for i in (15, 23):
                stack.callback(self.model.model.layers[i].register_forward_hook(hook(i)).remove)
            logits = self.model(input_ids=torch.tensor([ids], device=self.device),
                                use_cache=False).logits[0, -1, self.colors].float().tolist()
        if set(seen) != {15, 23}:
            raise RuntimeError("missing hook")
        return seen, logits


def calibrate(port):
    queries = [[], []]
    fits = {d: [[], []] for d in (15, 23)}
    for name in TRAIN:
        for i, role in enumerate(ROLES):
            bare, _ = port.call(question(name, role))
            queries[i].append(bare[15])
            for c in COLORS:
                fact = record(name, role, c)
                writer, _ = port.call(fact)
                teacher, _ = port.call(question(name, role, fact + " "))
                for d in fits:
                    fits[d][i].append((writer[15], teacher[d] - bare[d]))
    keys = torch.stack([torch.stack(q).mean(0) for q in queries])
    if (keys[0]-keys[1]).square().sum().item() <= 1e-8:
        raise ValueError("degenerate router")
    models = {d: [] for d in fits}
    for d, slots in fits.items():
        for rows in slots:
            x, y = (torch.stack(col) for col in zip(*rows))
            xm, ym = x.mean(0), y.mean(0)
            xc, yc = x-xm, y-ym
            gram = xc @ xc.T
            penalty = 0.05 * gram.diag().mean().clamp_min(1e-8)
            alpha = torch.linalg.solve(gram + penalty * torch.eye(len(x), device=x.device), yc)
            models[d].append((xm, ym, xc, alpha))
    return keys, models


def write_archive(port, folder):
    tickets = []
    for name in TEST:
        for world in WORLDS:
            values = [port.call(record(name, role, c))[0][15] for role, c in zip(ROLES, world)]
            bank = torch.stack(values).cpu().numpy().astype("<f4").tobytes()
            path = folder / f"{len(tickets):03}.bin"
            digest = hashlib.sha256(bank).hexdigest()
            path.write_bytes(bank)
            tickets.append((name, world, path, digest))
            emit("sealed", ticket=path.stem, sha256=digest, size=len(bank))
    return tickets


def read_archive(port, path, digest):
    data = path.read_bytes()
    width = port.model.config.hidden_size
    if len(data) != 8*width or hashlib.sha256(data).hexdigest() != digest:
        raise ValueError("archive length or digest changed")
    return torch.from_numpy(np.frombuffer(data, "<f4").copy().reshape(2, width)).to(port.device)


def route(query, keys):
    span = keys[0] - keys[1]
    score = (query - keys.mean(0)) @ span / span.square().sum().clamp_min(1e-8)
    return torch.softmax(torch.stack([score, -score]) * 6, dim=0)


def project(values, fits):
    return torch.stack([ym + ((v-xm) @ xc.T) @ alpha
                        for v, (xm, ym, xc, alpha) in zip(values, fits)])


def choice(scores):
    r,b = scores
    return None if r == b else COLORS[int(b > r)]


def verdict(valid, correct, swapped):
    if not valid:
        return "UNRESOLVED"
    return "PREDICTION_MET" if correct >= 5 and correct-swapped >= 3 else "PREDICTION_MISSED"


def run(port, folder):
    keys, models = calibrate(port)
    tickets = write_archive(port, folder)
    arms = ("off", "read15", "read23", "swapped23", "teacher23", "text")
    hits = {arm: dict.fromkeys(TEST, 0) for arm in arms}
    blanks = {}
    invariant = True
    for name, world, path, digest in tickets:
        for i, role in enumerate(ROLES):
            bank = read_archive(port, path, digest)
            q = question(name, role)
            bare, off = port.call(q)
            weights = route(bare[15], keys)
            scores = {"off": off}
            for depth in (15, 23):
                projected = project(bank, models[depth])
                scores[f"read{depth}"] = port.call(q, (depth, "add", weights @ projected))[1]
                if depth == 23:
                    scores["swapped23"] = port.call(q, (23, "add", weights @ projected.flip(0)))[1]
            # Privileged controls and scoring access the episode labels only after numeric reads.
            fact = record(name, role, world[i])
            teacher, scores["text"] = port.call(question(name, role, fact + " "))
            scores["teacher23"] = port.call(q, (23, "replace", teacher[23]))[1]
            invariant &= off == blanks.setdefault((name, role), off)
            for arm in arms:
                hits[arm][name] += int(choice(scores[arm]) == world[i])
            emit("row", name=name, ticket=path.stem, archive_sha256=digest, wish=world[0],
                 visit=world[1], role=role, gold=world[i], prompt=q, attention=weights.tolist(),
                 logits_red_blue=scores)
    complete = {arm: sum(v==8 for v in counts.values()) for arm, counts in hits.items()}
    valid = invariant and complete["text"] >= 6 and complete["teacher23"] >= 6
    emit("summary", correct_per_name=hits, eight_of_eight=complete, blank_invariant=invariant,
         verdict=verdict(valid, complete["read23"], complete["swapped23"]))


if __name__ == "__main__":
    from transformers import AutoModelForCausalLM, AutoTokenizer
    torch.manual_seed(58)
    tok = AutoTokenizer.from_pretrained(MODEL, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(
        MODEL, local_files_only=True, torch_dtype=torch.bfloat16, device_map="auto")
    with torch.inference_mode(), TemporaryDirectory(dir=".") as folder:
        port = Port(model, tok)
        emit("setup", config_sha256=hashlib.sha256((MODEL / "config.json").read_bytes()).hexdigest(),
             shards=[(p.name,p.stat().st_size) for p in sorted(MODEL.glob("*.bin"))],
             train=TRAIN, test=TEST, writer_and_router=15, read_depths=[15,23], tokens=port.colors,
             width=model.config.hidden_size, dtype=str(model.dtype), protocol="zhiwei_61_prediction.md")
        run(port, Path(folder))
