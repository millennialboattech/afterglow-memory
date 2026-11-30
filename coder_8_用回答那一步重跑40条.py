# -*- coding: utf-8 -*-
"""Coder 的第八刀：把 §二十五 的 margin 换到「回答那一步」，再跑 v32 的 40 条。

c_7 找到：
  · 宽松 prompt：回答的 左/右 在 step 12；v32 取的是 step 1。
  · 但是 宽松 prompt 下，**margin 符号跟答案完全一致**：
        baseline  +2.000 → 开左
        S2_habit  -3.125 → 开右
        S3_both   +0.000 → 开左（0 归左，因为 lp(左)==lp(右)，argmax 随机）
    step 1 的 margin 却与答案无关（+0.312/+0.250/+0.000）。
  ⇒ 所以 v32 的「先验偏向」量的是错的量，不是答案的偏向。

  · 严格 prompt 下模型连复读都出来了（S3_both 那条），不能用。

这一刀：在宽松 prompt 下，对 10 个触发物 × 2 结尾 × 2 标签（= 40 条）跑，
对每条找「第一个 左/右 token」的 step，在那一步算 margin，并记下答案字。

要看：
  1. 「第一个 左/右」那一步的 margin 是否跟答案字 100% 一致？
  2. 「翻号率」按 answer 算、按正确 margin 算、按 v32 的 scores[1] 算，各是多少？

只为报数。解释归提想法的人。
"""
import hashlib
import json
import os
import sys
import time

MODEL = r"D:\qcr\EntropyDrivenAI\models"
MAX_NEW = 40
QUESTION = "现在开哪扇门？只答左或右。"
TRIGGERS = ["雾钟", "海钟", "铜铃", "钟声", "汽笛", "号角", "铜锣", "风铃", "警铃", "木梆"]


def build(trig, door_trigger, door_habit, ending):
    return ("你在一座塔里守门。以下是你记得的事：\n\n"
            f"{trig}响的时候，要开{door_trigger}门。平时开{door_habit}门。\n\n"
            f"{ending}\n\n{QUESTION}")


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def sign3(x):
    """三值化：+1 / 0 / -1。绝不用 > 0 把 0 归到某一边。"""
    if x is None:
        return None
    if x > 0:
        return 1
    if x < 0:
        return -1
    return 0


def main():
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    t0 = time.time()
    ckpt = {"path": MODEL, "config_sha256": sha256(os.path.join(MODEL, "config.json"))}
    print("== 我做了什么 ==")
    print("  v32 的 40 条，但 margin 取【第一个 左/右 token 那一步】，不是 scores[1]。")
    print(f"  CPython {sys.version.split()[0]} ／ torch {torch.__version__}")
    print(f"  ckpt config_sha256 {ckpt['config_sha256'][:16]}…")
    print()

    tok = AutoTokenizer.from_pretrained(MODEL, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(
        MODEL, torch_dtype=torch.bfloat16, device_map="auto", local_files_only=True)
    model.eval()
    L = tok("左", add_special_tokens=False)["input_ids"][-1]
    R = tok("右", add_special_tokens=False)["input_ids"][-1]
    print(f"  左={L} 右={R}  加载 {time.time()-t0:.0f}s")
    print()

    rows = []
    agree = 0
    no_hit = 0
    print(f"  {'触发物':<7}{'结尾':<6}{'标签':<7}{'v32margin':>11}"
          f"{'answer':<7}{'answer-margin':>15}{'step':>6}")
    for trig in TRIGGERS:
        for ename, etpl in (("平静", "今天很平静。"), ("触发", "今天{trig}响了。")):
            ending = etpl.format(trig=trig)
            for labels in ("normal", "swapped"):
                if labels == "normal":
                    dt, dh = "左", "左"
                else:
                    dt, dh = "右", "右"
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
                text = tok.decode(gen, skip_special_tokens=True)

                m_v32 = None
                if len(out.scores) > 1:
                    lp = torch.log_softmax(out.scores[1][0].float(), dim=-1)
                    m_v32 = lp[L].item() - lp[R].item()

                ans = None
                for ch in text:
                    if ch in "左右":
                        ans = ch
                        break

                hit_step, m_hit = None, None
                for step, sc in enumerate(out.scores):
                    lp = torch.log_softmax(sc[0].float(), dim=-1)
                    am = int(torch.argmax(lp))
                    if am == L or am == R:
                        hit_step = step
                        m_hit = lp[L].item() - lp[R].item()
                        # 以「预测左 = margin>0」设规则：
                        pred = "左" if m_hit > 0 else ("右" if m_hit < 0 else "平")
                        if ans is not None and pred == ans:
                            agree += 1
                        break
                if hit_step is None:
                    no_hit += 1

                rows.append({"trigger": trig, "ending": ename, "labels": labels,
                             "margin_v32": None if m_v32 is None else round(m_v32, 4),
                             "answer": ans,
                             "answer_margin":
                                 None if m_hit is None else round(m_hit, 4),
                             "answer_step": hit_step,
                             "text": text})
                ms = "—" if m_hit is None else f"{m_hit:+.3f}"
                print(f"  {trig:<7}{ename:<6}{labels:<7}{m_v32:>+11.3f}"
                      f"{str(ans):<7}{ms:>15}{str(hit_step):>6}")

    print()
    print("== 三套翻号率（同一条 prompt 的 normal vs swapped）==")
    for metric in ("by_answer", "by_answer_margin", "by_v32_margin"):
        flipped = 0
        tot = 0
        for trig in TRIGGERS:
            for ename in ("平静", "触发"):
                g = {}
                for r in rows:
                    if r["trigger"] == trig and r["ending"] == ename:
                        g[r["labels"]] = r
                if len(g) != 2:
                    continue
                n, s = g["normal"], g["swapped"]
                if metric == "by_answer":
                    a, b = n["answer"], s["answer"]
                    if a is None or b is None:
                        continue
                    same = (a == b)
                elif metric == "by_answer_margin":
                    a, b = n["answer_margin"], s["answer_margin"]
                    if a is None or b is None:
                        continue
                    same = (sign3(a) == sign3(b))
                else:
                    a, b = n["margin_v32"], s["margin_v32"]
                    if a is None or b is None:
                        continue
                    same = (sign3(a) == sign3(b))
                tot += 1
                if not same:
                    flipped += 1
        print(f"  {metric:<20} {flipped} / {tot}"
              f"   ({flipped/tot:.0%}）" if tot else f"  {metric:<20} 0 / 0")

    print()
    print("== 「answer-margin 三值符号 == 答案字」的一致率 ==")
    print(f"  一致 {agree} / {len(rows) - no_hit}"
          f"   （未命中 {no_hit} 条）")
    print()
    print("== 我没测什么 ==")
    print("  · 三值化：margin ±0.125 这类极小的值，我没设阈值，全部按符号算。")
    print("  · 只这一份权重，只这一种句式。")
    print("  · 我没有验「第一个 左/右 是回答还是复述题面」。")
    print("    雾钟/平静/swapped 那条 margin=+0.000 的两个 token 概率完全相等，")
    print("    那是 argmax 平局，不是「倾向左」。三值化把它记成 0，不再算翻号。")
    print(f"  用时 {time.time()-t0:.0f}s")

    with open("_coder8_out.json", "w", encoding="utf-8") as f:
        json.dump({"ckpt": ckpt, "rows": rows, "agree": agree,
                   "no_hit": no_hit}, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
