"""Build #92 from the same #91 histories and frozen v0.3 renderer."""
import argparse
import json
from pathlib import Path
import platform

import pack91 as p
import runner92 as r

HERE = Path(__file__).resolve().parent
FRAMES = {"act": "归还旧样牌。", "look": "查表填箱号。"}
SIDES = ("left", "right")
ARMS = ("card", "both", "now", "blank")
MAT = {"wood": "木", "paper": "纸"}
REPLAY = HERE.parents[1] / "runs" / "done" / "zhiwei_91_sample" / "output.txt"


def contents():
    prompts = {}
    for g in range(4):
        for i in range(4):
            page = p.mem.compile_turns(p.history(g, i))
            mat = ("wood", "paper")[(g+i) % 2]
            r.require(page.material == MAT[mat], "material drift")
            for arm in ARMS:
                mode = "bit" if arm in ("card", "both") else "empty"
                saved = p.mem.Page.load(page.project(mode).dump())
                cue = ("旧样牌是" + page.material + "样。" if arm in ("both", "now") else "")
                for side in SIDES:
                    base = p.card_prompt(saved, side)
                    question = p.QUESTIONS[side]
                    r.require(base.endswith(question) and question.startswith(FRAMES["act"]), "changed #91")
                    for frame, opening in FRAMES.items():
                        tag = "/".join((str(g), arm, mat if arm != "blank" else "x", side, frame))
                        q = opening + question[len(FRAMES["act"]):]
                        q = q.replace("旧样牌放哪个箱？", cue+"旧样牌放哪个箱？")
                        pair = (base[:-len(question)], q)
                        r.require(prompts.setdefault(tag, pair) == pair, "lost history leaked")
    return prompts


def make_deck(tok):
    bank = contents()
    prefixes, questions, rows, ids = [], [], [], {}
    for tag, (prefix, q) in bank.items():
        if prefix not in prefixes:
            prefixes.append(prefix)
        if q not in questions:
            questions.append(q)
        seq = p.encode(tok, prefix+q)
        r.require(0 < len(seq) <= 512 and seq[0] == 1, "input length")
        ids[tag] = seq
        rows.append([prefixes.index(prefix), questions.index(q), [tag], r.sha(seq)])
    deck = [prefixes, questions, rows]
    r.jobs(deck)
    for tag, (prefix, q) in bank.items():
        g, arm, m, side, frame = tag.split("/")
        def text(a=arm, v=m, s=side, f=frame):
            return "".join(bank["/".join((g, a, v, s, f))])
        if frame == "act":
            r.require(text().count(FRAMES["act"]) == 1 and
                      text().replace(FRAMES["act"], FRAMES["look"]) == text(f="look")
                      and len(ids[tag]) == len(ids[tag[:-3]+"look"]), "frame mismatch")
        if side == "left":
            swapped = text().replace("木样放1号箱，纸样放2号箱", "木样放2号箱，纸样放1号箱")
            r.require(swapped == text(s="right"), "rule mismatch")
        if arm == "card":
            blank = text("blank", "x")
            cue = "旧样牌是"+MAT[m]+"样。"
            r.require(text().replace("样牌材料："+MAT[m], "样牌材料：（缺）") == blank and
                      text("both").replace(cue, "") == text() and text("now").replace(cue, "") == blank,
                      "card/cue mismatch")
            if m == "wood":
                r.require(text().replace("样牌材料：木", "样牌材料：纸") == text(v="paper"),
                          "extra difference between wood and paper")
    return deck, ids


def replay91(ids):
    """24 shared questions; pair by real token sequence. Runs only on the reviewer's side."""
    archived = [json.loads(line) for line in REPLAY.read_text(encoding="utf-8-sig").splitlines()]
    old = {tuple(x["input_ids"]): x for x in archived if x["stage"] == "reply"}
    pairs = {k: old[tuple(x)] for k, x in ids.items() if tuple(x) in old}
    expected = {k for k in ids if k.endswith("/act") and k.split("/")[1] in ("card", "blank")}
    r.require(len(old) == 216 and pairs.keys() == expected and len(pairs) == 24, "replay mismatch")
    return pairs


def packed(deck):
    return ((HERE/"runner92.py").read_text(encoding="utf-8").rstrip()+
            "\nDECK = "+json.dumps(deck, ensure_ascii=False, indent=1)+
            '\nif __name__ == "__main__":\n    main(DECK, "'+r.sha(deck)+'")\n')


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--tokenizer", required=True, type=Path)
    ap.add_argument("--write", type=Path)
    args = ap.parse_args()
    tok = p.get_tokenizer(args.tokenizer)
    import transformers
    deck, ids = make_deck(tok)
    print("Python", platform.python_version(), "Transformers", transformers.__version__)
    print("Unique inputs", len(ids), "matched to #91", len(replay91(ids)), "deck", r.sha(deck))
    lengths = list(map(len, ids.values()))
    print("Tokens", min(lengths), max(lengths), "equal-token frame pairs", len(ids)//2)
    if args.write:
        with args.write.open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(packed(deck))
