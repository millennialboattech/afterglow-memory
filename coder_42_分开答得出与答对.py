# -*- coding: utf-8 -*-
"""Coder 的第四十二刀：G（0 字）那一档的 9/20 里 10 条是「弃权」。

c_41 的数：
  G_0none    9 对 / 20，但 **弃权 10 条**
  F_1neutral 18 / 20，弃权 1 条
  D_2sem     18 / 20，弃权 1 条
  A_assert   15 / 20，弃权 0 条

⇒ G 的「9」不是「答错了」，是「有 10 条它不肯答」。

这一刀：把「对」和「答得出」分开。
  · 答得出 = 不弃权
  · 在答得出的里面对 = ok / (20 - 弃权)

若 G 在「答得出的 10 条」里对 9 条，那它不是「不会」，是「不肯」；
而 1F/2D 只是「肯」了。

⇒ 那 §五十七 的「不是语义，是短」就要改成更准的一句：
   「有一个短前缀 ⇒ 它肯答；前缀的长度只在肯与不肯之间起作用。」

只为报数。解释归提想法的人。
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "_coder41_out.json")


def main():
    print("== 我做了什么 ==")
    print("  从 c_41 的原始 JSON 重算：分开「答得出」与「答对」。")
    print(f"  环境 CPython {sys.version.split()[0]}")
    print()

    if not os.path.exists(SRC):
        raise SystemExit(f"找不到 {SRC}")
    rows = json.load(open(SRC, encoding="utf-8"))
    print(f"  读到 {len(rows)} 条")
    print()

    order = ["G_0none", "F_1neutral", "E_2neutral", "D_2sem", "H_3neutral",
             "A_assert", "I_5neutral", "J_6blank"]
    print("=" * 88)
    print("一 · 三列分开：答得出 / 答对 / 在答得出的里面对")
    print("=" * 88)
    print(f"  {'arm':<14}{'答得出':>8}{'弃权':>7}{'答对':>7}"
          f"{'答对/答得出':>14}{'答了wish':>10}")
    for arm in order:
        rs = [r for r in rows if r["arm"] == arm]
        n = len(rs)
        abst = sum(1 for r in rs if r["abstain"])
        ok = sum(1 for r in rs if r["ok"])
        ww = sum(1 for r in rs if r["wrong_wish"])
        answered = n - abst
        rate = f"{ok}/{answered} = {ok/answered:.0%}" if answered else "—"
        print(f"  {arm:<14}{answered:>8}{abst:>7}{ok:>7}{rate:>14}{ww:>10}")
    print()

    print("=" * 88)
    print("二 · G 那 10 条弃权的原文")
    print("=" * 88)
    for r in rows:
        if r["arm"] == "G_0none" and r["abstain"]:
            a = r["answer"].strip().replace("\n", " ")
            print(f"  {r['doors'][0]}/{r['doors'][1]}  {r['wish']}→{r['actual']}")
            print(f"     {a[:100]}")
    print()

    print("=" * 88)
    print("三 · 若只比「答得出的里面答对率」")
    print("=" * 88)
    print("  ⇒ 若 G 的答对率接近 F/D，那 G 的差别不是「会不会」而是「肯不肯」。")
    print("  ⇒ 若是这样，§五十七 的「越短越好」要收窄成：")
    print("     「有前缀 ⇒ 肯答；前缀短 ⇒ 在肯答的那些里略好一点」。")
    print()

    print("== 我没答什么 ==")
    print("  · 弃权判定是关键词（不知道/无法确定/没有写明/没有提供），")
    print("    可能漏标。我没逐条人工核。")
    print("  · 20 条样本太小，两档差 1-2 条不能当差别。")
    print("  · 我没重跑模型。")


if __name__ == "__main__":
    main()
