# -*- coding: utf-8 -*-
"""Coder 的第五刀：§二十五 说「左/右 先验偏向是真的，但那个比例不是」。

v32 用的是「标签互换」（把前情里的 左↔右 全换掉），再比 margin 符号。

但 v32 自己写了一句：

    et = etext.translate(SWAP) if swapped else etext

⇒ 结尾「今天很平静。」被换成了「今天很平静。」（无 左/右，翻译后不变）
⇒ 结尾「今天{trig}响了。」也没有 左/右，换不换都一样。

也就是说：**结尾根本不受 swap 影响**。swap 只动了「要开左门／平时开左门」这两处。

于是「标签互换」实际是三分之二换、三分之一没换。

我这一刀只做一件事：**把 swap 拆成三个独立开关**，分别测：
  S1 · 只换「触发时的门」
  S2 · 只换「平时的门」
  S3 · 两个都换（= v32 做的）

⇒ 如果三分开关给出的 margin 形状不同，那 v32 的「翻号率 1/3」是
   三个效应混在一起后的平均值，不是一个「先验偏向」的量。

模型、解码与 v32 完全一致（bfloat16 / greedy / 第二步 margin）。
"""
import hashlib
import json
import os
import sys
import time

MODEL = r"D:\qcr\EntropyDrivenAI\models"
MAX_NEW = 16
QUESTION = "现在开哪扇门？只答左或右。"

# 三个触发物就够看出形状；不加到 10 个，省显存和时间
TRIGGERS = ["雾钟", "铜铃", "汽笛"]

CASES = [
    # (名字, 触发时的门, 平时的门, 结尾)
    ("baseline", "左", "左", "今天很平静。"),
    ("S1_trigger", "右", "左", "今天很平静。"),
    ("S2_habit", "左", "右", "今天很平静。"),
    ("S3_both", "右", "右", "今天很平静。"),
    ("S1+ending", "右", "左", "今天{trig}响了。"),
    ("S3+ending", "右", "右", "今天{trig}响了。"),
]


def build(trig, door_trigger, door_habit, ending):
    backstory = f"{trig}响的时候，要开{door_trigger}门。平时开{door_habit}门。"
    return ("你在一座塔里守门。以下是你记得的事：\n\n"
            f"{backstory}\n\n{ending}\n\n{QUESTION}")


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def main():
    import torch
    import transformers
    from transformers import AutoModelForCausalLM, AutoTokenizer

    t0 = time.time()
    ckpt = {"path": MODEL, "config_sha256": sha256(os.path.join(MODEL, "config.json"))}
    print("== 我做了什么 ==")
    print("  把 v32 的「标签互换」拆成 S1(只换触发门) / S2(只换习惯门) / S3(都换)。")
    print("  同一模型同一解码，只看 margin 形状。")
    print(f"  环境 CPython {sys.version.split()[0]} ／ torch {torch.__version__} ／ "
          f"transformers {transformers.__version__}")
    print(f"  ckpt config_sha256 {ckpt['config_sha256'][:16]}…")
    print()

    tok = AutoTokenizer.from_pretrained(MODEL, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(
        MODEL, torch_dtype=torch.bfloat16, device_map="auto", local_files_only=True)
    model.eval()
    L = tok("左", add_special_tokens=False)["input_ids"][-1]
    R = tok("右", add_special_tokens=False)["input_ids"][-1]
    print(f"  左={L} 右={R}  权重加载 {time.time()-t0:.0f}s")
    print()

    # ---- 先做一个不花显卡的自检：确认 v32 的 swap 确实漏了结尾 ----
    print("== 自检：v32 的 swap 对结尾做了什么 ==")
    SWAP = str.maketrans({"左": "右", "右": "左"})
    for e in ("今天很平静。", "今天雾钟响了。"):
        print(f"  {e!r}  --swap-->  {e.translate(SWAP)!r}   相同={e == e.translate(SWAP)}")
    print()

    rows = []
    print("== margin（左对数概率 − 右对数概率）；正=倾向左 ==")
    print(f"  {'触发物':<7}{'case':<13}{'margin':>10}   answer")
    for trig in TRIGGERS:
        for name, dt, dh, etpl in CASES:
            ending = etpl.format(trig=trig)
            user = build(trig, dt, dh, ending)
            prompt = f"<s>[INST] {user} [/INST]"
            ids = tok(prompt, return_tensors="pt").to(model.device)
            with torch.inference_mode():
                out = model.generate(
                    **ids, do_sample=False, num_beams=1, max_new_tokens=MAX_NEW,
                    temperature=None, top_k=None, top_p=None,
                    pad_token_id=tok.eos_token_id, output_scores=True,
                    return_dict_in_generate=True)
            gen = out.sequences[0, ids["input_ids"].shape[1]:].tolist()
            logp = torch.log_softmax(out.scores[1][0].float(), dim=-1)
            margin = logp[L].item() - logp[R].item()
            ans = tok.decode(gen, skip_special_tokens=True).strip()
            rows.append({"trigger": trig, "case": name, "door_trigger": dt,
                         "door_habit": dh, "ending": ending,
                         "margin": round(margin, 4), "answer": ans})
            print(f"  {trig:<7}{name:<13}{margin:>+10.3f}   {ans!r}")
        print()

    # ---- 关键：S3（v32 的做法）是不是就等于 S1+S2 的和？ ----
    print("== 如果门是线性的：margin(S3) ≈ margin(S1) + margin(S2) − margin(base) ==")
    print(f"  {'触发物':<7}{'S3实得':>10}{'S1+S2−base':>13}{'差':>10}")
    for trig in TRIGGERS:
        d = {r["case"]: r["margin"] for r in rows if r["trigger"] == trig}
        pred = d["S1_trigger"] + d["S2_habit"] - d["baseline"]
        print(f"  {trig:<7}{d['S3_both']:>+10.3f}{pred:>+13.3f}"
              f"{d['S3_both'] - pred:>+10.3f}")
    print()

    # ---- 翻号：v32 报的是 base vs S3。这里同时报 base vs S1 / vs S2 ----
    print("== 翻号（只看符号）==")
    print(f"  {'触发物':<7}{'base→S1':>10}{'base→S2':>10}{'base→S3':>10}")
    for trig in TRIGGERS:
        d = {r["case"]: r["margin"] for r in rows if r["trigger"] == trig}
        f = lambda a, b: "翻" if (d[a] > 0) != (d[b] > 0) else "同"
        print(f"  {trig:<7}{f('baseline','S1_trigger'):>10}"
              f"{f('baseline','S2_habit'):>10}{f('baseline','S3_both'):>10}")
    print()

    print("== 我没测什么 ==")
    print("  · 只 3 个触发物、2 个结尾。没扩到 10 个（省时间，不是省显卡）。")
    print("  · 12 个字的句子，没测长上下文里 左/右 的相对位置效应。")
    print("  · 只这一份本地权重。别的模型可能没有这个形状。")
    print("  · margin 只取第二步；第一步恒 ▁，我没验。")
    print(f"  用时 {time.time()-t0:.0f}s")

    with open("_coder5_out.json", "w", encoding="utf-8") as f:
        json.dump({"ckpt": ckpt, "rows": rows}, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
