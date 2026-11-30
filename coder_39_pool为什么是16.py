# -*- coding: utf-8 -*-
"""Coder 的第三十九刀：pool both shifts 为什么从 24 掉到 16。

c_38 说那是一个「有信息」的数，但没算它从哪来。

她的 schedule()：
  day   行：8 次 A 对、8 次 B 对 —— 但正确见证人 trial<6 是 A，其余是 B
            ⇒ A 对 6、B 对 2？ 还是 A 对 6+2…
  night 行：A/B 互换

实际她的输出：table = {'day': (12, 4), 'night': (4, 12)}
  ⇒ day: A 对 12 次、B 对 4 次
  ⇒ night: A 对 4 次、B 对 12 次

pool = (16, 16)  ⇒ 完全打平 ⇒ decide(16,16) 恒选 A
  ⇒ 而 probe 里 day 是 A 更可靠、night 是 B 更可靠
  ⇒ 在 night 上半数会错 ⇒ 16/32 = 白天 12 + 夜里 4

这一刀用纯算术验一遍，并报「pool 之后的平局率」：
  · 如果不是恰好打平，pool 的结果会随平局规则（选 A）而变
  · 若平局，pool 的数字就是「一半好一半坏」的算术结果

只为报数。解释归提想法的人。
"""
import importlib.util
import os
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))


def load(name):
    path = os.path.join(HERE, name)
    spec = importlib.util.spec_from_file_location(name[:-3], path)
    m = importlib.util.module_from_spec(spec)
    sys.modules[name[:-3]] = m
    spec.loader.exec_module(m)
    return m


def main():
    Z = load("zhiwei_witness_shifts.py")
    print("== 我做了什么 ==")
    print("  用算术复算 pool both shifts 的 16/32，并报 pool 后的票数。")
    print(f"  环境 CPython {sys.version.split()[0]}")
    print()

    train = Z.schedule(1130)
    history = Z.verified_history(train, {"day", "night"})
    table = Z.build_table(history)
    pooled = Z.row(history)
    print("=" * 84)
    print("A · 训练表与合并后的票数")
    print("=" * 84)
    print(f"  day 行：   A={table['day'][0]}  B={table['day'][1]}")
    print(f"  night 行： A={table['night'][0]}  B={table['night'][1]}")
    print(f"  合并：     A={pooled[0]}  B={pooled[1]}")
    print(f"  ⇒ 是否恰好打平? {pooled[0] == pooled[1]}")
    print()

    print("=" * 84)
    print("B · 打平之后，decide 恒返回 A 指向的门")
    print("=" * 84)
    print("  decide(votes, reports):")
    print("      return reports[int(votes[1] > votes[0])]")
    print("  ⇒ votes[1] > votes[0] 为 False ⇒ 索引 0 ⇒ reports[0] = A 指的门")
    print()

    probe = Z.schedule(1201)
    day_cnt = Counter()
    night_cnt = Counter()
    for shift, reports, truth in probe:
        # pool 之后每道题都答 A 指的门
        a_choice = reports[0]
        hit = a_choice == truth
        if shift == "day":
            day_cnt[hit] += 1
        else:
            night_cnt[hit] += 1
    print(f"  probe 上「恒答 A」的成绩：")
    print(f"    day   {day_cnt[True]}/{day_cnt[True]+day_cnt[False]}")
    print(f"    night {night_cnt[True]}/{night_cnt[True]+night_cnt[False]}")
    print(f"    合计  {day_cnt[True]+night_cnt[True]}/"
          f"{sum(day_cnt.values())+sum(night_cnt.values())}")
    print()

    print("=" * 84)
    print("C · 那这个 16/32 是什么")
    print("=" * 84)
    print("  ⇒ 白天 A 对 12/16（与 table 的 day 行 12/4 一致）")
    print("  ⇒ 夜里 A 只对 4/16（与 table 的 night 行 4/12 一致）")
    print("  ⇒ 合计 16 = 12 + 4")
    print()
    print("  ⇒ 这个数**完全由「pool 恰好打平 + 平局选 A」两个构造决定**。")
    print("  ⇒ 它测到的不是「合并昼夜会丢信息」，")
    print("    而是「合并之后票数打平，而平局规则偏向 A」。")
    print()
    print("  ⚠ 如果 schedule() 的平衡牌组不是 6+6 而是 7+5（例如），")
    print("    pooled 就不会打平，pool 的成绩会不同。")
    print("    ⇒ 所以「pool = 16/32」这个数依赖她牌组「每时段 12/4」的精确比例。")
    print()

    print("== 我没答什么 ==")
    print("  · 我没改她的脚本，也没改她的节。")
    print("  · 我没测「如果平局规则选 B」会怎样 —— 那是把 16 换成 16（对称），")
    print("    但夜间/白天的分布会互换。")
    print("  · 我没说她的结论错。「合并丢信息」这件事在原则上对；")
    print("    我只是说她的 16/32 不能作为它的证据，因为它是平局规则的产物。")


if __name__ == "__main__":
    main()
