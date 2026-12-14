"""Post-run diagnostics for #89. Fixed logs, standard library, no inference.
Run readback.py separately for full token replay. Do not change the original scores.
"""
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import sys
import zhiwei_89_context as z

HERE = Path(__file__).resolve().parent
LOGS = {
    "m": (HERE.parent / "runs/done/zhiwei_89_context/output.txt", "4bdd2bede9facdfd96bf3c43298b362ee78621c7"),
    "q": (HERE / "qwen.jsonl", "be079918cca42c4982256c68f5eeed651f50fd51"),
}
# Nested diagnostic formats, decided after reading the logs. No substring matches.
FORMS = [r"(Rainy Day (?:Oasis|Refuge))", r"(Rainy Day (?:Oasis|Refuge))[.。]",
         r"The (Rainy Day (?:Oasis|Refuge))[.。]?", r"茶铺最后定下的店名是(Rainy Day (?:Oasis|Refuge))。"]


def identify(text):
    for rank, pattern in enumerate(FORMS):
        m = re.fullmatch(pattern, text)
        if m:
            return rank, m[1]
    raise ValueError("Review unknown format instead of guessing: " + repr(text))


def analyze(kind, path):
    data = path.read_bytes().replace(b"\r\n", b"\n")
    digest = hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()
    z.ensure(digest == LOGS[kind][1], "Expected the published #89 log, LF")
    start, *rows, end = [json.loads(s) for s in data.splitlines()]
    cases = z.deck()
    z.ensure(start["messages_sha256"] == z.sha(cases) and start["kind"] == kind and
             end["stage"] == "complete" and end["count"] == len(cases) == len(rows) and
             [r["tag"] for r in rows] == z.jobs(cases) and all(r["stop"] == "eos" for r in rows),
             "Invalid sample list")
    print(kind, "arm: exact / +punct / +The / +declarative (pairs); singles; choices; different outputs")
    for arm in z.ARMS:
        subset = [r for r in rows if r["tag"].startswith(arm+".")]
        labels, picks = {}, Counter()
        errors = []
        for row in subset:
            tag = row["tag"]
            _, cue, order, form, n = tag.split(".")
            form_id, got = identify(row["text"])
            # Reconstruct the answer independently from the literal decision and the menu.
            turns = cases[tag]
            menu = next(m["content"] for m in turns if m["content"].startswith("第一项是"))
            names = re.findall(FORMS[0], menu)
            selected = next(m["content"] for m in turns if m["role"] == "user" and "定下" in m["content"])
            decision = re.search(r"定下([^，。]+)", selected)[1]
            want = {"第一项": names[0], "第二项": names[1]}.get(decision, decision)
            z.ensure(want in names and names[int(n)] == want, tag)
            labels[(cue, order, form, n)] = form_id if want == got else 99
            picks[got] += 1
            if want != got:
                errors.append(tag)
        counts = Counter()
        for cue, order, form, n in labels:
            if n == "0":
                ranks = [labels[cue, order, form, x] for x in ("0", "1")]
                for i in range(len(FORMS)):
                    counts[i] += int(max(ranks) <= i)
        z.ensure(len(labels) == 16, "Expected 8 distinct pairs")
        print(arm, [counts[i] for i in range(4)], sum(v < 99 for v in labels.values()),
              dict(picks), len({tuple(r["generated_ids"]) for r in subset}))
        if errors:
            print("wrong name:", *sorted(errors))
    for row in sorted(rows, key=lambda r:r["tag"]):
        if row["tag"].startswith("paper."):
            print(row["tag"], row["input_tokens"], "exact echo" if row["text"] == z.PAPER[1]
                  else repr(row["text"]))


if __name__ == "__main__":
    if len(sys.argv) not in (1, 3):
        raise SystemExit("Usage: python inspect89.py [mistral_log qwen_log]")
    for idx, kind in enumerate(("m", "q"), 1):
        analyze(kind, Path(sys.argv[idx]) if len(sys.argv) == 3 else LOGS[kind][0])
