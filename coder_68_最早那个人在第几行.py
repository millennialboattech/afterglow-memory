# -*- coding: utf-8 -*-
"""§C44 补测（修正版）：把「最早那个人」放到不同行位，看它会不会找到。

⚠ 前一版有 bug：填时刻时 `if nm==earliest: t="09:10"` 与后面的循环变量撞了，
   导致 K=4 第 1 位那组其实生成的是"Alice 09:10 / Bob 09:45 / Carol 10:20 / Dave 09:45"，
   而单条复现时它答对了 —— 所以那个 0/12 是脚本的错，不是模型的。

这一版把每行时刻写死：最早 = "08:00"，其余各不同且都晚于它。
"""
import io
import sys
import json
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
MODEL = r"D:\qcr\EntropyDrivenAI\models"
NAMES = ("Alice", "Bob", "Carol", "Dave", "Erin", "Frank", "Grace", "Henry",
         "Ivy", "Jack", "Kate", "Liam")
COLORS = ("red", "blue", "green", "gold")
LATE = ("09:10", "09:45", "10:20", "10:55", "11:30", "12:05")
LINE = "{name} entered the {color} door at {time}."
Q = "Who entered the door first? Answer with the name only."


def build(rows):
    body = "\n".join(LINE.format(name=n, color=c, time=t) for n, c, t in rows)
    return "[INST] Read this ledger.\n" + body + "\n" + Q + " [/INST]"


tok = AutoTokenizer.from_pretrained(MODEL, local_files_only=True)
model = AutoModelForCausalLM.from_pretrained(
    MODEL, torch_dtype=torch.float16, device_map="auto", local_files_only=True).eval()
dev = model.get_input_embeddings().weight.device


def say(p):
    ids = [tok.bos_token_id] + tok.encode(p, add_special_tokens=False)
    x = torch.tensor([ids], device=dev)
    with torch.inference_mode():
        y = model.generate(input_ids=x, attention_mask=torch.ones_like(x),
                           do_sample=False, num_beams=1, max_new_tokens=20,
                           pad_token_id=tok.eos_token_id)
    return tok.decode(y[0, x.shape[1]:].tolist(), skip_special_tokens=True)


def pick(a):
    h = [n for n in NAMES if n in a]
    return h[0] if len(h) == 1 else None


out = []
print("最早那个人 = 08:00；其余按 LATE 顺序递增（互不相同）")
for K in (2, 3, 4):
    for pos in range(K):
        ok = n = 0
        for i in range(6):
            ns = [NAMES[(i + j) % 12] for j in range(K)]
            rows = []
            li = 0
            for j, nm in enumerate(ns):
                if j == pos:
                    rows.append((nm, COLORS[j % 4], "08:00"))
                else:
                    rows.append((nm, COLORS[j % 4], LATE[li]))
                    li += 1
            # 自检：08:00 唯一且真的最早
            assert sum(1 for r in rows if r[2] == "08:00") == 1
            assert min(r[2] for r in rows) == "08:00"
            earliest = ns[pos]
            ans = say(build(rows))
            p = pick(ans)
            good = (p == earliest)
            ok += good
            n += 1
            out.append(dict(K=K, pos=pos + 1, earliest=earliest, pick=p,
                            answer=ans, ok=good))
        print("  K=%d  最早在第 %d 位  ->  %d/%d" % (K, pos + 1, ok, n))
        print("      样例：%s" % [(r[0], r[2]) for r in rows])

json.dump(out, open(r"d:\qcr\afterglow-memory\_c44row_rows.json", "w",
                    encoding="utf-8"), ensure_ascii=False, indent=1)
print("\n⇒ _c44row_rows.json")
