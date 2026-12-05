"""Offline paired ordering and held-out threshold checks for round 65 JSON lines."""
import hashlib
import itertools
import json
import math
import sys
from pathlib import Path
from statistics import mean

BLOB = "6d9d7f070588bf5ea9c5ab094fc56310ad29194d"
FOLDS = (("Gail", "Iris", "Kira", "Maya"), ("Hugo", "Jude", "Leon", "Noel"))
NAMES = FOLDS[0] + FOLDS[1]
ROLES = ("wish", "visit")
COLORS = ("red", "blue")
FORMS = ("original", "verb", "reordered", "ambiguous")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def load(raw):
    git_bytes = f"blob {len(raw)}\0".encode() + raw
    require(hashlib.sha1(git_bytes).hexdigest() == BLOB, "wrong source bytes")
    rows = {}
    seen = set()
    for line in raw.decode("utf8").splitlines():
        if not line.startswith("{"):
            continue
        r = json.loads(line)
        if r["stage"] != "row":
            continue
        form, name, wish, visit, request, swap = event = tuple(
            r[k] for k in ("form", "name", "wish", "visit", "request", "swapped"))
        require(event not in seen, "duplicate handoff")
        seen.add(event)
        role = ROLES[ROLES.index(request) ^ int(swap)]
        require(r["delivered"] == role, "unexpected delivery")
        color = wish if role == "wish" else visit
        key = (form, name, role, color)
        value = (r["color_gap"], r["decoded_role"], r["role_gap"], r["source_text"])
        require(math.isfinite(value[0]) and math.isfinite(value[2]), "nonfinite score")
        require(rows.setdefault(key, value) == value, "inconsistent repeated delivery")
        require(predict(value[0], 0) == r["decoded_color"], "zero failed to replay")
    expected = set(itertools.product(FORMS, NAMES, COLORS, COLORS, ROLES, (False, True)))
    require(seen == expected, "incomplete event grid")
    return rows


def predict(gap, threshold):
    if gap == threshold:
        return None
    return "red" if gap > threshold else "blue"


def run(rows, form):
    pairs = []
    cases = []
    calibrations = []
    for held in range(2):
        mids = {role: [] for role in ROLES}
        for name, role in itertools.product(FOLDS[1-held], ROLES):
            red, blue = [rows[form, name, role, c] for c in COLORS]
            require(red[1] == blue[1] and red[1] in ROLES, "unmatched calibration categories")
            mids[red[1]].append((red[0] + blue[0]) / 2)
        pooled = mean(mids["wish"] + mids["visit"])
        grouped = {role: mean(values) for role, values in mids.items()}
        calibrations.append(dict(held=held, pooled=pooled, grouped=grouped))
        for name, role in itertools.product(FOLDS[held], ROLES):
            red, blue = [rows[form, name, role, c] for c in COLORS]
            pairs.append(dict(name=name, role=role, difference=red[0]-blue[0]))
            for color, record in zip(COLORS, (red, blue)):
                gap, decoded = record[:2]
                cases.append(dict(name=name, role=role, color=color, gap=gap, decoded_role=decoded,
                                  zero=predict(gap, 0), pooled=predict(gap, pooled),
                                  grouped=predict(gap, grouped[decoded])))
    scores = {k:sum(r[k] == r["color"] for r in cases) for k in ("zero", "pooled", "grouped")}
    scores["ordered"] = sum(p["difference"] > 0 for p in pairs)
    scores["ties"] = sum(p["difference"] == 0 for p in pairs)
    return dict(scores=scores, calibrations=calibrations, pairs=pairs, cases=cases)


if __name__ == "__main__":
    source = load(Path(sys.argv[1]).read_bytes())
    results = {form: run(source, form) for form in FORMS[:3]}
    require(results["original"]["scores"]["zero"] == 32, "baseline control failed")
    met = all(s["ordered"] >= 14 and s["pooled"] >= 28 and s["pooled"]-s["zero"] >= 4
              for s in (results[f]["scores"] for f in ("verb", "reordered")))
    print(json.dumps(dict(source_blob=BLOB, verdict="PREDICTION_MET" if met else "PREDICTION_MISSED",
                          forms=results), indent=2))
