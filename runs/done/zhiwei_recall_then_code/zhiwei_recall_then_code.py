"""Round 63: hand off the model-selected color to a fresh digit-only forward pass."""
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


def report_prompt(color, mapping):
    return (f"[INST] Recalled door color: {color}. Report red as {mapping[0]} and blue as "
            f"{mapping[1]}. Reply with the digit only. [/INST] Answer:")


def report(port, color, mapping):
    # No name, role, archive, ground truth, new injection, or shared KV.
    prompt = report_prompt(color, mapping)
    shared, tokens = digit_readout(port, prompt)
    _, scores = port.call(prompt, digits=True)
    return dict(prompt=prompt, shared_prefix=shared, token_ids=tokens, logits_1_2=scores)


def mapped(color, mapping):
    return mapping[COLORS.index(color)] if color in COLORS else None


def verdict(valid, template_hits, complete, direct):
    if not valid:
        return "UNRESOLVED"
    met = template_hits == 4 and complete >= 7 and complete - direct >= 4
    return "PREDICTION_MET" if met else "PREDICTION_MISSED"


def run(port, folder):
    keys, fits = calibrate(port)
    tickets = write_archive(port, folder)
    index = "".join(f"{path.stem} {digest}\n" for _, _, path, digest in tickets)
    bank_hash = hashlib.sha256(index.encode("ascii")).hexdigest()
    counts = {a: dict.fromkeys(TEST, 0) for a in ("self_report", "direct", "text", "flipped", "blank")}
    recall_hits = dict.fromkeys(TEST, 0)
    by_template = {}
    repeatable = True
    for name, world, path, digest in tickets:
        for i, role in enumerate(ROLES):
            archive = read_archive(port, path, digest)
            values = project(archive, fits[23])
            question_text = question(name, role)
            bare, _ = port.call(question_text)
            weights = route(bare[15], keys)
            _, scores = port.call(question_text, (23, "add", weights @ values))
            recalled = choice(scores, COLORS)
            emit("recall", name=name, ticket=path.stem, role=role, archive_sha256=digest,
                 prompt=question_text, logits_red_blue=scores, handoff=recalled,
                 attention=weights.tolist())
            recall_hits[name] += int(recalled == world[i])
            for mapping in MAPPINGS:
                reports = {"blank": report(port, "unavailable", mapping)}
                if recalled is not None:
                    other = COLORS[1-COLORS.index(recalled)]
                    reports["self_report"] = report(port, recalled, mapping)
                    reports["flipped"] = report(port, other, mapping)
                # Track four unique legitimate stage-2 inputs; repeated prompts are not replicates.
                for arm, result in reports.items():
                    if arm != "blank":
                        color = recalled if arm == "self_report" else other
                        key = (color, mapping)
                        old = by_template.setdefault(key, result["logits_1_2"])
                        repeatable &= old == result["logits_1_2"]
                coded = coded_question(name, role, mapping)
                now, _ = port.call(coded, digits=True)
                _, direct = port.call(coded, (23, "add", route(now[15], keys) @ values), digits=True)
                text_prompt = coded_question(name, role, mapping, record(name, role, world[i]) + " ")
                _, text = port.call(text_prompt, digits=True)
                gold = mapped(world[i], mapping)
                digits = {arm: choice(result["logits_1_2"], DIGITS) for arm, result in reports.items()}
                digits.update(direct=choice(direct, DIGITS), text=choice(text, DIGITS))
                for arm in counts:
                    counts[arm][name] += int(digits.get(arm) == gold)
                emit("row", name=name, ticket=path.stem, archive_sha256=digest, wish=world[0],
                     visit=world[1], role=role, red_blue_codes=mapping, gold_digit=gold,
                     handoff=recalled, reports=reports, direct_prompt=coded, text_prompt=text_prompt,
                     direct_logits_1_2=direct, text_logits_1_2=text, selected_digits=digits)
    template_hits = sum(choice(scores, DIGITS) == mapped(color, mapping)
                        for (color, mapping), scores in by_template.items())
    full = {arm: sum(n == 16 for n in cases.values()) for arm, cases in counts.items()}
    valid = bank_hash == REFERENCE_BANKS and full["text"] >= 6 and repeatable
    emit("summary", correct_digits_per_name=counts, sixteen_correct=full, recall_hits=recall_hits,
         archive_index_sha256=bank_hash, unique_color_code_templates=len(by_template),
         templates_correct_of_four=template_hits, identical_template_scores=repeatable,
         eligible=valid, verdict=verdict(valid, template_hits, full["self_report"], full["direct"]))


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
             dtype=str(model.dtype), torch=torch.__version__, protocol="zhiwei_63_prediction.md")
        run(port, Path(folder))
