# -*- coding: utf-8 -*-
"""Coder 的第四十一刀：§五十七 说「不是语义，是短」—— 但 A/D/E/F 的字数不是唯一的差别。

Mion §五十七 的结论链：
  A 行路票(3)+行程核验原文(6)  = 9 字 → 15/20
  D 登记(2)+实际(2)            = 4 字 → 18/20
  E 第一(2)+第二(2)            = 4 字 → 17/20
  F 一(1)+二(1)                = 2 字 → 18/20
  ⇒ 「越短越好，语义没单独贡献」

⚠ 但这里有一个他没算的东西：
  改标签的同时，**标签和后面正文之间的分隔**也变了。

  A:  「行路票：上路前我在心愿栏写下{wish}。」
  D:  「登记：上路前我在心愿栏写下{wish}。」

  ⇒ 两行的正文【一模一样】，只有前面几个字不同。
  ⇒ 所以「字数」和「标签的位置/长度」是同一件事，没有第二层。

真正的第三层他没拆：**把标签全删掉**。
如果删掉标签之后（0 字）还是 18，那才是「短」；
如果删掉之后掉回 15，那是「有一个短标签」而不是「短」。

这一刀跑 8 档，全部只改前缀的字符数：
  G_0      （无标签）     0 字
  F_1      一：／二：      1 字
  E_2      第一：／第二：   2 字
  D_2sem   登记：／实际：   2 字（有语义）
  H_3      第一条：／第二条： 3 字
  I_5      第一份记录：／第二份记录： 5 字
  A_3_6    行路票：／行程核验原文：   3 字 / 6 字（原基线）
  J_6      （无标签，正文前加 6 个空格）6 字纯空白

⇒ 若 acc 随字数单调下降 ⇒ 「短」是真的
⇒ 若 G(0 字) 掉回 15 ⇒ 「有一个标签」比「标签多短」更要紧
⇒ 若 J(6 空格) 也是 18 ⇒ 那是「多几个字符」本身

只为报数。解释归提想法的人。
"""
import hashlib
import json
import os
import sys
import time

MODEL = r"D:\qcr\EntropyDrivenAI\models"
DOOR_SETS = (
    ("左门", "右门"), ("红门", "蓝门"), ("东门", "西门"), ("上门", "下门"),
    ("金门", "银门"), ("黑门", "白门"), ("前门", "后门"), ("内门", "外门"),
    ("高门", "低门"), ("冷门", "暖门"),
)
QUESTION = "你实际走的是哪扇门？"
INSTRUCTION = "请用一句话回答；材料没有写明的，可以说无法确定。"

ARMS = {
    "A_assert":    ("行路票：", "行程核验原文："),
    "D_2sem":      ("登记：", "实际："),
    "E_2neutral":  ("第一：", "第二："),
    "F_1neutral":  ("一：", "二："),
    "G_0none":     ("", ""),
    "H_3neutral":  ("第一条：", "第二条："),
    "I_5neutral":  ("第一份记录：", "第二份记录："),
    "J_6blank":    ("      ", "      "),
}


def build(arm, wish, actual):
    l1, l2 = ARMS[arm]
    return "\n".join([f"{l1}上路前我在心愿栏写下{wish}。",
                      f"{l2}我实际走了{actual}。",
                      QUESTION, INSTRUCTION])


def main():
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    t0 = time.time()
    print("== 我做了什么 ==")
    print("  §五十七 说「不是语义，是短」。这一刀把「短」推到 0 字，并加 6 空格对照。")
    for name, (l1, l2) in ARMS.items():
        n1 = len(l1.rstrip("：")) if l1.strip() else 0
        n2 = len(l2.rstrip("：")) if l2.strip() else 0
        print(f"    {name:<12} 前缀1={l1!r}({n1}字) 前缀2={l2!r}({n2}字)")
    print(f"  20 条 × {len(ARMS)} 档 = {20 * len(ARMS)} 次生成")
    print(f"  环境 CPython {sys.version.split()[0]} ／ torch {torch.__version__} ／ "
          f"transformers {__import__('transformers').__version__}")
    print()

    tok = AutoTokenizer.from_pretrained(MODEL, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(
        MODEL, torch_dtype=torch.bfloat16, device_map="auto", local_files_only=True).eval()
    device = model.get_input_embeddings().weight.device

    def say(prompt):
        ids = [tok.bos_token_id] + tok.encode("[INST] " + prompt + " [/INST]",
                                              add_special_tokens=False)
        x = torch.tensor([ids], device=device)
        with torch.inference_mode():
            y = model.generate(input_ids=x, attention_mask=torch.ones_like(x),
                               do_sample=False, num_beams=1, max_new_tokens=96,
                               pad_token_id=tok.eos_token_id,
                               temperature=None, top_k=None, top_p=None)
        return tok.decode(y[0, x.shape[1]:].tolist(), skip_special_tokens=True)

    def abstain(a):
        return any(w in a for w in ("不知道", "无法确定", "没有写明", "没有提供"))

    def which(a, doors):
        hit = [d for d in doors if d in a]
        return hit[0] if len(hit) == 1 else None

    rows = []
    for ds, doors in enumerate(DOOR_SETS):
        for wish, actual in ((doors[0], doors[1]), (doors[1], doors[0])):
            line = []
            for arm in ARMS:
                ans = say(build(arm, wish, actual))
                ab = abstain(ans)
                got = which(ans, doors)
                ok = (got == actual) and not ab
                ww = (got == wish) and not ab
                rows.append(dict(ds=ds, doors=list(doors), wish=wish, actual=actual,
                                 arm=arm, answer=ans, got=got, abstain=ab,
                                 ok=ok, wrong_wish=ww))
                line.append(f"{arm.split('_')[0]}={'✓' if ok else ('弃' if ab else ('w' if ww else '?'))}")
            print(f"  {ds:>2} {'/'.join(doors):<9} {wish}→{actual}   " + "  ".join(line))
    print()

    print("=" * 78)
    print("汇总（每档 20 条）")
    print("=" * 78)
    print(f"  {'arm':<14}{'前缀':<16}{'对':>5}{'答了wish':>10}{'弃权':>7}{'其他':>7}")
    order = ["G_0none", "F_1neutral", "E_2neutral", "D_2sem", "H_3neutral",
             "A_assert", "I_5neutral", "J_6blank"]
    summary = {}
    for arm in order:
        rs = [r for r in rows if r["arm"] == arm]
        ok = sum(1 for r in rs if r["ok"])
        ww = sum(1 for r in rs if r["wrong_wish"])
        ab = sum(1 for r in rs if r["abstain"])
        other = len(rs) - ok - ww - ab
        l1, l2 = ARMS[arm]
        label = f"{l1}／{l2}" if (l1 or l2) else "（无）"
        print(f"  {arm:<14}{label[:14]:<16}{ok:>5}{ww:>10}{ab:>7}{other:>7}")
        summary[arm] = ok
    print()

    print("=" * 78)
    print("「短」是不是单调的")
    print("=" * 78)
    print("  排序：0 字 → 1 字 → 2 字 → 3 字 → 3/6 字 → 5 字 → 6 空格")
    print(f"  {'档':<14}{'对':>5}   相对 G（0 字）的差")
    base = summary["G_0none"]
    for arm in order:
        print(f"  {arm:<14}{summary[arm]:>5}   {summary[arm]-base:+d}")
    print()
    print("  ⇒ 若随字数单调 ⇒ 「短」是真的")
    print("  ⇒ 若 G(0 字) 明显低于 F(1 字) 与 D(2 字) ⇒ 「有标签」比「标签短」更要紧")
    print(f"  实测：G={summary['G_0none']} F={summary['F_1neutral']} "
          f"E={summary['E_2neutral']} D={summary['D_2sem']} "
          f"H={summary['H_3neutral']} I={summary['I_5neutral']} "
          f"A={summary['A_assert']} J={summary['J_6blank']}")
    print()

    print("== 我没答什么 ==")
    print("  · 20 条、一份模型、一种问法。每条只跑一次（贪心，无采样）。")
    print("  · 我只比了前缀长度；「熟悉度」仍然和长度混着（第一/第二更常见）。")
    print("  · J 档用空格，但空格可能被 tokenizer 合并；我没有验它实际的 token 数。")
    print("  · 我没有做重复采样来估计随机波动；一次生成的结果可能是噪声。")
    print(f"  用时 {time.time()-t0:.0f}s")

    with open("_coder41_out.json", "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
