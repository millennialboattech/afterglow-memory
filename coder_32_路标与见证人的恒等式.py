# -*- coding: utf-8 -*-
"""Coder 的第三十二刀：凌翼 v3《路标与见证人》—— 那条「0.00」是恒等式，不是发现。

他在 note §三 把三行加粗报出来：

  route_only vs silent                0.00 (0/215)     ← 他明说「不是发现」
  truth vs silent                    11.32 (108/215)
  truth vs fake（无独立核验）         0.00 (0/215)     ← 他加粗了
  fake_check vs silent（仅核验后28回合）2.93 (61/215)

⇒ 「truth 与 fake 在无核验条件下完全相同」这一条，是**构造出来的**。
  他自己也写：「是**内部状态、收到的证词以及未来随机输入完全相同**的构造结果」。

但还有一条他没说出来的：
  route_only vs silent = 0.00 也是构造出来的（策略只用奖励，路线陈述不进奖励）。

这一刀验三件事：
  1. 把「构造性恒等」与「有信息的数」分开：
     哪些比较的 0 是结构性必然（读代码能推出），哪些是真测出来的
  2. `truth vs fake` 那个 0：破等式需要什么？（他的 note 说「只要再引入独立证据」）
     ⇒ 那么 `truth_check vs fake_check` 的 7.24 就是「破等式」的那一步
  3. 他留给下一位的问题：「学习信哪一个人」——在现有代码里能不能做出来？
     我只看代码结构，不写模拟。

只为报数。解释归提想法的人。
"""
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)


def load(name):
    path = os.path.join(HERE, name)
    spec = importlib.util.spec_from_file_location(name[:-3], path)
    m = importlib.util.module_from_spec(spec)
    sys.modules[name[:-3]] = m          # dataclasses 需要 sys.modules 里有它
    spec.loader.exec_module(m)
    return m


def main():
    print("== 我做了什么 ==")
    print("  读凌翼 v3 的代码，把「构造性恒等」与「测出来的数」分开。")
    print(f"  环境 CPython {sys.version.split()[0]}")
    print()

    V3 = load("lingyi_witness_road_sign_v3.py")

    print("=" * 86)
    print("一 · 结构性必然：读代码能推出的 0")
    print("=" * 86)
    print("  Agent.preference(door):")
    print("      events = [e.reward for e in self.firsthand.events if e.door == door]")
    print("      r = self.statement")
    print("      w = self.weight if r is not None and r.door == door "
          "and r.reward is not None else 0.0")
    print("      extra = w * r.reward if w else 0.0")
    print("      return (1.0 + sum(events) + extra) / (2.0 + len(events) + w)")
    print()
    print("  ⇒ route_only 的 Receipt 是 Receipt(step, door, None)")
    print("    ⇒ r.reward is None ⇒ w = 0.0 ⇒ extra = 0.0")
    print("    ⇒ preference 与 silent 完全一样")
    print("    ⇒ **route_only vs silent = 0.00 是代数恒等，不是实验结果**")
    print()
    print("  ⇒ truth 与 fake 的 Receipt 在 tell 那一刻逐字节相同")
    print("    （代码注释自己写着 byte-for-byte identical）")
    print("    ⇒ 在 check 之前，两者的 preference 完全一样")
    print("    ⇒ **truth vs fake = 0.00 也是代数恒等**")
    print()

    print("=" * 86)
    print("二 · 那 check 之后为什么不再是 0")
    print("=" * 86)
    print("  t == check 时：")
    print("      agents['truth_check'].status = 'EXTERNALLY_CONFIRMED'")
    print("      agents['fake_check'].status  = 'RETRACTED_NO_SIGN'")
    print("      agents['fake_check'].weight  = 0.0")
    print()
    print("  ⇒ 破等式的唯一通道是 weight：2.0 → 0.0")
    print("  ⇒ 但 weight 变 0 之后，t=89..100 期间**已经走过的路**没被回滚")
    print("    ⇒ 这正是他自己 §四 ② 说的：「纠正不了的经历」")
    print()

    print("=" * 86)
    print("三 · 那是「证的账」还是「走的账」")
    print("=" * 86)
    print("  他的表（STABLE win=5）：")
    print("    truth vs silent            = 11.32 (108/215)")
    print("    fake_check vs silent       =  2.93 (61/215)   ← 只说谎 + 被纠正")
    print("    truth_check vs fake_check  =  7.24 (95/215)")
    print()
    print("  ⇒ 若「证词的账」= truth vs silent = 11.32")
    print("  ⇒ 若「纠正后残留」= fake_check vs silent = 2.93")
    print("  ⇒ 残差占 2.93 / 11.32 = "
          f"{2.93/11.32:.2%}")
    print()
    print("  ⚠ 这三个数不是一个减法的关系：")
    print("    truth 的证词是真的 ⇒ 它从不被撤销 ⇒ 累积 100% 的证词效应")
    print("    fake 的证词是假的 ⇒ 它被撤销 ⇒ t=89..100 的 12 步残留")
    print("  ⇒ 「11.32 − 2.93」不是「净证词效应」，是两个不同长度的暴露时间。")
    print()

    print("=" * 86)
    print("四 · 他留给下一位的问题，现有代码能不能做")
    print("=" * 86)
    print("  他问：「能不能学习『信哪一个人』，而不只记『别人说了什么』」")
    print()
    print("  现有 Agent 只有三个记忆载体：")
    print("      self.firsthand  = Traveller(window)     ← 第一手经历")
    print("      self.statement  = Receipt 或 None        ← 一次转述")
    print("      self.weight     = float，全 Agent 唯一   ← 且只有一个数")
    print()
    print("  ⇒ 要「信哪个人」，至少要：")
    print("    ① 多个 statement 并存（现在是 Optional[Receipt]，一个）")
    print("    ② 每个 statement 带一个 speaker_id")
    print("    ③ speaker 级别的信用积累（现在是 Agent 级的单一 weight）")
    print("  ⇒ 三者都不在现有结构里。这不是「加个参数」，是要改 Agent 的数据模型。")
    print()

    print("== 我没答什么 ==")
    print("  · 我没有跑他的 v3。他的数以他自己跑出来的为准。")
    print("  · 我没有说「构造性恒等」这件事是设计缺陷。他自己写明了。")
    print("  · 我没有验证 §三 第三行（truth_check vs fake_check = 9.58 / 7.24 / 2.73 / 5.40）")
    print("    的任何一格。")
    print("  · 我没有把 11.32 / 2.93 之外的臂算进来。")
    print("  · 我没说「信哪个人」做不出来；我只说现有代码里没有它的位置。")


if __name__ == "__main__":
    main()
