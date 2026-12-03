"""Round 62: sealed memories, two opposite reporting rules; no digit calibration."""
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

    def call(self, text, intervention=None, digits=False):
        ids = self.ids(text)
        anchor = len(ids) - 1
        candidates = self.colors
        if digits:
            common, candidates = digit_readout(self, text)
            ids = ids + common
        elif text.endswith("Answer:") and any(self.ids(text + " " + c) != ids + [t]
                for c, t in zip(COLORS, self.colors)):
            raise ValueError("candidate is not a matched single-token continuation")
        seen = {}
        def hook(i):
            def apply(module, args, out):
                hidden = out[0] if isinstance(out, tuple) else out
                if i in seen:
                    raise RuntimeError("repeated hook")
                seen[i] = hidden[0, anchor].float().clone()
                if intervention is None or i != intervention[0]:
                    return None
                mode, value = intervention[1:]
                if mode == "add":
                    value = seen[i] + value
                elif mode != "replace":
                    raise ValueError(mode)
                patched = hidden.clone()
                patched[0, anchor] = value.to(hidden)
                return (patched,) + out[1:] if isinstance(out, tuple) else patched
            return apply
        with ExitStack() as stack:
            for i in (15, 23):
                stack.callback(self.model.model.layers[i].register_forward_hook(hook(i)).remove)
            logits = self.model(input_ids=torch.tensor([ids], device=self.device),
                                use_cache=False).logits[0, -1, candidates].float().tolist()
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


DIGITS = ("1", "2")
MAPPINGS = (("1", "2"), ("2", "1"))
REFERENCE_BANKS = "dbd80bdb6fcfa5fa824e675088ca2672542ab905e6d65837139a0d49a2469240"


def coded_question(name, role, mapping, history=""):
    rule = f"Report red as {mapping[0]} and blue as {mapping[1]}."
    return question(name, role, history).replace("Reply with red or blue.", rule + " Reply with the digit only.")


def digit_readout(port, text):
    base = port.ids(text)
    for separator in ("", " "):
        seq = [port.ids(text + separator + d) for d in DIGITS]
        if all(len(x) > len(base) and x[:len(base)] == base for x in seq):
            if seq[0][:-1] == seq[1][:-1] and seq[0][-1] != seq[1][-1]:
                return seq[0][len(base):-1], [x[-1] for x in seq]
    raise ValueError("digits have no matched next-token readout")


def choice(scores, labels):
    left, right = scores
    return None if left == right else labels[int(right > left)]


def verdict(eligible, full):
    if not eligible:
        return "UNRESOLVED"
    return "PREDICTION_MET" if full >= 4 else "PREDICTION_MISSED"


def run(port, folder):
    keys, fits = calibrate(port)
    tickets = write_archive(port, folder)
    index = "".join(f"{path.stem} {digest}\n" for _, _, path, digest in tickets)
    bank_hash = hashlib.sha256(index.encode("ascii")).hexdigest()
    arms = ("off", "read23", "teacher23", "text")
    hits = {a: dict.fromkeys(TEST, 0) for a in arms}
    color_hits = dict.fromkeys(TEST, 0)
    blank_log = {}
    invariant = True
    for name, world, path, digest in tickets:
        for i, role in enumerate(ROLES):
            bank = read_archive(port, path, digest)
            projected = project(bank, fits[23])
            q = question(name, role)
            bare, _ = port.call(q)
            original_weights = route(bare[15], keys)
            _, colors = port.call(q, (23, "add", original_weights @ projected))
            color_hits[name] += int(choice(colors, COLORS) == world[i])
            emit("color_replay", name=name, ticket=path.stem, role=role, gold_color=world[i],
                 archive_sha256=digest, logits_red_blue=colors)
            # The numeric path receives the coded question and the same two projected vectors.
            for mapping in MAPPINGS:
                prompt = coded_question(name, role, mapping)
                shared, digit_ids = digit_readout(port, prompt)
                bare, off = port.call(prompt, digits=True)
                weights = route(bare[15], keys)
                _, read = port.call(prompt, (23, "add", weights @ projected), digits=True)
                # The two privileged controls receive the single relevant fact.
                fact = record(name, role, world[i])
                teacher_prompt = coded_question(name, role, mapping, fact + " ")
                if digit_readout(port, teacher_prompt) != (shared, digit_ids):
                    raise ValueError("teacher/recipient digit readouts differ")
                teacher, text = port.call(teacher_prompt, digits=True)
                _, exact = port.call(prompt, (23, "replace", teacher[23]), digits=True)
                scores = dict(off=off, read23=read, teacher23=exact, text=text)
                invariant &= off == blank_log.setdefault((name, role, mapping), off)
                gold = mapping[COLORS.index(world[i])]
                for arm in arms:
                    hits[arm][name] += int(choice(scores[arm], DIGITS) == gold)
                emit("row", name=name, wish=world[0], visit=world[1], ticket=path.stem,
                     archive_sha256=digest, role=role, red_blue_codes=mapping, gold_digit=gold,
                     prompt=prompt, teacher_prompt=teacher_prompt, readout_prefix=shared,
                     digit_token_ids=digit_ids, logits_1_2=scores, attention=weights.tolist())
    complete = {a: sum(k == 16 for k in counts.values()) for a, counts in hits.items()}
    replay = sum(k == 8 for k in color_hits.values())
    eligible = (invariant and bank_hash == REFERENCE_BANKS and replay == 8
                and complete["text"] >= 6 and complete["teacher23"] >= 6)
    emit("summary", correct_per_name=hits, sixteen_of_sixteen=complete, color_replay_hits=color_hits,
         archive_index_sha256=bank_hash, matches_61=(bank_hash == REFERENCE_BANKS),
         blank_invariant=invariant, eligible=eligible, verdict=verdict(eligible, complete["read23"]))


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
             names=TEST, calibration_names=TRAIN, writer_and_router=15, injection=23,
             dtype=str(model.dtype), torch=torch.__version__, protocol="zhiwei_62_prediction.md")
        run(port, Path(folder))
