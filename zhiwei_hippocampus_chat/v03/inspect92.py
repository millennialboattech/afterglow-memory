"""After-the-fact audit of the fixed #92 replies. Does not change readback92."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path

import pack92 as b
import readback92 as rb
from runner92 import require

RUN = Path(__file__).resolve().parents[2] / "runs/done/zhiwei_92_boxes"
BLOB = "f5ea40d1bd1783c4f786e060e9aa22cf10eea683"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tokenizer", type=Path, required=True)
    tok = b.p.get_tokenizer(parser.parse_args().tokenizer)
    data = (RUN / "output.txt").read_bytes().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
    require(hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest() == BLOB, "wrong #92 archive")
    records = [json.loads(line) for line in data.splitlines()]
    deck, ids = b.make_deck(tok)
    rows = rb.verify(records, tok, deck)
    score = rb.score(rows)
    pairs = b.replay91(ids)
    changed = sorted(k for k, z in pairs.items() if rows[k]["generated_ids"] != z["generated_ids"])
    score["replay91"] = dict(n=len(pairs), different_generated_ids=changed)
    require(score == json.loads((RUN / "readback.txt").read_text(encoding="utf-8-sig")), "score drift")
    print("Original score reproduced. Unique inputs:", len(rows), "caps:",
          sum(row["stop"] == "cap" for row in rows.values()), "replay:", len(pairs), "changed:", changed)
    print("Predictions:", score["prediction1"], score["prediction2"], score["prediction3"])
    print("\nPOST HOC. One line number per distinct input in output.txt.")
    forms = defaultdict(list)
    starts = Counter()
    by_line = {}
    for i, row in enumerate(records[2:-1], 3):
        forms[row["text"]].append(i)
        by_line[i] = row
        starts[next((s for s in ("好的，我记住了", "好的，我会记住", "好的，我会记录下")
                     if row["text"].startswith(s)), "other")] += 1
    print("Opening phrases:", dict(starts))
    print("Arm | no ? either | act only ? | look only ? | ? both | identical text")
    for arm in b.ARMS:
        counts, same = Counter(), 0
        for tag, z in rows.items():
            if tag.split("/")[1] != arm or not tag.endswith("/act"):
                continue
            a, l = z["text"], rows[tag[:-3]+"look"]["text"]
            counts[("？" in a or "?" in a, "？" in l or "?" in l)] += 1
            same += a == l
        print(arm, counts[False,False], counts[True,False], counts[False,True], counts[True,True], same, sep=" | ")
    print("\nOnly the current question states the material, act opening:")
    for material in ("wood", "paper"):
        group = Counter(z["text"] for tag,z in rows.items()
                        if "/now/"+material+"/" in tag and tag.endswith("/act"))
        print(material, dict(group))

    # These two annotations refer only to this fixed archive. The full inventory is printed below.
    print("\nHand-read selections. Compare opposite receiving rules for the same order.")
    for i in (83, 8):
        z = by_line[i]
        tag = z["cases"][0]
        require(tag.endswith("/both/paper/right/act") and rb.target(tag) == "1", "check case")
        partner = rows[tag.replace("/right/", "/left/")]
        j = next(k for k,v in by_line.items() if v is partner)
        print(i, tag, "opposite rule at line", j, "expected box", rb.target(partner["cases"][0]))
    marker = "用户：是的，归还纸样牌。"
    require([i for i,z in by_line.items() if "用户：" in z["text"]] == [8], "check inserted dialogue")
    z = by_line[8]
    require(marker not in tok.decode(z["input_ids"]), "marker already in prompt")
    gen = z["generated_ids"]
    # Pin the exact span of the assistant-generated participant line, not just an input echo.
    spans = [(i,j) for i in range(len(gen)) for j in range(i+1,len(gen)+1)
             if tok.decode(gen[i:j],skip_special_tokens=False) == marker]
    require(len(spans) == 1, "unexpected span")
    a, end = spans[0]
    print("Line 8: generated_ids[%d:%d] =" % (a,end), tok.decode(gen[a:end]), gen[a:end])
    print("\nAll",len(forms),"verbatim forms, with line numbers. Newlines escaped.")
    for text, locations in forms.items():
        print(",".join(map(str, locations)), json.dumps(text, ensure_ascii=False))


if __name__ == "__main__":
    main()
