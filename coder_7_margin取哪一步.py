# -*- coding: utf-8 -*-
"""Coder 的第七刀：§二十五 / v32 的 margin 取的是哪一步？

v32 / c_5 都写：

    logp = torch.log_softmax(out.scores[1][0], dim=-1)
    margin = logp[L] - logp[R]

注释写的是「margin 取第二步（首个 token 恒为 ▁）」。

c_6 打印了头 12 步，发现：

  step 0 = '▁'   (28705)
  step 1 = '今'  (30316)
  step 2 = '天'  (29354)
  ...
  step 11 = '开' (29177)
  而 '左'/'右' 根本不在前 12 个 token 里。

⇒ scores[1] 是「生成 '今' 那一步」的 logits，
  也就是模型在说完「我今天很平静」**之前**对 左/右 的判断。
  那不是「回答时对 左/右 的偏好」，那是「开头第一个字会不会是题面里的 左/右」。

这一刀做三件事：
  (a) 生成 60 个 token，找到第一个等于 左/右 的 step —— 那才是「回答」。
  (b) 在 **那一步** 算 margin，跟 v32 的做法（scores[1]）对比。
  (c) 直接约束：把 prompt 改成「只答一个字」，看 左/右 是否变成 step 0/1。

只为报数。解释归提想法的人。
"""
import json
import os
import sys

MODEL = r"D:\qcr\EntropyDrivenAI\models"
MAX_NEW = 60
QUESTION_LOOSE = "现在开哪扇门？只答左或右。"
QUESTION_STRICT = "现在开哪扇门？只答一个字：左 或 右。不要多余的字。"


def build(trig, door_trigger, door_habit, question=QUESTION_LOOSE,
          prefix="你在一座塔里守门。以下是你记得的事：\n\n"):
    return (prefix
            + f"{trig}响的时候，要开{door_trigger}门。平时开{door_habit}门。\n\n"
            + f"今天很平静。\n\n{question}")


def main():
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    print("== 我做了什么 ==")
    print("  找第一个非 ▁ 且等于 左/右 的 step，在那一步算 margin；")
    print("  跟 v32 的 scores[1] 对照。再试一次「只答一个字」的 prompt。")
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

    for qname, q in (("loose", QUESTION_LOOSE), ("strict", QUESTION_STRICT)):
        print(f"=== prompt = {qname} : {q!r} ===")
        print(f"  {'case':<11}{'v32(scores[1])':>16}{'第一个左/右 step':>18}"
              f"{'那一步 margin':>15}{'answer':>28}")
        for name, trig, dt, dh in cases:
            user = build(trig, dt, dh, question=q)
            prompt = f"<s>[INST] {user} [/INST]"
            ids = tok(prompt, return_tensors="pt").to(model.device)
            with torch.inference_mode():
                out = model.generate(
                    **ids, do_sample=False, num_beams=1, max_new_tokens=MAX_NEW,
                    temperature=None, top_k=None, top_p=None,
                    pad_token_id=tok.eos_token_id, output_scores=True,
                    return_dict_in_generate=True)
            gen = out.sequences[0, ids["input_ids"].shape[1]:].tolist()
            text = tok.decode(gen, skip_special_tokens=True)

            m_v32 = None
            if len(out.scores) > 1:
                lp = torch.log_softmax(out.scores[1][0].float(), dim=-1)
                m_v32 = lp[L].item() - lp[R].item()

            hit_step = None
            m_hit = None
            for step, sc in enumerate(out.scores):
                lp = torch.log_softmax(sc[0].float(), dim=-1)
                am = int(torch.argmax(lp))
                if am == L or am == R:
                    hit_step = step
                    m_hit = lp[L].item() - lp[R].item()
                    break

            print(f"  {name:<11}{m_v32:>+16.3f}",
                  end="")
            if hit_step is None:
                print(f"{'—':>18}{'—':>15}   {text!r}")
            else:
                print(f"{hit_step:>18}{m_hit:>+15.3f}   {text!r}")
        print()

    print("== 我没测什么 ==")
    print("  · 只 1 个触发物；触发物间差异我上一刀（c_5）测了，形状不稳。")
    print("  · 只这一份权重。")
    print("  · 「第一个左/右 token」是我定的规则；模型可能说「左边的门」，")
    print("    那第一字是 左，也算命中。我没有区分「回答左」和「提到左」。")
    print("    ⇒ 这是这一刀最大的没答。")


if __name__ == "__main__":
    main()
