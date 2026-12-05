"""Offline paired replay. Run from any directory in a checkout containing rounds 61/63."""
from collections import Counter
import hashlib
import itertools
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def events(run, expected_blob):
    raw = (ROOT / "runs" / "done" / run / "output.txt").read_bytes()
    for data in (raw, raw.replace(b"\r\n", b"\n")):
        header = f"blob {len(data)}\0".encode()
        if hashlib.sha1(header + data).hexdigest() == expected_blob:
            return [json.loads(line) for line in data.decode("utf-8-sig").splitlines()
                    if line.lstrip().startswith("{")]
    raise ValueError(f"archive mismatch: {run}")


def choice(scores, labels):
    a, b = scores
    return None if a == b else labels[int(b > a)]


def run():
    prior = events("zhiwei_sealed_doors", "db82d2f124d510e5915858c7dcd43509e3046907")
    later = events("zhiwei_recall_then_code", "95fdb32162a241242f76adbb766131055e41b7f8")
    recalls = {(r["ticket"], r["role"]): r for r in later if r["stage"] == "recall"}
    reports = {}
    for r in later:
        if r["stage"] != "row":
            continue
        earlier = recalls[r["ticket"], r["role"]]
        assert r["handoff"] == earlier["handoff"] and r["archive_sha256"] == earlier["archive_sha256"]
        key = (r["handoff"], tuple(r["red_blue_codes"]))
        values = r["reports"]["self_report"]["logits_1_2"]
        if reports.setdefault(key, values) != values:
            raise ValueError(f"nonrepeatable template {key}")
    mappings = (("1", "2"), ("2", "1"))
    colors = ("red", "blue")
    assert set(reports) == set(itertools.product(colors, mappings))
    rows = []
    paired = Counter()
    seen = set()
    for r in prior:
        if r["stage"] != "row":
            continue
        key = (r["ticket"], r["role"])
        rec = recalls[key]
        assert key not in seen
        seen.add(key)
        assert rec["name"] == r["name"] and rec["archive_sha256"] == r["archive_sha256"]
        assert rec["logits_red_blue"] == r["logits_red_blue"]["read23"]
        assert rec["handoff"] == choice(rec["logits_red_blue"], colors)
        if r["visit"] == r["wish"]:
            continue
        gold = r[r["role"]]
        strength = []
        for arm in ("read23", "swapped23"):
            logits = r["logits_red_blue"][arm]
            pick = choice(logits, colors)
            codes = [choice(reports[pick, m], ("1", "2")) if pick else None for m in mappings]
            gap = abs(logits[0] - logits[1])
            strength.append(gap)
            rows.append(dict(ticket=key[0], role=key[1], name=r["name"], arm=arm, gold=gold,
                             handoff=pick, digits=codes, gap=gap,
                             correct=codes == [m[colors.index(gold)] for m in mappings]))
        a, b = strength
        paired["normal_larger" if a>b else "swapped_larger" if b>a else "equal"] += 1
    assert seen == set(recalls) and len(seen) == len(rows) == 64
    cutoff = sorted((r["gap"] for r in rows), reverse=True)[31]
    kept = []
    for r in rows:
        r["keep"] = r["gap"] >= cutoff
        if r["keep"]:
            kept.append(r)
        print(json.dumps(r))
    hits = sum(r["correct"] for r in kept)
    base = sum(r["correct"] for r in rows)
    rate, baseline = hits/len(kept), base/len(rows)
    print(json.dumps(dict(cutoff=cutoff, kept=len(kept), hits=hits, all_hits=base, total=len(rows),
                          kept_by_role={role: [sum(r["correct"] for r in kept if r["role"]==role),
                                               sum(r["role"]==role for r in kept)] for role in ("wish","visit")},
                          pairs=paired, verdict="MET" if rate >= .75 and rate-baseline >= .15 else "MISSED")))


if __name__ == "__main__":
    run()
