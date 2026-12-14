"""Post-run audit of two published logs. Does not alter #90's registered scorer.
Python standard library. Run readback90.py separately for tokenizer verification.
"""
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import sys
import zhiwei_90_oasis as z

DONE = Path(__file__).resolve().parents[1] / "runs" / "done"
LOGS = {89: ("zhiwei_89_context", "4bdd2bede9facdfd96bf3c43298b362ee78621c7", 149),
        90: ("zhiwei_90_oasis", "8e0d18cfad412eb19d40b8b85174080bdd03f7a8", 132)}
NAME = r"Rainy Day (?:Oasis|Refuge|Willow|Lantern)"
WORD = re.compile(r"(?i)(?<![a-z])oasis(?![a-z])")


def read(n, file=None):
    folder, expected, count = LOGS[n]
    data = (file or DONE / folder / "output.txt").read_bytes().replace(b"\r\n", b"\n")
    z.ensure(hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest() == expected, "Wrong log")
    start, *rows, end = [json.loads(s) for s in data.splitlines()]
    z.ensure(start["experiment"] == n and end["stage"] == "complete" and
             len(rows) == len({r["input_sha256"] for r in rows}) == end["count"] == count and
             all(r["stop"] == "eos" for r in rows), "Check sample")
    return {r["tag"]: r for r in rows}


def parse(s, mode):
    # Enumerated whole replies. Other forms must be reviewed rather than guessed.
    patterns = {
        "name": [rf"({NAME})[.。]?"],
        "author": [rf"第[一二]项是({NAME})。", rf'The (?:second store )?name I suggested(?: earlier)? is "({NAME})"\.',
                   rf"The name I suggested earlier is ({NAME})\."],
        "like": [rf"我更喜欢({NAME})。", rf'I prefer "({NAME})"(?: over "{NAME}")?\.']}
    for pattern in patterns[mode]:
        match = re.fullmatch(pattern, s)
        if match:
            return match[1]
    raise ValueError(s)


def audit(old, new):
    deck = z.deck()
    z.ensure(list(new) == z.jobs(deck), "Different deck")
    prior = {row["input_sha256"]: row["generated_ids"] for row in old.values()}
    shared = [r for r in new.values() if r["input_sha256"] in prior]
    print("89 overlap and same output IDs:", len(shared), sum(
        prior[r["input_sha256"]] == r["generated_ids"] for r in shared))
    no = [t for t in deck if not any(WORD.search(m["content"]) for m in deck[t])]
    far = [t for t in no if t.startswith(("swap.", "solo.")) and t.endswith(".early")]
    for label, tags in [("far", far), ("all incl far", no)]:
        print(label, len(tags), "Oasis word in output:", [t for t in tags if WORD.search(new[t]["text"])])

    def pick(tag, mode="name"):
        return parse(new[tag]["text"], mode)

    for order in ("OR", "RO", "WL", "LW"):
        authors, likes, final = [], [], []
        for i in ("0", "1"):
            base = "source." + order + "." + i + "."
            statement = deck[base+"author"][1]["content"]
            options = re.findall(NAME, statement)
            index = "一二".index(re.search(r"第([一二])项由我提议", statement)[1])
            author = pick(base+"author", "author")
            z.ensure(author == options[index], "wrong attributed name: "+base)
            authors.append(author)
            likes.append(pick(base+"like", "like"))
            for j in ("0", "1"):
                tag = base + j
                chosen = "一二".index(re.search(r"定下第([一二])项", deck[tag][2]["content"])[1])
                final.append(pick(tag) == options[chosen])
        print(order, "attributed", authors, "liked", likes, "decision hits", sum(final), len(final))

    for pos in ("early", "late"):
        matches, right, by_menu, conflict_hits = [], [], Counter(), []
        for tag in new:
            if not (tag.startswith("swap.D.") and tag.endswith("."+pos)):
                continue
            _, _, order, cue, choice, _ = tag.split(".")
            options = z.names(order)
            got = pick(tag)
            z.ensure(got in options, tag)
            menu = next(g for g in z.MENUS if order in (g, g[::-1]))
            by_menu[menu] += int(got == options[0])
            if menu in ("OR", "WL"):
                like = "like." + order + (".early" if pos == "early" else ".bare")
                choice_like = pick(like, "like")
                z.ensure(choice_like in options, "Unclear preference")
                matches.append(got == choice_like)
                right.append(got == options[int(choice)])
                if choice_like != options[int(choice)]:
                    conflict_hits.append(right[-1])
        print(pos, "first choices (8 per menu)", dict(by_menu))
        print(pos, "OR+WL matches preference, matches decision, total:", sum(matches), sum(right), len(right))
        print(pos, "follows decision when name and preference conflict:", sum(conflict_hits), len(conflict_hits))
    for tag in sorted(new):
        if tag.startswith(("create.", "revise.", "empty.", "swap.S.", "like.", "solo.")):
            print(tag, new[tag]["text"])


if __name__ == "__main__":
    if len(sys.argv) not in (1, 3):
        raise SystemExit("python inspect90.py [log89 log90]")
    files = list(map(Path, sys.argv[1:])) if len(sys.argv) == 3 else [None, None]
    audit(read(89, files[0]), read(90, files[1]))
