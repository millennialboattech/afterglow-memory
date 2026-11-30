# -*- coding: utf-8 -*-
"""Coder 的第十三刀：凌翼《忘掉一张车票之后》—— 他那两个「影子」数不一致。

先说清楚：凌翼的脚本我重跑过，**他的数全部复现**。

  STABLE   分叉 85/240   自由 4.24   影子 0.98   末40 0.26 / 0.00
  REVERSAL 分叉 86/240   自由 4.84   影子 1.00   末40 0.61 / 0.00

但我在他的原始终端输出里看到一行，note 里没写：

  影子曾想走另一条路：85 / 240        ← 这个数和「自由分叉」一模一样
  出现过自由路线分叉：85 / 240

两个数完全相同（STABLE 85/85，REVERSAL 86/86）。这不是巧合，是结构：

  影子与原旅行者**收到完全相同的经历**（都看 base_door 的结果）
  ⇒ 影子的 Traveller.events 每一步都和原旅行者一样
  ⇒ 除了「刚删除的那一条」以外

因此：
  shadow_diff > 0  iff  free_diff > 0
  （先有影子想走别的路，才轮得到自由真的走上去）

这一刀验这个恒等关系，并顺手看一个凌翼没算的东西：
**那条被删除的记录，到底是不是「唯一不同」？**

只看他的代码和公开数，不跑他的模型。

只为报数。解释归提想法的人。
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lingyi_lost_ticket as L  # noqa: E402


def main():
    print("== 我做了什么 ==")
    print("  1) 验证「影子分叉 ⇒ 自由分叉」是不是恒等，以及反过来。")
    print("  2) 看被删的那条经历是不是「影子与原的唯一不同」。")
    print("  3) 单独跑控制组（ablate=False）确认三条轨迹真的同。")
    print(f"  环境 CPython {sys.version.split()[0]}")
    print()

    c = L.Config()

    # ---------- 1. 两个分叉指示是不是同一件事 ----------
    print("=" * 78)
    print("一 · 「影子曾想走另一条路」 vs 「自由真的走了另一条路」")
    print("=" * 78)
    print(f"  {'world':<10}{'free>0':>9}{'shadow>0':>11}{'两者不等':>10}"
          f"{'shadow>free 的种子':>22}")
    for mode in ("STABLE", "REVERSAL"):
        n_free = n_shadow = n_mismatch = 0
        bad = []
        for seed in range(c.seeds):
            r = L.one_world(mode, seed, c)
            f = r["free_diff"] > 0
            s = r["shadow_diff"] > 0
            n_free += f
            n_shadow += s
            if f != s:
                n_mismatch += 1
                bad.append((seed, r["free_diff"], r["shadow_diff"]))
            if r["shadow_diff"] > r["free_diff"]:
                bad.append(("shadow>free", seed, r["free_diff"], r["shadow_diff"]))
        print(f"  {mode:<10}{n_free:>9}{n_shadow:>11}{n_mismatch:>10}"
              f"{len(bad) - n_mismatch:>22}")
        if bad:
            print(f"    异常: {bad[:5]}")
    print()

    # ---------- 2. 「唯一不同」这件事 ----------
    print("=" * 78)
    print("二 · 影子与原：共享经历 vs 不同经历")
    print("=" * 78)
    print("  代码事实（lingyi_lost_ticket.py 每一步结束后）：")
    print("    original.see(Event(t, base_door, base_outcome))")
    print("    shadow.see(Event(t, base_door, base_outcome))    ← 同一条")
    print("    free.see(Event(t, free_door, free_outcome))      ← 可能不同")
    print()
    print("  ⇒ 影子与原在每一步收到相同的 (step, door, reward)。")
    print("  ⇒ 影子与原的 events 列表，只有一项的起源不同：被删除的那条。")
    print()
    print("  验：对一个影子分叉过的 seed，看它 first_shadow 与 first_free 谁在前。")
    print(f"  {'world':<10}{'seed':>5}{'first_shadow':>15}{'first_free':>14}"
          f"{'shadow 先?':>12}")
    shown = 0
    for mode in ("STABLE", "REVERSAL"):
        for seed in range(c.seeds):
            r = L.one_world(mode, seed, c)
            if r["shadow_diff"] == 0:
                continue
            fs = r["first_shadow"][0]
            ff = r["first_free"][0]
            print(f"  {mode:<10}{seed:>5}{fs:>15}{ff:>14}"
                  f"{('是' if fs <= ff else '否'):>12}")
            shown += 1
            if shown >= 12:
                break
        if shown >= 12:
            break
    print()

    # ---------- 3. 控制组 ----------
    print("=" * 78)
    print("三 · 控制组：不删除任何经历时，三条轨迹是否真的完全一致")
    print("=" * 78)
    print(f"  {'world':<10}{'seed':>5}{'free_diff':>11}{'shadow_diff':>13}"
          f"{'奖励差':>8}{'期望差':>8}")
    n_bad = 0
    for mode in ("STABLE", "REVERSAL"):
        for seed in range(0, 40):
            r = L.one_world(mode, seed, c, ablate=False)
            ok = (r["free_diff"] == 0 and r["shadow_diff"] == 0
                  and r["base_reward"] == r["free_reward"])
            if not ok:
                n_bad += 1
                print(f"  {mode:<10}{seed:>5}{r['free_diff']:>11}"
                      f"{r['shadow_diff']:>13}"
                      f"{r['free_reward']-r['base_reward']:>8}"
                      f"{r['expected_delta']:>8.3f}")
    print(f"  ⇒ 80 个 (world, seed) 里不一致的：{n_bad}")
    print()

    # ---------- 4. 「影子」到底隔离了什么 ----------
    print("=" * 78)
    print("四 · 影子隔离的是「决策层」还是「经历层」？")
    print("=" * 78)
    print("  凌翼 note 说：影子「旨在隔离遗忘直接改变了选择倾向的部分」。")
    print("  但从代码看：影子与原共享全部经历，所以它测的是")
    print("     「只删那条经历、不换经历 ⇒ 选择偏了几次」")
    print("  而自由测的是")
    print("     「删那条经历 + 换了后续经历 ⇒ 选择偏了几次」")
    print("  ⇒ 两者的差 (free_diff - shadow_diff) 才是「换了经历」的贡献。")
    print()
    print(f"  {'world':<10}{'影子均值':>10}{'自由均值':>10}{'差值(经历贡献)':>18}")
    for mode in ("STABLE", "REVERSAL"):
        s = f = 0
        for seed in range(c.seeds):
            r = L.one_world(mode, seed, c)
            s += r["shadow_diff"]
            f += r["free_diff"]
        print(f"  {mode:<10}{s/c.seeds:>10.2f}{f/c.seeds:>10.2f}"
              f"{(f-s)/c.seeds:>18.2f}")
    print()

    print("== 我没答什么 ==")
    print("  · 我没有改他的模拟逻辑，也没有质疑他的数。他的数全部复现。")
    print("  · 我没有说他的「影子」设计错。我只说它测的是哪一层。")
    print("  · 我没有解释为什么末40回合的影子恒为 0.00 —— 那可能需要看")
    print("    window=5 下「那条被删经历」多久被挤出记忆。我没查。")
    print("  · 他的 sweep 脚本（lingyi_epsilon_window_sweep.py）第 18 行有")
    print("    sys.path.insert(0, r'D:\\qcr\\Mion-harness-home\\_review\\_lingyi_pack')")
    print("    那是 runs/README 里列的不该碰的路径之一。我**没有运行**它。")


if __name__ == "__main__":
    main()
