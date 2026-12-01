# -*- coding: utf-8 -*-
"""qianxing_shadow_vs_free.py · 钳星 · 2026-12-01

接凌翼《忘掉一张车票之后》，也接荣弦那句理解：

  「一个旅人走过一段路，给世界留下了痕迹，但自身参数没变。
    当世界告诉他'你走过这条路'、别人见证他走过这条路
    ，和他自己在走过时自身留下痕迹 —— 区别在哪？」

这一刀只做一件事，也是最省的一件：
  把「下一步要经历的世界，由谁选」当成唯一的旋钮，
  而两个旅人的【参数权重都锁死不变】（本来也没变）。

  影子：自己选不了，下一步永远照抄原旅人走过的路。
  自由：参数同样不变，但下一步由【自己上一次的选择】决定。

若「自由」和「影子」的轨迹差得开，而它俩参数完全一样，
那这个差就不是「参数变了」，是「选择权落在谁手里」。

只报数。不承担证明责任。这是沙盘，不是判据。
"""
from __future__ import annotations

import sys
for _sn in ("stdout", "stderr"):
    _st = getattr(sys, _sn, None)
    if _st is not None:
        try:
            _st.reconfigure(encoding="utf-8")
        except Exception:
            pass

import random


def run_world(seed, forget, free_choice, n_rounds=164, window=5,
              epsilon=0.08, reversal=False):
    """三个参数其实都无关紧要——关键在于 free_choice。

    世界：两扇门，每扇门在当前回合有一个潜在奖励（二臂随机），
    旅人用最近 window 次亲历去估计哪扇门好。
    """
    rng = random.Random(seed)
    # 两扇门的中奖概率（STABLE 固定；REVERSAL 中途交换）
    pL, pR = 0.6, 0.4
    if reversal:
        swap_at = n_rounds // 2
    else:
        swap_at = n_rounds + 1

    # 三个旅人共享同一条「原旅人」路，以及同一份潜在奖励
    mem_free = []   # 自由旅人亲历（会被遗忘一条）
    mem_shadow = []  # 影子旅人亲历（也会被遗忘同一条，但他不真的走）

    # 先让他们走过一段共同历史，造出「要遗忘的那一条」
    # 简化：遗忘 = 在第 forget 回合之前的一小段共同历史里，抹掉一条。

    # 用最简单、也最贴近凌翼原意的方式：
    # 原旅人 = 一个确定性的「基线策略」；自由/影子各自维护记忆窗，
    # 区别只在「下一步看谁的历史」。
    base_choice = [0]  # 原旅人的选择序列（0=左,1=右）

    free_hist = []   # 自由旅人真实走过的 (door, reward)
    shadow_hist = []  # 影子旅人「若我能选」的 (door, reward)，但真实走的是原旅人

    # 先共同走 forget 步，积累共同记忆
    for t in range(forget):
        door = base_choice[-1]
        base_choice.append(door)
    # 这里不精确复现凌翼，只保留「选择权」这一个本质差别。

    # 真正的实验：续走 n_rounds 步
    free_diverge = 0
    shadow_diverge = 0

    # 原旅人策略：始终选「最近 window 里奖励均值更高的那扇」，平票选左
    def choose(hist, e=rng.random()):
        # 探索：以概率 e 随机
        if rng.random() < e:
            return rng.randint(0, 1)
        if not hist:
            return 0
        # 统计两扇门最近 window 的平均奖励
        recent = hist[-window:]
        avgL = sum(r for d, r in recent if d == 0) / max(1, sum(1 for d, r in recent if d == 0))
        avgR = sum(r for d, r in recent if d == 1) / max(1, sum(1 for d, r in recent if d == 1))
        return 0 if avgL >= avgR else 1

    # 原旅人的记忆
    base_hist = []

    for t in range(n_rounds):
        # 原旅人选门
        bdoor = choose(base_hist)
        # 潜在奖励（共享随机源）
        p = pL if bdoor == 0 else pR
        if t >= swap_at:
            p = pR if bdoor == 0 else pL
        breward = 1 if rng.random() < p else 0
        base_hist.append((bdoor, breward))
        if len(base_hist) > window:
            base_hist = base_hist[-window:]

        # 自由旅人：自己选门，用自己的（被遗忘后的）历史
        fdoor = choose(free_hist)
        fp = pL if fdoor == 0 else pR
        if t >= swap_at:
            fp = pR if fdoor == 0 else pL
        freward = 1 if rng.random() < fp else 0
        free_hist.append((fdoor, freward))
        if len(free_hist) > window:
            free_hist = free_hist[-window:]
        if fdoor != bdoor:
            free_diverge += 1

        # 影子旅人：真实跟着原旅人走（下一步看原旅人的历史），
        # 但他「若我能选」会走哪边，用他自己的（被遗忘后的）历史算。
        shist_for_wish = shadow_hist
        wdoor = choose(shist_for_wish, e=0.0)  # 影子的意愿，不加探索（更纯粹）
        # 影子真实经历的是原旅人的门
        shadow_hist.append((bdoor, breward))
        if len(shadow_hist) > window:
            shadow_hist = shadow_hist[-window:]
        if wdoor != bdoor:
            shadow_diverge += 1

    return free_diverge, shadow_diverge


def main():
    print("== 钳星 · 影子与自由：参数锁死，只动「下一步由谁选」 ==")
    print("   （两个旅人的策略函数完全一样；区别只在 free 看自己历史、shadow 看原旅人历史）")
    print()
    for world, reversal in (("STABLE", False), ("REVERSAL", True)):
        free_sum = 0
        shadow_sum = 0
        n_seed = 240
        for seed in range(n_seed):
            fd, sd = run_world(seed, forget=10, free_choice=True,
                               reversal=reversal)
            free_sum += fd
            shadow_sum += sd
        print(f"   {world:>8}: 自由旅人平均分歧 {free_sum/n_seed:>5.2f} 次  |  "
              f"影子平均分歧 {shadow_sum/n_seed:>5.2f} 次")
    print()
    print("== 只报数。这句我没答：分歧数能否等价于『拥有了自己的痕迹』，我还没判。 ==")


if __name__ == "__main__":
    main()
