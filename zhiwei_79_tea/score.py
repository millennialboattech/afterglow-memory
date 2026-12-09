"""Offline scoring: python score.py output.txt (UTF-8 runner log)."""
import argparse
import json
import re
from collections import Counter, defaultdict
from pathlib import Path


def label(row, task):
    if row["stop"] != "eos":
        return None
    choices = "YES|NO|UNKNOWN" if task == "sip" else "WEAK|STRONG|UNKNOWN"
    m = re.fullmatch(r"(?:the answer is\s+)?(" + choices + r")[.!]?", row["decoded"].strip(), re.I | re.ASCII)
    return m[1].upper() if m else None


def score(rows, key):
    by_id = {r["id"]: r for r in rows}
    if len(rows) != len(by_id) or set(by_id) != {k["prompt_id"] for k in key}:
        raise ValueError("Incomplete, duplicate or foreign output IDs")
    counts = defaultdict(Counter)
    blocks = defaultdict(dict)
    seen = set()
    for k in key:
        i = k["prompt_id"]
        if i in seen:
            continue
        seen.add(i)
        name, worry, ending = k["episode"]
        arm, task = k["arm"], k["task"]
        out = label(by_id[i], task)
        correct = None if out is None else out == k["visible_gold"]
        counts[arm]["total"] += 1
        counts[arm]["unparsed"] += int(correct is None)
        counts[arm]["correct"] += int(correct is True)
        if task == "flavor" and arm == "topic":
            counts[arm]["worry_as_flavor"] += int(out == worry.upper())
        blocks[name, worry][arm, ending if arm != "topic" else "", task] = correct
    block_results = []
    for (name, worry), block in blocks.items():
        primary = [v for k, v in block.items() if k[0] in ("short", "topic")]
        if len(primary) != 10:
            raise ValueError("Expected eight short-note and two topic questions per block")
        status = "miss" if False in primary else "unknown" if None in primary else "pass"
        block_results.append(dict(name=name, worry=worry, status=status))
    tally = Counter(b["status"] for b in block_results)
    if tally["pass"] >= 3:
        verdict = "PREDICTION_MET"
    elif tally["pass"] + tally["unknown"] < 3:
        verdict = "PREDICTION_MISSED"
    else:
        verdict = "FORMAT_UNRESOLVED"
    return dict(verdict=verdict, blocks=block_results, counts=counts)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("log", type=Path)
    log = parser.parse_args().log
    key = [json.loads(s) for s in Path(__file__).with_name("tea_cards.jsonl").read_bytes().splitlines()]
    events = [json.loads(s) for s in log.read_text(encoding="utf-8-sig").splitlines() if s.startswith('{"stage":')]
    for model in ("mistral", "qwen"):
        run = [e for e in events if e.get("model") == model]
        if sum(e["stage"] == "complete" and e.get("count") == 72 for e in run) != 1:
            print(model, "RUN_INCOMPLETE")
            continue
        print(model, json.dumps(score([e for e in run if e["stage"] == "row"], key), indent=2))


if __name__ == "__main__":
    main()
