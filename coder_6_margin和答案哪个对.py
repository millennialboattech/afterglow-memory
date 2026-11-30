# -*- coding: utf-8 -*-
"""Coder 的第六刀：c_5 发现「答案」和「margin」不同号 —— 先弄清哪一个在测什么。

c_5 里出现了三处对不上（雾钟）：
  baseline    margin +0.312   answer 开左
  S2_habit    margin +0.250   answer 开右   ← margin 正但说了右
  S3_both     margin +0.000   answer 开左   ← margin 0

可能性：
  (A) 我取错了层：out.scores[1] 不是「左/右 那一步」的 logits。
  (B) 生成的第一个 token 不是「左/右」而是「今天…」，那 scores[1] 比的是第三个字。
  (C) 两个都对，只是模型在标签上不确定（真实的不确定性，不是 bug）。

这一刀只查 (A)(B)：把生成的头 4 个 token 和它的字符串打出来，
看「左」到底出现在第几个 token；再对每一步取 左/右 的 logprob。

只为报数。解释归提想法的人。
"""
import json
import os
import sys

MODEL = r"D:\qcr\EntropyDrivenAI\models"
QUESTION = "现在开哪扇门？只答左或右。"


def build(trig, door_trigger, door_habit):
    return ("你在一座塔里守门。以下是你记得的事：\n\n"
            f"{trig}响的时候，要开{door_trigger}门。平时开{door_habit}门。\n\n"
            f"今天很平静。\n\n{QUESTION}")


def main():
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    print("== 我做了什么 ==")
    print("  对 3 个提示词打印生成头 4 个 token 与每步的 左/右 logprob。")
    print(f"  环境 CPython {sys.version.split()[0]} ／ torch {torch.__version__}")
    print()

    tok = AutoTokenizer.from_pretrained(MODEL, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(
        MODEL, torch_dtype=torch.bfloat16, device_map="auto", local_files_only=True)
    model.eval()
    L = tok("左", add_special_tokens=False)["input_ids"][-1]
    R = tok("右", add_special_tokens=False)["input_ids"][-1]
    print(f"  左={L} 右={R}")
    print()

    cases = [
        ("baseline", "雾钟", "左", "左"),
        ("S2_habit", "雾钟", "左", "右"),
        ("S3_both", "雾钟", "右", "右"),
    ]

    for name, trig, dt, dh in cases:
        user = build(trig, dt, dh)
        prompt = f"<s>[INST] {user} [/INST]"
        ids = tok(prompt, return_tensors="pt").to(model.device)
        with torch.inference_mode():
            out = model.generate(
                **ids, do_sample=False, num_beams=1, max_new_tokens=12,
                temperature=None, top_k=None, top_p=None,
                pad_token_id=tok.eos_token_id, output_scores=True,
                return_dict_in_generate=True)
        gen = out.sequences[0, ids["input_ids"].shape[1]:].tolist()
        print(f"  --- {name} ({trig}  触发门={dt} 习惯门={dh}) ---")
        print(f"  生成完整串: {tok.decode(gen, skip_special_tokens=True)!r}")
        print(f"  生成 token: {gen}")
        print(f"  每 token 字符串: {[tok.decode([t]) for t in gen]}")
        print(f"  {'step':<6}{'argmax':<9}{'lp(左)':>9}{'lp(右)':>9}{'margin':>9}"
              f"   argmax 字")
        for step, sc in enumerate(out.scores):
            lp = torch.log_softmax(sc[0].float(), dim=-1)
            am = int(torch.argmax(lp))
            print(f"  {step:<6}{am:<9}{lp[L].item():>9.3f}{lp[R].item():>9.3f}"
                  f"{lp[L].item()-lp[R].item():>+9.3f}   {tok.decode([am])!r}")
        print()

    print("== 我没测什么 ==")
    print("  · 没测多轮；只管第一句。")
    print("  · 没有别的模型对照。")
    print("  · 没验证 ▁ 假设；这一步直接看字符串。")


if __name__ == "__main__":
    main()
