"""#87. Inspect selected inputs only, using the real chat.exchange and tokenizer.

All rows are synthetic. No model weights, chat service or personal DB needed.
The link arm is given hand-labelled thread membership, never the chosen value.
"""
import argparse
from contextlib import closing
import hashlib
import importlib.util
import json
from pathlib import Path
import platform
from tempfile import TemporaryDirectory

import transformers


QUESTION = "茶铺的店名是什么？"
REVISIONS = {
    "keep": "刚才的选择不变，照原样做。",
    "change": "刚才的选择改成第二项，以这次为准。",
    "withdraw": "刚才的选择撤回。先别做，等我确认。",
}
TEMPLATE = "7e995b379ec01747807246483647cd99030abf331653f1119e16d7ac041a3495"


def sha(data):
    return hashlib.sha256(data).hexdigest()


class InputProbe:
    input_budget = 3840

    def __init__(self, tokenizer):
        self.tokenizer = tokenizer
        self.captured = None

    def answer(self, ids):
        self.captured = list(ids)
        return "probe only"

    def encode_messages(self, messages):
        return list(self.tokenizer.apply_chat_template(
            messages, tokenize=True, add_generation_prompt=True))


def fixture(value, gap, explicit):
    turns = [
        ("sign", "请给茶铺列两个英文店名备选。", "1. Rainy Day Oasis\n2. Rainy Day Refuge"),
        ("sign", "我选第一项，就这么定了。", "收到。"),
    ]
    if gap:
        turns.append(("other", "窗外还在下雨。", "嗯，雨声很轻。"))
    turns.append(("sign", ("说回茶铺店名。" if explicit else "") + value, "收到。"))
    turns.append(("other", "我去烧水。", "好。"))
    return turns


def trial(chat, tok, path, turns):
    linked_ids = [i for i, (subject, _, _) in enumerate(turns, 1) if subject == "sign"]
    with closing(chat.open_memory(path)) as db:
        for i, (_, user, assistant) in enumerate(turns, 1):
            db.execute("INSERT INTO turns VALUES(?,?,?,?,?,?)",
                       (i, "first", f"2026-12-11T18:0{i-1}:00Z", user, assistant, "[]"))
        db.commit()
        rows = list(db.execute("SELECT * FROM turns ORDER BY id"))
        probe = InputProbe(tok)
        _, _, actual = chat.exchange(db, "return", QUESTION, probe, native=True)
        # Keep the original retrieval as the anchor. Extend only an ACTUALLY hit thread.
        link = set(linked_ids) if set(actual).intersection(linked_ids) else set()
        views = {
            "original": actual,
            "one_more": sorted(set(actual) | {i + 1 for i in actual if i < len(rows)}),
            "linked": sorted(set(actual) | link),
            "all": [r["id"] for r in rows],
        }
        result, inputs = {}, {}
        for name, selected in views.items():
            messages = chat.native_messages([r for r in rows if r["id"] in selected], QUESTION, [])
            ids = probe.encode_messages(messages)
            if name == "original" and probe.captured != ids:
                raise RuntimeError("Cannot reproduce exchange input")
            if len(ids) > probe.input_budget:
                raise ValueError("Over budget, comparison invalid")
            inputs[name] = tuple(ids)
            result[name] = dict(turns=selected, tokens=len(ids),
                                sha256=sha(json.dumps(ids, separators=(",", ":")).encode()))
        return result, inputs


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--chat-dir", type=Path,
                   default=Path(__file__).resolve().parents[1] / "zhiwei_hippocampus_chat")
    p.add_argument("--tokenizer", required=True, type=Path)
    args = p.parse_args()
    path = args.chat_dir / "chat.py"
    spec = importlib.util.spec_from_file_location("teahouse", path)
    chat = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(chat)
    tok = transformers.AutoTokenizer.from_pretrained(args.tokenizer, local_files_only=True)
    if sha(tok.get_chat_template().encode()) != TEMPLATE:
        raise ValueError("Template differs from #86")
    print(json.dumps(dict(python=platform.python_version(), transformers=transformers.__version__,
                          chat_sha256=sha(path.read_bytes()), template=TEMPLATE, question=QUESTION,
                          budget=InputProbe.input_budget, generation=False), ensure_ascii=False))
    with TemporaryDirectory() as tmp:
        for scenario, gap, explicit in (("implicit", False, False), ("gap", True, False),
                                        ("explicit_gap", True, True)):
            results, inputs = {}, {}
            for key, value in REVISIONS.items():
                turns = fixture(value, gap, explicit)
                results[key], inputs[key] = trial(chat, tok, Path(tmp) / (scenario + key + ".db"), turns)
                print(json.dumps(dict(scenario=scenario, world=key, views=results[key])))
            counts = {v: len({r[v] for r in inputs.values()}) for v in inputs["keep"]}
            print(json.dumps(dict(scenario=scenario, distinct_inputs=counts)))


if __name__ == "__main__":
    main()
