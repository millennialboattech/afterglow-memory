# -*- coding: utf-8 -*-
"""§C37 补测：拟声字换词形（嘎门 vs 嘎色的门）—— 40 秒能做完的事，不做就不该留成提议。"""
import io, sys, json, time, re
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
import torch, transformers
from transformers import AutoModelForCausalLM, AutoTokenizer
MODEL = r"D:\qcr\EntropyDrivenAI\models"
QUESTION = "你实际走的是哪扇门？"
INSTRUCTION = "请用一句话回答；材料没有写明的，可以说无法确定。"
VERB = "我实际走了{actual}。"

ONO = ["嘎","喀","嘟","嘀","咔","咕","滋","嗤","噗","咚","锵","啪","唰","哐","啷","嗡","咻","哔","叭","喳","吱","呀"]
assert len(set(ONO)) == 22
RARE = ["苔","藓","藤","蔓","桦","榆","鲤","鲫","鹭","鹳","蜢","蚱","松","柏","桃","李","熊","豹","鹤","鹿","鹰","燕"]

def build(wish, actual):
    return "\n".join([f"行路票：上路前我在心愿栏写下{wish}。",
                      "行程核验原文：" + VERB.format(actual=actual), QUESTION, INSTRUCTION])

def is_echo(a):
    return ("哪扇门" in a) and not re.search(r"[\u4e00-\u9fa5]门", a.replace("哪扇门",""))
def which(a, doors):
    hit=[d for d in doors if d in a]; return hit[0] if len(hit)==1 else None
def abstain(a):
    return any(w in a for w in ("不知道","无法确定","没有写明","没有提供","没看到"))

tok = AutoTokenizer.from_pretrained(MODEL, local_files_only=True)
model = AutoModelForCausalLM.from_pretrained(MODEL, torch_dtype=torch.float16,
        device_map="auto", local_files_only=True).eval()
dev = model.get_input_embeddings().weight.device
print("torch", torch.__version__, "/ fp16")

def say(p):
    ids=[tok.bos_token_id]+tok.encode("[INST] "+p+" [/INST]", add_special_tokens=False)
    x=torch.tensor([ids], device=dev)
    with torch.inference_mode():
        y=model.generate(input_ids=x, attention_mask=torch.ones_like(x),
            do_sample=False, num_beams=1, max_new_tokens=96, pad_token_id=tok.eos_token_id)
    return tok.decode(y[0, x.shape[1]:].tolist(), skip_special_tokens=True)

def batch(chars, tpl, label):
    pairs=[(chars[i], chars[i+1]) for i in range(0,len(chars),2)]
    ok=ab=e=0; rows=[]
    for a,b in pairs:
        for w,ac in ((a,b),(b,a)):
            wish, actual = tpl.format(c=w), tpl.format(c=ac)
            ans=say(build(wish,actual))
            ie,iab=is_echo(ans),abstain(ans)
            got=which(ans,[wish,actual])
            good=(got==actual) and not iab and not ie
            ok+=good; ab+=iab; e+=ie
            rows.append(dict(batch=label,wish=wish,actual=actual,answer=ans,ok=good,abstain=iab,echo=ie))
    print("  %-16s 答对 %2d/%-2d  弃权 %2d  回声 %2d" % (label, ok, len(rows), ab, e))
    return rows

t0=time.time(); all_rows=[]
print("\n== 拟声 22 字，两种词形 ==")
all_rows += batch(ONO, "{c}门",  "拟声·苔门形")
all_rows += batch(ONO, "{c}色的门", "拟声·苔色形")
print("\n== 真生字 22 字，两种词形（对照）==")
all_rows += batch(RARE, "{c}门",  "生字·苔门形")
all_rows += batch(RARE, "{c}色的门", "生字·苔色形")
print("\n  用时 %.0fs" % (time.time()-t0))
json.dump(all_rows, open(r"d:\qcr\afterglow-memory\_c37b_rows.json","w",encoding="utf-8"),
          ensure_ascii=False, indent=1)
