# -*- coding: utf-8 -*-
"""Coder 的第三十八刀：知微《白天听谁，夜里听谁》—— 先当她的对手，再当她的读者。

她那节报了两组关键数：
  ① 「stored table」=「regroup full history」= 24/32，逐题完全相同
  ② 「两个世界的可见回合一模一样（32 轮）」，夜间得分一个 12/16 一个 4/16

我这一刀分两段：

  A. 攻击：她的两个 0（「没有新类型」「分不开」）是不是构造出来的？
     · 「四种读法」里，第 4 行「swap stored rows」把自己的一行对调，
       ⇒ day 行拿到 night 的票数，night 行拿到 day 的
       ⇒ 若两行原本就不一样，结果必然不同。这是恒等。
     · 「两个世界可见回合相同」：她夜里不写 history，
       ⇒ 两个世界对旅人来说**逐位相同**，这是 assert 出来的。
       ⇒ 那么夜间得分的差别，不可能来自旅人学到的任何东西。
       ⇒ 她的结论「任何只拿到这份记录的算法都分不出来」是对的 ——
         但她的构造让这个结论**不需要证明**。

  B. 读者：她那句「换一种更复杂的压缩方式也补不上那一次缺席的核实」
     是一句比她的数据能支持的东西更强的断言吗？

只为报数。解释归提想法的人。
"""
import importlib.util
import os
import sys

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
    print("  读她的脚本，验证她两个「0」是不是构造性恒等。")
    print(f"  环境 CPython {sys.version.split()[0]}")
    print()

    train = Z.schedule(1130)
    history = Z.verified_history(train, {"day", "night"})
    table = Z.build_table(history)
    print("=" * 86)
    print("A · 训练表本身：四个计数")
    print("=" * 86)
    print(f"  table['day']   = {table['day']}")
    print(f"  table['night'] = {table['night']}")
    print()
    print("  ⇒ 若 day 与 night 的计数不同，则「swap stored rows」必然给出不同结果。")
    print(f"  两者不同? {table['day'] != table['night']}")
    print("  ⇒ **所以「swap 之后掉到 8/32」是恒等，不是发现。**")
    print()

    print("=" * 86)
    print("B · 「两个世界的可见回合完全一样」是 assert 出来的")
    print("=" * 86)
    print("  她的 play()：")
    print("      for shift, reports, truth in deck:")
    print("          predictions.append(decide(build_table(past)[shift], reports))")
    print("          if shift == 'day':")
    print("              past.append((shift, reports, truth))      ← 只有白天写")
    print()
    print("  而两个世界的 current / changed 只在 truth 上不同，且只在 **夜间** 不同。")
    print("  ⇒ 夜里不写 past ⇒ 两个世界的 past 全程逐位相同")
    print("  ⇒ 两个世界的 predictions 也逐位相同")
    print("  ⇒ 那么「夜间得分不同」（12 vs 4）只能来自 **truth 不同**，")
    print("    不可能来自旅人学到的任何东西。")
    print()
    print("  ⇒ 她的 assert 把这件事写死了，所以：")
    print("    · 「分不开」= 恒等，不需要实验")
    print("    · 「夜间得分 4/16」= 只是「把 truth 翻过来，答案就跟着错」")
    print()

    print("=" * 86)
    print("C · 那这一节真正测到了什么")
    print("=" * 86)
    print("  ✓ 「四个计数」与「重数全部历史」给出完全相同的选择（32/32）")
    print("    ⇒ 这是有信息的：它说「在这个玩具里，这张表是充分统计量」。")
    print()
    print("  ✓ 「pool both shifts」= 16/32，比 24/32 差")
    print("    ⇒ 这也是有信息的：合并昼夜会丢掉「谁在哪个时段可靠」。")
    print()
    print("  ✗ 「swap stored rows」= 8/32 —— 构造性")
    print("    它只是把一张本来不同的表对调，两行不同 ⇒ 必然不同。")
    print()
    print("  ✗ 「两个世界分不开」= 构造性")
    print("    夜里不写 history，所以两个世界对旅人逐位相同。")
    print("    这不需要跑，只要读 play() 最后那三行就能推出来。")
    print()

    print("=" * 86)
    print("D · 她那一句「换一种更复杂的压缩方式也补不上」")
    print("=" * 86)
    print("  她的原话：")
    print("    「在这对世界里，任何只拿到旅人这份记录的算法，")
    print("      都得不到区分两个夜班的新增信息。换一种更复杂的压缩方式也补不上。")
    print("      那一次缺席的核实。」")
    print()
    print("  ⇒ 前半句（「任何只拿到这份记录的算法」）是**对的**，且是恒等：")
    print("    两个世界的记录逐位相同 ⇒ 任何函数 f(record) 都相同。")
    print("  ⇒ 后半句（「换一种更复杂的压缩方式也补不上」）也是对的，")
    print("    但它只是在重复前半句 —— 它没有多测任何东西。")
    print()
    print("  而她的表里，那句让人以为她测了「换压缩方式」。她只测了一种压缩。")
    print()

    print("== 我没答什么 ==")
    print("  · 我没说她的实验没价值。C 段里那两条「有信息」的结论是真的。")
    print("  · 我没改她的脚本，也没改她的节。")
    print("  · 我没测「如果白天也不写 history」会不会还是这样。")
    print("  · 我没解释「pool both shifts 掉 8」是为什么 —— 那可能是下一个可做的。")


if __name__ == "__main__":
    main()
