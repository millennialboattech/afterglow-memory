"""Game 81. External episodic memory, exact event key, frozen Mistral reader."""
import argparse
import hashlib
import json
import re
import sqlite3
import tempfile
from contextlib import closing
from pathlib import Path


MODEL = Path(r"D:\qcr\EntropyDrivenAI\models")
CONFIG_SHA = "cf25cdf4719f181d1d1d371973285d9afe9afde0d0c6a6fd48de857555ce1e0d"
PEOPLE = [("Pia", "Gail"), ("Nora", "Milo"), ("Tara", "Leon"), ("Iris", "Omar")]
EVENTS = ["Cedar", "Larch", "Maple", "Birch", "Oak", "Elm", "Ash", "Hazel"]


def emit(kind, **fields):
    print(json.dumps(dict(kind=kind, **fields), ensure_ascii=True), flush=True)


def digest(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def experience(world, i):
    pair = PEOPLE[i % len(PEOPLE)]
    actor = pair[(world + i // len(PEOPLE)) % 2]
    action = "tasted the tea" if i < 4 else "rang the bell"
    activity = f"{actor} {action}."
    return f"At the {EVENTS[i]} gathering both {pair[0]} and {pair[1]} attended. {activity}"


def write_bank(path, episodes):
    with closing(sqlite3.connect(str(path))) as db, db:
        db.execute("CREATE TABLE episodes (event TEXT PRIMARY KEY, source TEXT, body TEXT, sha TEXT)")
        for event, source, body in episodes:
            db.execute("INSERT INTO episodes VALUES (?, ?, ?, ?)", (event, source, body, digest(body)))


def read_bank(path, event):
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        row = db.execute("SELECT source, body, sha FROM episodes WHERE event=?", (event,)).fetchone()
    if row is None:
        return None
    source, body, sha = row
    if digest(body) != sha:
        raise ValueError("stored body and digest disagree")
    return dict(source=source, body=body, sha=sha)


def deck(folder):
    paths = [folder / (name + ".sqlite") for name in ("a", "b", "blank")]
    for world in (0, 1):
        write_bank(paths[world], [(event, f"synthetic/{world}/{i}", experience(world, i))
                                  for i, event in enumerate(EVENTS)])
    write_bank(paths[2], [])
    for i, event in enumerate(EVENTS):
        action = "tasted the tea" if i < 4 else "rang the bell"
        question = (f"Who {action} at the {event} gathering? Give only the name. "
                    "If the record does not say, answer UNKNOWN.")
        for world in (0, 1):
            for arm in ("normal", "empty", "direct", "swap"):
                if arm == "direct":
                    body = experience(world, i)
                    rec = dict(source=f"synthetic/{world}/{i}", body=body, sha=digest(body))
                else:
                    bank = {"normal": world, "empty": 2, "swap": 1 - world}[arm]
                    rec = read_bank(paths[bank], event)
                text = rec["body"] if rec else "(no record)"
                yield dict(event=event, world=world, arm=arm, record=rec,
                           prompt=f"Record: {text}\n{question}")


def check(rows, folder):
    assert len(rows) == 64
    indexed = {(r["event"], r["world"], r["arm"]): r for r in rows}
    assert len(indexed) == len(rows)
    for i, event in enumerate(EVENTS):
        for w in (0, 1):
            normal, empty, direct, swap = [indexed[event, w, arm] for arm in ("normal", "empty", "direct", "swap")]
            assert normal["record"] == direct["record"] and normal["prompt"] == direct["prompt"]
            assert swap["record"] == indexed[event, 1-w, "normal"]["record"]
            assert empty["record"] is None and normal["prompt"] != swap["prompt"]
            assert normal["record"]["source"] == f"synthetic/{w}/{i}"
    assert read_bank(folder / "a.sqlite", "absent") is None
    path = folder / "damaged.sqlite"
    write_bank(path, [("probe", "selfcheck", "old")])
    with closing(sqlite3.connect(str(path))) as db, db:
        db.execute("UPDATE episodes SET body='changed'")
    try:
        read_bank(path, "probe")
    except ValueError:
        return
    raise AssertionError("read an internally inconsistent row")


def label(text, i):
    allowed = PEOPLE[i % len(PEOPLE)] + ("UNKNOWN",)
    answer = re.sub(r"[.!]$", "", text.strip()).strip().casefold()
    return next((word for word in allowed if word.casefold() == answer), "OTHER")


def run_model(rows):
    import torch
    import transformers
    from transformers import AutoModelForCausalLM, AutoTokenizer

    if hashlib.sha256((MODEL / "config.json").read_bytes()).hexdigest() != CONFIG_SHA:
        raise ValueError("checkpoint configuration mismatch")
    tokenizer = AutoTokenizer.from_pretrained(MODEL, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(MODEL, torch_dtype=torch.bfloat16,
                                                 device_map="auto", local_files_only=True).eval()
    device = model.get_input_embeddings().weight.device
    emit("setup", torch=torch.__version__, transformers=transformers.__version__, config_sha=CONFIG_SHA,
         cap=48, greedy=True, scope="synthetic exact-key external text memory")
    answers = {}
    with torch.inference_mode():
        for row in rows:
            ids = [tokenizer.bos_token_id] + tokenizer.encode("[INST] " + row["prompt"] + " [/INST]",
                                                              add_special_tokens=False)
            inputs = torch.tensor([ids], device=device)
            out = model.generate(input_ids=inputs, attention_mask=torch.ones_like(inputs), do_sample=False,
                                 num_beams=1, max_new_tokens=48, pad_token_id=tokenizer.eos_token_id,
                                 eos_token_id=tokenizer.eos_token_id)
            generated = out[0, len(ids):].tolist()
            text = tokenizer.decode(generated, skip_special_tokens=True)
            i = EVENTS.index(row["event"])
            result = label(text, i)
            answers[i, row["world"], row["arm"]] = result
            emit("answer", **row, generated=generated, text=text, label=result,
                 stop="eos" if generated[-1] == tokenizer.eos_token_id else "cap")
    counts = {}
    for arm in ("normal", "empty", "direct", "swap"):
        pairs = 0
        for i in range(len(EVENTS)):
            ok = []
            for w in (0, 1):
                expected = PEOPLE[i % 4][(w + i // 4 + int(arm == "swap")) % 2]
                ok.append(answers[i, w, arm] == ("UNKNOWN" if arm == "empty" else expected))
            pairs += int(all(ok))
        counts[arm] = pairs
    emit("complete", generations=len(answers), paired_out_of_eight=counts)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true", help="exercise the storage path without loading a model")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="zhiwei_81_", dir=".") as tmp:
        folder = Path(tmp)
        rows = list(deck(folder))
        check(rows, folder)
        emit("storage_check", cases=len(rows), banks=3, tampered_body_rejected=True,
             missing_key_returned_empty=True, model_executed=False)
        if not args.check:
            run_model(rows)
