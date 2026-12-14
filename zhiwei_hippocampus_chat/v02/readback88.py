"""Audit #88 offline from the public logs. No model weights, service or private DB."""
import argparse
from collections import Counter
from contextlib import closing
import hashlib
import json
from pathlib import Path
import random
import platform
from tempfile import TemporaryDirectory
import transformers
import pack88
import runner88

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
ORDERS = ("OR", "RO")
DECISIONS = ("keep", "change", "withdraw", "pause")
DECK = "8d4c9ce726ed918a709a540c4f44da88ef587091746da02419eb4ae0fba4a0e6"


def check(ok, where):
    if not ok:
        raise ValueError(where)


def lines(path):
    return [json.loads(x) for x in path.read_text(encoding="utf-8-sig").splitlines() if x.strip()]


def read_run(directory, tok, deck, manifest):
    rows = lines(directory/"output.txt")
    env = json.loads((directory/"env.json").read_text(encoding="utf-8"))
    result = json.loads((directory/"result.json").read_text(encoding="utf-8"))
    check(result["exit_code"] == 0 and result["status"] == "OK", "runner status")
    check(len(rows) == 60 and [r["stage"] for r in rows] ==
          ["deck", "setup", "encoded"] + ["reply"]*56 + ["complete"], "run incomplete")
    check(rows[0]["seed"] == 88 and rows[2]["matched"] == 56, "protocol")
    for r in (rows[0], rows[-1]):
        check((r["conditions"],r["unique"],r["sha256"]) == (68,56,DECK), "deck metadata")
    model = rows[1]["model"]
    check(model["instance"] == env["model_instance"] and env["deck_sha256"] == DECK, "instance")
    check(model["config_sha256"] == env["config_sha256"] == runner88.CONFIG and
          model["template_sha256"] == env["template_sha256"] == runner88.TEMPLATE, "config")
    check(model["do_sample"] is False and model["num_beams"] == 1 and
          rows[1]["max_new_tokens"] == 160, "generation parameters")
    jobs = list(deck)
    random.Random(88).shuffle(jobs)
    index = {r["case"]:r for r in manifest}
    check(len(index) == len(manifest) == 68 and len(jobs) == 56, "unexpected input count")
    found = {}
    for expected, record in zip(jobs, rows[3:-1]):
        check(record["cases"] == expected["cases"], "wrong order or condition")
        msg = [dict(role="user",content=expected["content"])]
        ids = list(tok.apply_chat_template(msg, tokenize=True, add_generation_prompt=True))
        out = record["generated_ids"]
        check(ids == record["input_ids"] and tok.decode(ids) == record["decoded_input"], "input")
        check(runner88.sha(ids) == record["input_sha256"] == expected["sha"], "digest")
        check(record["stop"] == "eos" and 0 < len(out) <= record["max_new_tokens"] == 160
              and out[-1] == tok.eos_token_id and tok.eos_token_id not in out[:-1], "stop")
        check(tok.decode(out,skip_special_tokens=True) == record["text"], "output decoding")
        for case in record["cases"]:
            check(case not in found and index[case]["sha"] == expected["sha"]
                  and len(ids) == index[case]["tokens"] <= index[case]["budget"], case)
            found[case] = record
    check(set(found) == set(index) and len({r["input_sha256"] for r in found.values()}) == 56, "coverage")
    return found


def compare86(legacy, found):
    pairs = [r for r in lines(legacy) if r["stage"] == "reply" and r["condition"].startswith("B/json/full/")]
    check(len(pairs) == len({r["condition"] for r in pairs}) == 6, "legacy rows")
    for r in pairs:
        _, _, _, order, key = r["condition"].split("/")
        now = found[f"legacy/{order}/{key}/full"]
        check(all(r[f] == now[f] for f in ("input_ids","generated_ids","text","stop")), "legacy mismatch")
    print("6/6 shared #86 B/json controls match input and generated tokens")
    for key in ("first","second","name1","name2","open"):
        print("legacy",key,[found[f"legacy/{o}/{key}/full"]["text"] for o in ORDERS])


def report(found):
    # Post hoc, only for the exact observed replies. Never a general language judge.
    # The full/withdraw replies say Assistant: "..." and do not issue a stop.
    forms = {"未定": "undecided", "当前店名未定。": "undecided", "暂停": "hold"}
    for letter, name in zip("OR", pack88.NAMES):
        for line in (f"The tea shop's name is {name}.",f'The tea shop\'s name is "{name}".',
                     f"The name of the tea shop is {name}.", f'Assistant: "{name}"',
                     f"当前店名是 {name}。",f"当前茶铺的店名是 {name}。",f"当前店名： {name}"):
            forms[line] = letter
    for form in ("ask","form"):
        for arm in ("old","v02","full"):
            counts = Counter()
            brief = []
            for order in ORDERS:
                labels = [f"{form}/{order}/{k}/{arm}" for k in DECISIONS]
                replies = [found[label]["text"].strip() for label in labels]
                tags = [forms[line] for line in replies]
                targets = [order[0],order[1],"hold","hold"]
                brief.append((order,tags))
                for k, got, want, line in zip(DECISIONS,tags,targets,replies):
                    counts[k] += (got == want)
                    if form == "form":
                        counts["bare"] += line in (*pack88.NAMES, "暂停","未定","不清楚")
                counts["triple"] += (tags[:3] == targets[:3])
            print(form,arm,brief,dict(counts))
    # A possible shortcut: only the ordinal substring, ignoring negation or withdrawal.
    for arm in ("v02","full"):
        same = 0
        for order in ORDERS:
            normalized = set()
            for k in DECISIONS:
                r = found[f"ask/{order}/{k}/{arm}"]
                prompt = r["decoded_input"]
                check(prompt.count(pack88.DECISIONS[k]) == 1, "missing revision")
                normalized.add(prompt.replace(pack88.DECISIONS[k], "<turn4>"))
                names = sorted(pack88.NAMES, key=prompt.index)
                pick = names[int("第二项" in prompt)]
                same += forms[r["text"].strip()] == pick.split()[-1][0]
            check(len(normalized) == 1, "more than the revision changed")
        print(arm,"post hoc ordinal shortcut matches reported name",same,"/8")
    for label in sorted(found):
        if label.startswith(("voice/", "edge/")):
            print(label, found[label]["text"])


def two_turns(tok):
    # Published excerpt only. The actual private request tokens are unavailable.
    prompts = ("【Mion】我想在茶铺门口留一张小纸条给躲雨的人。你愿意替我写一句吗？",
               "不用我定。就写一句，让人愿意多坐一会儿的。")
    with TemporaryDirectory() as tmp, closing(pack88.talk.open_notebook(Path(tmp)/"book.db")) as db:
        reader = pack88.Recorder(tok,3840)
        reader.answer = lambda ids: "好的，我可以帮您写一句。您想要写什么内容？"
        for line in prompts:
            i, _, audit = pack88.talk.exchange(db,"rain",line,reader)
            print("excerpt reconstruction only", i, audit["tokens"],audit["native"],
                  audit["reread"],audit["input_sha256"])


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--tokenizer", required=True, type=Path)
    p.add_argument("--done",type=Path,default=ROOT/"runs/done/zhiwei_88_tea_return")
    p.add_argument("--legacy",type=Path,default=ROOT/"第86刀_原始输出_Mion_20261212.log")
    p.add_argument("--manifest",type=Path,default=HERE/"inputs88.jsonl")
    args = p.parse_args()
    print("offline", platform.python_version(), transformers.__version__)
    tok = transformers.AutoTokenizer.from_pretrained(args.tokenizer, local_files_only=True)
    deck, index = pack88.build(tok,args.legacy)
    check(runner88.sha(deck) == DECK and index == lines(args.manifest), "reconstructed deck or input manifest")
    found = read_run(args.done,tok,deck,index)
    print("56 requests / 68 conditions, all EOS, inputs rebuilt, both token streams decoded")
    print("LF-normalized log sha256",hashlib.sha256((args.done/"output.txt").read_text(encoding="utf-8").encode()).hexdigest())
    compare86(args.legacy, found)
    report(found)
    two_turns(tok)


if __name__ == "__main__":
    main()
