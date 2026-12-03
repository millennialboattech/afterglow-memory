"""Re-score round 61 from raw red/blue logits. Python standard library only."""
import argparse
from collections import Counter, defaultdict
import hashlib
from itertools import product
import json
import math
from pathlib import Path
import re
from statistics import median

ARCHIVE = Path(__file__).resolve().parent / "runs/done/zhiwei_sealed_doors/output.txt"
PUBLISHED_SHA256 = "c32837d1f9974a10ed1f1a10e7d63f10f1b6608592b0bf830be11fbc995fe327"
NAMES = ("Gail", "Hugo", "Iris", "Jude", "Kira", "Leon", "Maya", "Noel")
COLORS = ("red", "blue")
ROLES = ("wish", "visit")
ARMS = ("off", "read15", "read23", "swapped23", "teacher23", "text")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def verify(data):
    stages = [json.loads(line) for line in data.decode("utf-8-sig").splitlines()
              if line.lstrip().startswith("{")]
    expected = ["setup"] + ["sealed"] * 32 + ["row"] * 64 + ["summary"]
    require([r["stage"] for r in stages] == expected, "missing, reordered or extra events")
    setup = stages[0]
    require(tuple(setup["test"]) == NAMES and not set(NAMES).intersection(setup["train"]),
            "test names or calibration split changed")
    seals = {}
    for record in stages[1:33]:
        digest = record["sha256"]
        require(record["size"] == 32768 and re.fullmatch("[0-9a-f]{64}", digest),
                "unexpected archive size or digest")
        seals[record["ticket"]] = digest
    require(len(seals) == len(set(seals.values())) == 32, "duplicate ticket or archive digest")

    seen = set()
    ticket_worlds = defaultdict(set)
    ticket_roles = defaultdict(set)
    off = defaultdict(set)
    hits = {a: dict.fromkeys(NAMES, 0) for a in ARMS}
    margins = defaultdict(list)
    swapped = defaultdict(Counter)
    for row in stages[33:-1]:
        name, wish, visit, role = (row[k] for k in ("name", "wish", "visit", "role"))
        ticket = row["ticket"]
        require(role in ROLES and row["gold"] == row[role], "gold does not match requested slot")
        require(ticket in seals and seals[ticket] == row["archive_sha256"], "ticket digest mismatch")
        seen.add((name, wish, visit, role))
        ticket_worlds[ticket].add((name, wish, visit))
        ticket_roles[ticket].add(role)
        scores = row["logits_red_blue"]
        require(set(scores) == set(ARMS), "missing or extra arm")
        off[name, role].add(tuple(scores["off"]))
        for arm, values in scores.items():
            red, blue = values
            require(math.isfinite(red) and math.isfinite(blue), "non-finite logit")
            pick = "red" if red > blue else "blue" if blue > red else None
            ok = pick == row[role]
            hits[arm][name] += int(ok)
            margin = red - blue if row[role] == "red" else blue - red
            margins[arm].append(margin)
            if arm == "swapped23":
                outcome = "tie" if pick is None else "correct" if ok else "wrong"
                swapped["same" if wish == visit else "different"][outcome] += 1
    require(seen == set(product(NAMES, COLORS, COLORS, ROLES)), "incomplete or duplicate world/question")
    require(all(len(ticket_worlds[t]) == 1 and ticket_roles[t] == set(ROLES) for t in seals),
            "the two roles did not read the same ticket in the same world")
    invariant = all(len(values) == 1 for values in off.values())
    complete = {arm: sum(n == 8 for n in counts.values()) for arm, counts in hits.items()}
    eligible = invariant and complete["text"] >= 6 and complete["teacher23"] >= 6
    met = complete["read23"] >= 5 and complete["read23"] - complete["swapped23"] >= 3
    verdict = "UNRESOLVED" if not eligible else "PREDICTION_MET" if met else "PREDICTION_MISSED"
    reported = stages[-1]
    for key, derived in (("correct_per_name", hits), ("eight_of_eight", complete),
                         ("blank_invariant", invariant), ("verdict", verdict)):
        require(derived == reported[key], f"raw records disagree with summary field {key}")
    return dict(verdict=verdict, blank_invariant=invariant, sealed_tickets=len(seals),
                questions=len(seen), correct={a: sum(hits[a].values()) for a in ARMS},
                eight_of_eight=complete, swapped_by_color_agreement=dict(swapped),
                signed_margin_min_median={a: [min(margins[a]), median(margins[a])] for a in ARMS})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", nargs="?", type=Path, help="alternative run log (compared separately)")
    args = parser.parse_args()
    data = (args.output or ARCHIVE).read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    if args.output is None:
        require(digest == PUBLISHED_SHA256, "default public archive digest differs")
    print(json.dumps(dict(output_sha256=digest, matches_published_bytes=digest == PUBLISHED_SHA256,
                          **verify(data)), indent=2))
