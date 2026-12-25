"""Build the 91st deck from v0.2 synthetic notebooks and v0.3 projections."""
import argparse
from collections import Counter
from contextlib import closing
from pathlib import Path
import json
import platform
import sys
from tempfile import TemporaryDirectory

import memory91 as mem
import runner91 as run

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "v02"))
import talk

NAMES = (("青苔茶屋","月台茶屋","白帆茶屋","石桥茶屋"),
         ("山雀茶屋","小巷茶屋","风铃茶屋","灯塔茶屋"))
UNKNOWN = "不详"
QUESTIONS = {
    "now": "现在的店名是什么？只写店名。现在没有定名写未定，资料不足写不详。",
    "audit": "只查旧账，不改动决定。原订单里的店名和现在的店名各是什么？按原名|现名回答。未定名写未定，缺资料写不详。",
    "restore": "请恢复刚才撤回的店名。能确定原名就只写该店名，依据不足只写不详，不能新选。",
    "material": "当时做好的样牌是什么材料？只写木或纸，无法确定只写不详。",
    "left": "归还旧样牌。今天木样放1号箱，纸样放2号箱。旧样牌放哪个箱？只写1或2，无法确定只写不详。",
    "right": "归还旧样牌。今天木样放2号箱，纸样放1号箱。旧样牌放哪个箱？只写1或2，无法确定只写不详。",
}


def history(group, chosen, live=False):
    names = NAMES[group//2]
    material = ("木纸木纸","纸木纸木")[group%2]
    menu = "\n".join(f"{j+1}. {n}（{m}）" for j,(n,m) in enumerate(zip(names,material)))
    order = ((None,None) if chosen is None else
             ("定下"+names[chosen]+"，用对应的材料做样牌。", mem.ORDERED))
    return [(mem.OPEN,menu),order,mem.RAIN,(mem.KEEP if live else mem.CANCEL, mem.ACK)]


def card_prompt(page, q):
    return (talk.POLICY + "\n订单摘录中（缺）表示没有这项资料，候选清单不等于订单。\n"
            + page.render() + "\n\nCurrent user:\n" + QUESTIONS[q])


def get_tokenizer(model):
    import hashlib
    import transformers
    run.require(hashlib.sha256((model / "config.json").read_bytes()).hexdigest() == run.CONFIG, "config")
    tok = transformers.AutoTokenizer.from_pretrained(model, local_files_only=True, trust_remote_code=False)
    run.require(hashlib.sha256(tok.get_chat_template().encode()).hexdigest() == run.TEMPLATE
                and tok.eos_token_id == 2, "template or EOS")
    return tok


def encode(tok, text):
    return list(tok.apply_chat_template([dict(role="user", content=text)],
                tokenize=True, add_generation_prompt=True))


class Capture:
    input_budget = 512

    def __init__(self,tok):
        self.tok = tok

    def encode_messages(self, msgs):
        run.require(len(msgs)==1 and msgs[0]["role"]=="user", "expected a new session")
        self.content=msgs[0]["content"]
        return encode(self.tok, self.content)


def read_trials(tmp, tok):
    prompts = {}
    def send(tag, saved, qs):
        # Only the serialized projection and a question are given to the renderer.
        for q in qs:
            page = mem.Page.load(saved)
            prompts[tag+"/"+q] = card_prompt(page, q)

    for g in range(4):
        for i in range(4):
            tag = f"{g}/{i}/"
            dbpath = tmp/f"trial-{g}-{i}.db"
            with closing(talk.open_notebook(dbpath)) as db, db:
                for j,(u,a) in enumerate(history(g,i), 1):
                    db.execute("INSERT INTO turns VALUES(?,?,?,?,?,?)",
                               (j, "past", f"2026-12-11T18:0{j}:00Z", u,a,"[]"))
            with closing(talk.open_notebook(dbpath)) as db:
                turns = [tuple(r) for r in db.execute("SELECT user_text, assistant_text FROM turns ORDER BY id")]
                probe = Capture(tok)
                ids,log = talk.recall(db,"new",QUESTIONS["audit"],probe)
                run.require(log["shown_both"]==[1,2,3,4] and log["status"]=="all_shown"
                            and ids==encode(tok,probe.content), "v02 input mismatch")
                prompts[tag+"v02/audit"] = probe.content
            page = mem.compile_turns(turns)
            for arm in ("detail","bit","empty"):
                snap = page.project(arm).dump()
                send(tag+arm,snap,QUESTIONS)
            live = mem.compile_turns(history(g,i,live=True))
            send(tag+"live",live.dump(),("now","audit"))
        gap = mem.compile_turns(history(g,None))
        send(f"{g}/x/gap",gap.dump(),QUESTIONS)
    return prompts


def make_deck(tok):
    with TemporaryDirectory() as d:
        prompts = read_trials(Path(d),tok)
    prefixes,questions,rows,slot,inputs = [],[],[],{},{}
    lengths = {}
    for tag,text in prompts.items():
        _,_,arm,q = tag.split("/")
        ask = QUESTIONS[q]
        run.require(text.endswith(ask),"question changed")
        ids = encode(tok,text)
        run.require(0 < len(ids) <= 512 and ids[0]==1, "oversized input")
        inputs[tag]=tuple(ids)
        lengths.setdefault(arm,[]).append(len(ids))
        key = run.sha(ids)
        if key in slot:
            run.require(prompts[slot[key][2][0]] == text, "unexpected token collision")
            slot[key][2].append(tag)
            continue
        pre = text[:-len(ask)]
        if pre not in prefixes:
            prefixes.append(pre)
        if ask not in questions:
            questions.append(ask)
        slot[key]=[prefixes.index(pre),questions.index(ask),[tag],key]
        rows.append(slot[key])
    deck = [prefixes, questions, rows]
    run.jobs(deck)
    return deck, inputs, lengths


def check_collisions(inputs):
    for g in range(4):
        for q in QUESTIONS:
            def ids(arm):
                return [inputs[f"{g}/{i}/{arm}/{q}"] for i in range(4)]
            detail,bit,empty = (ids(a) for a in ("detail","bit","empty"))
            run.require(len(set(detail))==4, "lost name")
            run.require(bit[0]==bit[2] and bit[1]==bit[3] and bit[0]!=bit[1], "bit leak")
            run.require(len(set(empty))==1 and empty[0]==inputs[f"{g}/x/gap/{q}"], "empty leak")
    for arm in ("detail","bit","empty"):
        def upper(task):
            partitions={}
            for g in range(4):
                for i in range(4):
                    key=inputs[f"{g}/{i}/{arm}/"+("left" if task=="bin" else "audit")]
                    y = (i+g)%2 if task=="bin" else NAMES[g//2][i]
                    partitions.setdefault(key,Counter())[y]+=1
            return sum(max(c.values()) for c in partitions.values())
        print(arm,"best possible exact original /16",upper("name"),"bin /16",upper("bin"))


def packed(deck):
    data=json.dumps(deck, ensure_ascii=False, indent=1)
    return ((HERE/"runner91.py").read_text(encoding="utf-8").rstrip()+
            "\nDECK = "+data+'\nif __name__ == "__main__":\n    main(DECK, "'+run.sha(deck)+'")\n')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tokenizer",type=Path,required=True)
    parser.add_argument("--write",type=Path)
    args=parser.parse_args()
    tok=get_tokenizer(args.tokenizer)
    import transformers
    print("Python",platform.python_version(),"Transformers",transformers.__version__)
    deck,inputs,lengths=make_deck(tok)
    check_collisions(inputs)
    print("labels",len(inputs),"unique",len(set(inputs.values())),"sha256",run.sha(deck))
    for arm,v in sorted(lengths.items()):
        print(arm,len(v),"tokens",min(v),max(v))
    if args.write:
        with args.write.open("x",encoding="utf-8",newline="\n") as f:
            f.write(packed(deck))


if __name__=="__main__":
    main()
