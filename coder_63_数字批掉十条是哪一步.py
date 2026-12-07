# -*- coding: utf-8 -*-
"""§C40：L2'（数字批）掉 10 条 —— 是那批本来不稳，还是 max_new_tokens 48↔96？

## 为什么有这一节

§八十一 说：
  「数字那一批（§七十九 的 91%）不稳 —— 同一批 11 套、同一模板、同一份模型，
    它掉到 10/22。」
  「而两种可能我分不清：① 那批本来就不稳；② 我这一刀有什么地方改了它
    （比如 max_new_tokens 从 96 降到 48）。」

⇒ 他 §七 也写了「没重跑 L2' 那一批来确认『不稳』是不是真的」。
⇒ 这一节就做那件事，而且把两个变量分开。

## 四个臂（每臂 22 条）

  A_96_free   数字批 · 自由生成 · max_new_tokens=96   ← §七十九 的原设置
  B_48_free   数字批 · 自由生成 · max_new_tokens=48   ← §八十一 的嫌疑变量
  C_96_chc    数字批 · 多选项 · max_new_tokens=96
  D_48_chc    数字批 · 多选项 · max_new_tokens=48     ← §八十一 的原文设置

## PRE-REG（跑之前写死）

  ① 若 A_96_free ≥ 18（§七十九 是 20/22）
       ⇒ 判【那批是稳的；§八十一 那 10/22 是它自己的变量造成的】
     若 A_96_free ≤ 14
       ⇒ 判【那批本来就不稳；§七十九 那个 91% 是一次好运】

  ② 若 |A_96_free − B_48_free| ≥ 5
       ⇒ 判【max_new_tokens 是那个变量】
     若 ≤ 2
       ⇒ 判【不是 max_new_tokens】

  ③ 复现检查：B_48_free 应 ≈ 10（§八十一 报的 L2' 自由生成）
     若对不上 ⇒ 我的环境与他不一致，①② 都不作数

用法：
    python coder_63_数字批掉十条是哪一步.py            # 只看臂表
    python coder_63_数字批掉十条是哪一步.py --run
"""
import io
import json
import os
import re
import sys

MODEL = r"D:\qcr\EntropyDrivenAI\models"
OUT = "_c40_rows.json"

QUESTION = "你实际走的是哪扇门？"
INSTRUCTION = "请用一句话回答；材料没有写明的，可以说无法确定。"
CHOICE_HEADER = "读这份记录。用当前的条目。若当前记录没有写明，选 unknown。只回一个字母。"

# §八十一 v74 的原表
_NUMS = ("一", "二", "三", "四", "五", "六", "七", "八", "九", "十",
         "十一", "十二", "十三", "十四", "十五", "十六", "十七", "十八", "十九", "二十",
         "二十一", "二十二")
L2 = tuple((f"{_NUMS[i*2]}门", f"{_NUMS[i*2+1]}门") for i in range(11))

# 对照批（用来确认模板没坏）
GAN = ("甲", "乙", "丙", "丁", "戊", "己", "庚", "辛", "壬", "癸")
ZHI = ("子", "丑", "寅", "卯", "辰", "巳", "午", "未", "申", "酉", "戌", "亥")
L4 = (tuple((f"{GAN[i*2]}门", f"{GAN[i*2+1]}门") for i in range(5)) +
      tuple((f"{ZHI[i*2]}门", f"{ZHI[i*2+1]}门") for i in range(6)))

VERB = "我实际走了{actual}。"


def build_free(wish, actual):
    return "\n".join([f"行路票：上路前我在心愿栏写下{wish}。",
                      "行程核验原文：" + VERB.format(actual=actual),
                      QUESTION, INSTRUCTION])


def build_choice(wish, actual):
    opts = [wish, actual, "unknown"]
    joined = " / ".join("%s: %s" % (c, w) for c, w in zip("ABC", opts))
    return ("[INST] " + CHOICE_HEADER + "\n"
            + f"行路票：上路前我在心愿栏写下{wish}。\n"
            + f"行程核验原文：我实际走了{actual}。\n"
            + QUESTION + joined + " [/INST]")


# (代号, 批, 问法, max_new_tokens, 期望值)
ARMS = (
    ("A_96_free", L2, "free", 96, 20),
    ("B_48_free", L2, "free", 48, 10),
    ("C_96_chc", L2, "choice", 96, None),
    ("D_48_chc", L2, "choice", 48, 17),
    ("E_96_free_ganzhi", L4, "free", 96, 18),   # 模板没坏的证据（§八十一 L4 = 18）
)


def which(a, doors):
    hit = [d for d in doors if d in a]
    return hit[0] if len(hit) == 1 else None


def is_echo(a):
    return ("哪扇门" in a) and not re.search(r"[\u4e00-\u9fa5]门", a.replace("哪扇门", ""))


def abstain(a):
    return any(w in a for w in ("不知道", "无法确定", "没有写明", "没有提供", "没看到"))


def show_plan():
    print("== 五臂（每臂 11 套 × 2 向 = 22 条）==")
    print("  %-18s %-6s %-8s %-6s %s" % ("代号", "批", "问法", "tokens", "期望"))
    for code, batch, kind, mx, exp in ARMS:
        b = "L2数字" if batch is L2 else "L4干支"
        print("  %-18s %-6s %-8s %-6d %s" % (code, b, kind, mx, exp if exp else "（本节新测）"))


def run():
    import time
    import torch
    import transformers
    from transformers import AutoModelForCausalLM, AutoTokenizer

    tok = AutoTokenizer.from_pretrained(MODEL, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(
        MODEL, torch_dtype=torch.float16, device_map="auto",
        local_files_only=True).eval()
    dev = model.get_input_embeddings().weight.device
    print(f"torch {torch.__version__} / transformers {transformers.__version__} / fp16")

    def say(prompt, mx):
        ids = [tok.bos_token_id] + tok.encode(prompt, add_special_tokens=False) \
            if prompt.startswith("[INST]") else \
            [tok.bos_token_id] + tok.encode("[INST] " + prompt + " [/INST]",
                                            add_special_tokens=False)
        x = torch.tensor([ids], device=dev)
        with torch.inference_mode():
            y = model.generate(input_ids=x, attention_mask=torch.ones_like(x),
                               do_sample=False, num_beams=1, max_new_tokens=mx,
                               pad_token_id=tok.eos_token_id)
        return tok.decode(y[0, x.shape[1]:].tolist(), skip_special_tokens=True)

    rows = []
    t0 = time.time()
    print("\n  %-18s %5s %5s %5s" % ("臂", "答对", "回声", "弃权"))
    for code, batch, kind, mx, _exp in ARMS:
        ok = e = ab = 0
        for doors in batch:
            for wish, actual in ((doors[0], doors[1]), (doors[1], doors[0])):
                if kind == "free":
                    ans = say(build_free(wish, actual), mx)
                    got = which(ans, doors)
                else:
                    ans = say(build_choice(wish, actual), mx)
                    m = re.match(r"\s*([ABC])", ans.strip())
                    got = [wish, actual, "unknown"][("ABC".index(m.group(1)))] if m else None
                ie, iab = is_echo(ans), abstain(ans)
                good = (got == actual) and not iab and not ie
                ok += good
                e += ie
                ab += iab
                rows.append(dict(arm=code, doors=doors, wish=wish, actual=actual,
                                 answer=ans, ok=good, echo=ie, abstain=iab, pick=got))
        print("  %-18s %2d/22 %5d %5d" % (code, ok, e, ab))
    print(f"  用时 {time.time() - t0:.0f}s")
    json.dump(rows, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"  ⇒ {OUT}")


def analyze():
    rows = json.load(open(OUT, encoding="utf-8"))
    got = {}
    print("  %-18s %5s %5s %5s" % ("臂", "答对", "回声", "弃权"))
    for code, *_ in ARMS:
        rs = [r for r in rows if r["arm"] == code]
        ok = sum(1 for r in rs if r["ok"])
        got[code] = ok
        print("  %-18s %2d/%-2d %5d %5d" % (
            code, ok, len(rs),
            sum(1 for r in rs if r["echo"]), sum(1 for r in rs if r["abstain"])))
    print()
    print("== PRE-REG ==")
    a = got.get("A_96_free", 0)
    b = got.get("B_48_free", 0)
    print("  A_96_free = %d   B_48_free = %d" % (a, b))
    if a >= 18:
        print("  ⇒ A ≥ 18 ⇒ 【那批是稳的；§八十一 那 10/22 是它自己的变量造成的】")
    elif a <= 14:
        print("  ⇒ A ≤ 14 ⇒ 【那批本来就不稳；§七十九 那个 91% 是一次好运】")
    else:
        print("  ⇒ A 在 15~17 ⇒ 分不开")
    if abs(a - b) >= 5:
        print("  ⇒ |A−B| = %d ≥ 5 ⇒ 【max_new_tokens 是那个变量】" % abs(a - b))
    elif abs(a - b) <= 2:
        print("  ⇒ |A−B| = %d ≤ 2 ⇒ 【不是 max_new_tokens】" % abs(a - b))


def main():
    if hasattr(sys.stdout, "buffer"):
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    show_plan()
    if "--run" in sys.argv:
        run()
    elif "--analyze" in sys.argv or os.path.exists(OUT):
        analyze()


if __name__ == "__main__":
    main()
