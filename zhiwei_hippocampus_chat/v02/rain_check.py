"""Offline companion to 数字海马体升级到 v0.2. Synthetic rows, tokenizer only.

The selector sees no scenario, answer, gold IDs, private DB or #87 topic tags.
It retrieves possible evidence; it does not decide the name.
"""
import argparse
from contextlib import closing
import hashlib
import importlib.util
import json
from pathlib import Path
import platform
import re
from tempfile import TemporaryDirectory

import transformers


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    obj = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(obj)
    return obj


# Narrow grammar for one archived session with a single user. These cues
# nominate quotes; even a matching sentence is not proof of a decision.
MENU = re.compile(r"(?m)^\s*1[.、]\s*\S[^\n]*\n\s*2[.、]\s*\S")
CUE = re.compile(r"^(?:我(?:改)?选第|我撤回|改成第|刚才的选择|先别定)")
TOPIC = re.compile(r"^说回([^。]+)。")


def select(rows, query, terms):
    if len({row["session"] for row in rows}) > 1:
        return "multiple_sessions", []
    menus, chains, unresolved = {}, {}, set()
    for row in rows:
        i, user = row["id"], row["user_text"].strip()
        # A user's choice can refer only to a list already on the table.
        topic = TOPIC.match(user)
        if CUE.match(user[topic.end():] if topic else user):
            targets = list(menus)
            if topic:
                targets = [k for k in menus if terms(topic.group(1)) & menus[k]]
            if len(targets) == 1:
                chains[targets[0]].append(i)
            else:
                unresolved.update(targets or menus)
        if MENU.search(row["assistant_text"]):
            menus[i] = terms(user)
            chains[i] = [i]
    hits = [k for k in menus if terms(query) & menus[k]]
    if not hits:
        return "no_anchor", []
    if len(hits) != 1 or hits[0] in unresolved:
        return "ambiguous", []
    return "quotes_only", chains[hits[0]]


def digest(tokens):
    return hashlib.sha256(json.dumps(tokens, separators=(",", ":")).encode()).hexdigest()


def second_look(chat, reader, rows, query, anchor, *, both=False):
    """Alternative input, not an additional generation. Only for the single-menu fixture."""
    menu_ids = [r["id"] for r in rows if MENU.search(r["assistant_text"])]
    if menu_ids != [anchor]:
        return None
    evidence = []
    for row in rows:
        if row["id"] < anchor:
            continue
        excerpt = [row["id"], "user", row["user_text"]]
        if both or row["id"] == anchor:
            excerpt.extend(["assistant", row["assistant_text"]])
        evidence.append(excerpt)
    note = "Both roles retained." if both else "Later assistant replies omitted."
    text = (chat.POLICY + "\n\nArchive excerpts by turn. " + note + "\n"
            + json.dumps(evidence, ensure_ascii=False, separators=(",", ":"))
            + "\nCurrent user:\n" + query)
    ids = reader.encode_messages([dict(role="user", content=text)])
    fits = len(ids) <= reader.input_budget
    return dict(tokens=len(ids), fits=fits, sha256=digest(ids) if fits else None,
                user_turns=[e[0] for e in evidence] if fits else [],
                assistant_turns=[e[0] for e in evidence if len(e) == 5] if fits else [])


def inspect(chat, prev, tokenizer, path, spoken, budget, query):
    with closing(chat.open_memory(path)) as db:
        for i, (u, a) in enumerate(spoken, 1):
            db.execute("INSERT INTO turns VALUES(?,?,?,?,?,?)",
                       (i, "first", f"2026-12-11T18:0{i-1}:00Z", u, a, "[]"))
        db.commit()
        rows = list(db.execute("SELECT * FROM turns ORDER BY id"))
        reader = prev.InputProbe(tokenizer)
        reader.input_budget = budget
        _, _, old = chat.exchange(db, "return", query, reader, native=True)
        status, chosen = select(rows, query, chat.terms)

        def encode(ids):
            selected = [r for r in rows if r["id"] in ids]
            return reader.encode_messages(chat.native_messages(selected, query, []))

        def view(ids):
            tokens = encode(ids)
            fits = len(tokens) <= budget
            return dict(turns=ids, tokens=len(tokens), fits=fits,
                        sha256=digest(tokens) if fits else None)

        if reader.captured != encode(old):
            raise ValueError("v0.1 input reconstruction differs")
        result = dict(query=query, budget=budget, old=view(old), all=view([r["id"] for r in rows]))
        proposed = view(chosen) if chosen else None
        if proposed and not proposed["fits"]:
            status = "budget_gap"
        result.update(status=status, candidate=proposed,
                      proposal_ids=chosen if status == "quotes_only" else [])
        if chosen and (status == "budget_gap" or
                       any(r["id"] >= chosen[0] and r["id"] not in chosen for r in rows)):
            result["second"] = second_look(chat, reader, rows, query, chosen[0])
            result["both"] = second_look(chat, reader, rows, query, chosen[0], both=True)
        return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tokenizer", type=Path, required=True)
    base = Path(__file__).resolve().parents[1]
    parser.add_argument("--probe-dir", type=Path, default=base.parent / "zhiwei_87_revisions")
    args = parser.parse_args()
    chat = module("teahouse", base / "chat.py")
    prev = module("round87", args.probe_dir / "probe.py")
    tok = transformers.AutoTokenizer.from_pretrained(args.tokenizer, local_files_only=True)
    template = hashlib.sha256(tok.get_chat_template().encode()).hexdigest()
    if template != prev.TEMPLATE:
        raise ValueError("Use the #87 template for this replay")
    print(json.dumps(dict(python=platform.python_version(), transformers=transformers.__version__,
                          template=template, generation=False, source="synthetic")))

    def fixture(value, gap=True, explicit=False):
        return [(u, a) for _, u, a in prev.fixture(value, gap, explicit)]

    with TemporaryDirectory() as tmp:
        def run(label, spoken, budget=3840, query=prev.QUESTION):
            out = inspect(chat, prev, tok, Path(tmp) / (label + ".db"), spoken, budget, query)
            print(json.dumps(dict(case=label, **out), ensure_ascii=False))
            return out

        for scenario, gap, explicit in (("implicit", False, False), ("gap", True, False),
                                        ("explicit_gap", True, True)):
            for name, value in prev.REVISIONS.items():
                run(scenario + "_" + name, fixture(value, gap, explicit))
        for name, value in prev.REVISIONS.items():
            run("tight_" + name, fixture(value), 300)
        run("too_small", fixture(prev.REVISIONS["withdraw"]), 260)
        run("two_lists", fixture("我改选第二项。")[:2] +
            [("请给杯垫列两个图案。", "1. 花朵\n2. 雨滴"), ("我改选第二项。", "收到。")])
        run("nonliteral", fixture("算了，牌子暂时别刻，等我重新拿主意。"))
        run("tight_nonliteral", fixture("算了，牌子暂时别刻，等我重新拿主意。"), 300)
        run("overflow", fixture("算了，牌子暂时别刻，等我重新拿主意。")[:2] +
            [("窗外的雨还没有停。" * 15, "嗯。"), ("我撤回之前的决定。", "收到。")], 260)
        run("quoted", fixture("有人提议“改成第二项”，我不同意。"))
        run("no_anchor", [("我去烧水。", "好。")])
        # Negative control: the only distinguishing words belong to the assistant.
        for label, line in [("tagline_a", "雨声正好，坐一会儿。"), ("tagline_b", "门里有茶，檐下有灯。")]:
            run(label, fixture("unused")[:2] + [("你想给茶铺写一句什么标语？", line),
                ("就用你这句吧。", "好。")], query="你上回给茶铺写的标语是什么？")


if __name__ == "__main__":
    main()
