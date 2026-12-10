# -*- coding: utf-8 -*-
"""§C44 补测：两行题里，问法换成"最早" vs "first"，看它跟谁。"""
import io, sys, json
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer
MODEL=r"D:\qcr\EntropyDrivenAI\models"
NAMES=("Alice","Bob","Carol","Dave","Erin","Frank","Grace","Henry")
COLORS=("red","blue","green","gold")
LINE="{name} entered the {color} door at {time}."
QS={
 "Q_first": "Who entered first? Answer with the name only.",
 "Q_earliest": "Who entered the door earliest? Answer with the name only.",
 "Q_time_first": "Who entered the door first? Answer with the name only.",
}
def build(rows,q):
    return "[INST] Read this ledger.\n"+"\n".join(LINE.format(name=n,color=c,time=t) for n,c,t in rows)+"\n"+q+" [/INST]"
tok=AutoTokenizer.from_pretrained(MODEL, local_files_only=True)
model=AutoModelForCausalLM.from_pretrained(MODEL, torch_dtype=torch.float16, device_map="auto", local_files_only=True).eval()
dev=model.get_input_embeddings().weight.device
def say(p):
    ids=[tok.bos_token_id]+tok.encode(p, add_special_tokens=False)
    x=torch.tensor([ids],device=dev)
    with torch.inference_mode():
        y=model.generate(input_ids=x, attention_mask=torch.ones_like(x),
            do_sample=False, num_beams=1, max_new_tokens=20, pad_token_id=tok.eos_token_id)
    return tok.decode(y[0,x.shape[1]:].tolist(), skip_special_tokens=True)
def pick(a):
    h=[n for n in NAMES if n in a]; return h[0] if len(h)==1 else None

rows_out=[]
for label, earliest_is_row1 in (("row1=earliest", True), ("row2=earliest", False)):
    print("== 账本：%s ==" % label)
    for qtag,q in QS.items():
        ok=0; n=0
        for i in range(8):
            a,b=NAMES[i],NAMES[(i+1)%8]
            if earliest_is_row1:
                rows=[(a,COLORS[0],"09:10"),(b,COLORS[1],"09:45")]; earliest=a
            else:
                rows=[(a,COLORS[0],"09:45"),(b,COLORS[1],"09:10")]; earliest=b
            ans=say(build(rows,q)); p=pick(ans)
            ok += (p==earliest); n+=1
            rows_out.append(dict(layout=label,q=qtag,earliest=earliest,pick=p,answer=ans,ok=(p==earliest)))
        print("  %-14s 答最早 %d/%d" % (qtag, ok, n))
json.dump(rows_out, open(r"d:\qcr\afterglow-memory\_c44q_rows.json","w",encoding="utf-8"), ensure_ascii=False, indent=1)
print("=> _c44q_rows.json")
