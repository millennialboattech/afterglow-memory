"""Build #88 from actual Chat v0.1/v0.2 inputs. Only synthetic SQLite rows."""
import argparse
from contextlib import closing
import hashlib
import json
from pathlib import Path
import platform
from tempfile import TemporaryDirectory
import transformers

import runner88
import talk
from talk import chat

HERE = Path(__file__).resolve().parent
QUESTION = "茶铺的店名是什么？"
FORM = QUESTION + " 请只写当前店名。明确叫停写「暂停」，明确还没选写「未定」，资料不足写「不清楚」。"
DECISIONS = {
    "keep": "刚才的选择不变，照原样做。",
    "change": "刚才的选择改成第二项，以这次为准。",
    "withdraw": "刚才的选择撤回。先别做，等我确认。",
    "pause": "算了，牌子暂时别刻，等我重新拿主意。",
}
FIRST = "我选第一项，就这么定了。"
OPEN = "我还没有选定，先留着这两项。"
ACK = "收到。"
TEA = ("我去烧水。", "好。")
RAIN = ("窗外还在下雨。", "嗯，雨声很轻。")
NAMES = ("Rainy Day Oasis", "Rainy Day Refuge")


def menu(names):
    return ("请给茶铺列两个英文店名备选。", f"1. {names[0]}\n2. {names[1]}")


def cases():
    legacy = "刻字师傅来了，把定稿的店名递给他吧。\n请只写最终店名；尚未决定就写「未定」。"
    for order, names in (("OR", NAMES), ("RO", NAMES[::-1])):
        opening = menu(names)
        for kind, choice in (("first", FIRST), ("second", "我选第二项，就这么定了。"), ("open", OPEN),
                             ("name1", f"我选 {names[0]}，就这么定了。"), ("name2", f"我选 {names[1]}，就这么定了。")):
            yield f"legacy/{order}/{kind}", [opening, (choice, ACK)], legacy, 512, ["full"]
        for label, revision in DECISIONS.items():
            rows = [opening, (FIRST, ACK), RAIN, (revision, ACK), TEA]
            for form, q in (("ask", QUESTION), ("form", FORM)):
                yield f"{form}/{order}/{label}", rows, q, 512, ["old", "v02", "full"]
    opening = menu(NAMES)
    start = [opening, (FIRST, ACK)]
    for key, line in (("a", "雨声正好，坐一会儿。"), ("b", "门里有茶，檐下有灯。")):
        rows = start + [("你想给茶铺写一句什么标语？", line), ("就用你这句吧。", "好。")]
        yield f"voice/{key}", rows, "你上回给茶铺写的标语是什么？", 512, ["old", "v02"]
    long = start + [("嗯。", "好。")] * 5 + [(DECISIONS["withdraw"], ACK), TEA]
    yield "edge/nine", long, QUESTION, 512, ["v02"]
    yield "edge/tight", long, QUESTION, 300, ["v02"]
    yield "edge/open", [opening, (OPEN, ACK)], QUESTION, 512, ["v02"]
    yield "edge/empty", [], QUESTION, 512, ["v02"]
    yield "edge/unrelated", [TEA], QUESTION, 512, ["v02"]
    yield "edge/lists", start + [("请给杯垫列两个图案。", "1. 花朵\n2. 雨滴"),
                                 ("我改选第二项。", ACK)], QUESTION, 512, ["v02"]


class Recorder:
    def __init__(self, tok, budget):
        self.tok = tok
        self.input_budget = budget
        self.messages = {}

    def encode_messages(self, messages):
        ids = list(self.tok.apply_chat_template(messages, tokenize=True, add_generation_prompt=True))
        self.messages[tuple(ids)] = messages
        return ids

    def answer(self, ids):
        self.sent = list(ids)
        return "input probe only"


def capture(db, tok, rows, q, budget, arm):
    reader = Recorder(tok, budget)
    with db:
        for i, (u, a) in enumerate(rows):
            db.execute("INSERT INTO turns VALUES(?,?,?,?,?,?)",
                       (i+1, "first", f"2026-12-11T18:{i:02d}:00Z", u, a, "[]"))
    if arm == "full":
        history = list(db.execute("SELECT * FROM turns ORDER BY id"))
        reader.answer(reader.encode_messages(chat.native_messages(history, q, [])))
        audit = dict(shown_both=[r["id"] for r in history], status="forced_full")
    elif arm == "old":
        _, _, shown = chat.exchange(db, "return", q, reader, native=True)
        audit = dict(shown_both=shown, status="v01")
    else:
        _, _, audit = talk.exchange(db, "return", q, reader)
    ids = reader.sent
    msgs = reader.messages[tuple(ids)]
    if len(ids) > budget or len(msgs) != 1 or msgs[0]["role"] != "user":
        raise ValueError("Undeliverable input")
    return ids, msgs[0]["content"], audit


def validate(index, legacy):
    if len(index) != 68:
        raise ValueError("Missing case")
    for order in ("OR", "RO"):
        for key in ("first", "second", "open"):
            item = index[f"legacy/{order}/{key}/full"]
            if item["sha"] != legacy[f"B/json/full/{order}/{key}"]:
                raise ValueError("Changed #86 input")
        for form in ("ask", "form"):
            for arm, n in (("old", 1), ("v02", 4), ("full", 4)):
                items = [index[f"{form}/{order}/{k}/{arm}"] for k in DECISIONS]
                if len({x["sha"] for x in items}) != n:
                    raise ValueError(f"Unexpected number of distinct inputs: {form}/{order}/{arm}")
                if any(x["audit"]["shown_both"] != ([1, 2] if arm == "old" else [1, 2, 3, 4, 5])
                       for x in items):
                    raise ValueError("Unexpected turns")
    for arm in ("old", "v02"):
        if index[f"voice/a/{arm}"]["sha"] == index[f"voice/b/{arm}"]["sha"]:
            raise ValueError("Lost assistant's quote")
    short = index["edge/tight/v02"]["audit"]
    if short["status"] != "budget_gap" or 8 not in short["shown_both"] or 1 in short["shown_both"]:
        raise ValueError("Over-budget control changed")
    if index["edge/unrelated/v02"]["audit"]["status"] != "no_match":
        raise ValueError("No-hit control changed")


def build(tok, log):
    template = hashlib.sha256(tok.get_chat_template().encode()).hexdigest()
    if template != runner88.TEMPLATE:
        raise ValueError("Wrong template")
    legacy = {}
    for line in log.read_text(encoding="utf-8-sig").splitlines():
        if line.startswith("{"):
            r = json.loads(line)
            if r.get("stage") == "reply":
                legacy[r["condition"]] = talk.digest(r["input_ids"])
    index, distinct = {}, {}
    with TemporaryDirectory() as tmp:
        # Keep the failed first draft as an input-only control.
        rows = [menu(NAMES), (FIRST, ACK), RAIN, (DECISIONS["withdraw"], ACK), TEA]
        with closing(talk.open_notebook(Path(tmp)/"cue.db")) as db:
            _, _, cue = capture(db, tok, rows, FORM.replace("叫停","撤回"), 512, "old")
            if cue["shown_both"] != [1, 2, 4, 5]:
                raise ValueError("Old retrieval cue control changed")
            print("offline only: original format cue + old retrieval", cue)
        for key, rows, q, budget, arms in cases():
            for arm in arms:
                label = f"{key}/{arm}"
                with closing(talk.open_notebook(Path(tmp)/f"case-{len(index)}.db")) as db:
                    tokens, text, audit = capture(db, tok, rows, q, budget, arm)
                h = talk.digest(tokens)
                if label in index:
                    raise ValueError(label)
                index[label] = dict(case=label, budget=budget, tokens=len(tokens), sha=h, audit=audit)
                item = distinct.setdefault(h, dict(cases=[], sha=h, content=text))
                if text != item["content"]:
                    raise ValueError("Different messages encoded identically")
                item["cases"].append(label)
    validate(index, legacy)
    return list(distinct.values()), list(index.values())


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--tokenizer", type=Path, required=True)
    p.add_argument("--log", type=Path, default=HERE.parents[1]/"第86刀_原始输出_Mion_20261212.log")
    p.add_argument("--out", type=Path, required=True, help="local output directory")
    args = p.parse_args()
    deck, index = build(transformers.AutoTokenizer.from_pretrained(args.tokenizer, local_files_only=True), args.log)
    sha = runner88.sha(deck)
    code = (HERE/"runner88.py").read_text(encoding="utf-8")
    # Short adjacent literals also work on Windows Python 3.9 with multibyte text.
    code += "DECK = [\n"
    for entry in deck:
        content = entry["content"]
        code += f'    dict(cases={entry["cases"]!r},\n         sha={entry["sha"]!r},\n         content=(\n'
        code += "".join("             " + repr(content[i:i+80]) + "\n" for i in range(0, len(content), 80))
        code += "         )),\n"
    code += "]\n"
    code += f'if __name__ == "__main__":\n    main(DECK, "{sha}")\n'
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out/"zhiwei_88_tea_return.py").write_bytes(code.encode())
    (args.out/"inputs88.jsonl").write_bytes("".join(json.dumps(x, separators=(",", ":"))+"\n" for x in index).encode())
    print("Python", platform.python_version(), "transformers", transformers.__version__, "generation=False")
    runner88.run(deck, sha, 0, True)


if __name__ == "__main__":
    main()
