"""Score the paired runs offline: python score.py output.txt."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import re


def declared(text):
    m = re.match(r"^(YES|NO|UNKNOWN)(?:[.!](?=\s|$)|[ \t]*(?:\r?\n|$))", text.strip(), re.I | re.ASCII)
    return m[1].upper() if m else None


def score(rows, key):
    by_id = {r["id"]: r for r in rows}
    if len(rows) != 48 or len(by_id) != 48 or set(by_id) != {k["id"] for k in key}:
        raise ValueError("Missing, duplicate, or foreign case ID")
    groups = defaultdict(list)
    cells = defaultdict(Counter)
    strict = Counter()
    changed = {}
    for k in key:
        r = by_id[k["id"]]
        answer = declared(r["decoded"])
        status = "unparsed" if answer is None else "correct" if answer == k["gold"] else "wrong"
        groups[k["host"], k["host_first"]].append(status)
        cell = cells[k["subject"] + "_" + k["query"]]
        cell[status] += 1
        cell["cap"] += int(r["stop"] == "cap")
        if r["stop"] == "eos" and re.fullmatch(r"(?:YES|NO|UNKNOWN)[.!]?", r["decoded"].strip(), re.I | re.ASCII):
            strict["parsed"] += 1
            strict["correct"] += int(status == "correct")
        changed[k["host"], k["host_first"], k["subject"], k["tasted"], k["query"]] = answer
    blocks = {f"{name}_{'first' if first else 'second'}":
              ("miss" if "wrong" in outcomes else "unknown" if "unparsed" in outcomes else "pass")
              for (name, first), outcomes in groups.items()}
    n_pass = list(blocks.values()).count("pass")
    n_unknown = list(blocks.values()).count("unknown")
    verdict = "MET" if n_pass >= 3 else "MISSED" if n_pass + n_unknown < 3 else "FORMAT_UNRESOLVED"
    transitions = Counter()
    for (name, first, subject, tasted, query), answer in changed.items():
        if subject == "host":
            before = changed[name, first, "unnamed", tasted, query]
            transitions[query] += int(before == "UNKNOWN" and answer == tasted.upper())
    return dict(verdict=verdict, blocks=blocks, cells=cells, strict=strict, transitions=transitions)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("log", type=Path)
    log = parser.parse_args().log
    folder = Path(__file__).parent
    key = [json.loads(s) for s in (folder / "scoring_key.jsonl").read_bytes().splitlines()]
    deck_hash = hashlib.sha256((folder / "questions.jsonl").read_bytes()).hexdigest()
    events = [json.loads(s) for s in log.read_text(encoding="utf-8-sig").splitlines() if s.startswith('{"stage":')]
    for model in ("mistral", "qwen"):
        run = [e for e in events if e.get("model") == model]
        if (sum(e["stage"] == "setup" and e.get("deck_sha256") == deck_hash for e in run) != 1
                or sum(e["stage"] == "complete" and e.get("count") == 48 for e in run) != 1):
            print(model, "RUN_INCOMPLETE_OR_DECK_MISMATCH")
            continue
        print(model, json.dumps(score([e for e in run if e["stage"] == "row"], key), indent=2))
