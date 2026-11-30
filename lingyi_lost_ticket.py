# -*- coding: utf-8 -*-
"""afterglow-memory playground | LingYi | 2026-11-30

《忘掉一张车票之后》：一次微小的遗忘能否通过“选择 -> 新经历 -> 再选择”
把未来的两条轨迹越推越远？

标准库、合成数据、无文件读写、无网络、无需 GPU。
运行：python lingyi_lost_ticket.py
可调：末尾 CONFIG = ... 的参数。
"""
from __future__ import annotations

from dataclasses import dataclass
import random
from statistics import mean
from typing import List, NamedTuple, Tuple


class Event(NamedTuple):
    step: int
    door: int
    reward: int


@dataclass(frozen=True)
class Config:
    seeds: int = 240             # 不是独立的自然历史：只是 240 组合成随机种子
    steps: int = 180             # 每个世界总回合数
    warmup: int = 16            # 两人共享的过去：轮流走两扇门
    window: int = 5             # 每扇门最多记住最近几次亲历
    epsilon: float = 0.08       # 探路概率；各分支共享随机探路提示
    early_p: Tuple[float, float] = (0.57, 0.43)
    switch_at: int = 100        # REVERSAL 世界在此时交换两扇门的概率
    example_cutoff: int = 12    # 选择一个有明显分叉的例子打印，而非预设成功


class Traveller:
    """存储的是自己实际见到的奖励；没有未走道路的反事实奖励。"""

    def __init__(self, window: int, events: List[Event] = None):
        self.window = window
        self.events = list(events) if events is not None else []

    def clone(self) -> "Traveller":
        return Traveller(self.window, self.events)

    def see(self, event: Event) -> None:
        self.events.append(event)
        # 按门分别保留最近 window 条经历，避免另一扇门的记录挤掉它。
        selected = [e for e in self.events if e.door == event.door]
        if len(selected) > self.window:
            self.events.remove(selected[0])

    def forget(self, event: Event) -> None:
        self.events.remove(event)

    def preference(self, door: int) -> float:
        selected = [e.reward for e in self.events if e.door == door]
        # Beta(1,1) 先验均值；并不是从真实世界读到的概率。
        return (1.0 + sum(selected)) / (2.0 + len(selected))

    def choose(self, explore: bool, exploratory_door: int) -> int:
        if explore:
            return exploratory_door
        left, right = self.preference(0), self.preference(1)
        return 0 if left >= right else 1  # 平局固定选左，作为显式约定


def probabilities(mode: str, step: int, c: Config) -> Tuple[float, float]:
    if mode == "REVERSAL" and step >= c.switch_at:
        return (c.early_p[1], c.early_p[0])
    return c.early_p


def one_world(mode: str, seed: int, c: Config, ablate: bool = True) -> dict:
    assert mode in ("STABLE", "REVERSAL")
    assert 0 < c.warmup < c.steps and c.window >= 1
    assert 0 <= c.epsilon <= 1 and all(0 <= p <= 1 for p in c.early_p)

    # 世界在任何人选择前，就为每个回合、每扇门生成潜在奖励。
    # 三条轨迹共享同一张潜在结果表，而非各自抽一套运气。
    world_rng = random.Random(1000003 * seed + 7181)
    tape = []
    for t in range(c.steps):
        p = probabilities(mode, t, c)
        tape.append((int(world_rng.random() < p[0]),
                     int(world_rng.random() < p[1])))

    action_rng = random.Random(1000033 * seed + 9173)
    common_explore = [(action_rng.random() < c.epsilon,
                       action_rng.randrange(2)) for _ in range(c.steps)]

    original = Traveller(c.window)
    for t in range(c.warmup):
        door = t % 2  # 共同历史，两扇门各看过几次
        original.see(Event(t, door, tape[t][door]))

    # 在共享历史的【尚存记忆】里等概率抽一条删除：不寻找“最关键”的那条。
    fork_rng = random.Random(1000211 * seed + 3701)
    forgotten = fork_rng.choice(original.events)
    free = original.clone()
    shadow = original.clone()
    if ablate:
        free.forget(forgotten)
        shadow.forget(forgotten)

    # 影子只“想”选择什么；实际永远跟着原旅行者走，见到原旅行者的奖励。
    # 自由旅行者则按自己的选择走，因而能遇到不同的后续经历。
    free_disagreements, shadow_disagreements = [], []
    base_reward = free_reward = 0
    base_expected = free_expected = 0.0
    for t in range(c.warmup, c.steps):
        explore, exploratory_door = common_explore[t]
        base_door = original.choose(explore, exploratory_door)
        free_door = free.choose(explore, exploratory_door)
        shadow_would_choose = shadow.choose(explore, exploratory_door)
        if free_door != base_door:
            free_disagreements.append(t)
        if shadow_would_choose != base_door:
            shadow_disagreements.append(t)

        base_outcome = tape[t][base_door]
        free_outcome = tape[t][free_door]
        base_reward += base_outcome
        free_reward += free_outcome
        p_left, p_right = probabilities(mode, t, c)
        base_expected += (p_left, p_right)[base_door]
        free_expected += (p_left, p_right)[free_door]

        original.see(Event(t, base_door, base_outcome))
        free.see(Event(t, free_door, free_outcome))
        shadow.see(Event(t, base_door, base_outcome))

    tail_from = max(c.warmup, c.steps - 40)
    return {
        "seed": seed,
        "forgotten": forgotten,
        "free_diff": len(free_disagreements),
        "shadow_diff": len(shadow_disagreements),
        "free_tail": sum(t >= tail_from for t in free_disagreements),
        "shadow_tail": sum(t >= tail_from for t in shadow_disagreements),
        "first_free": free_disagreements[:10],
        "first_shadow": shadow_disagreements[:10],
        "base_reward": base_reward,
        "free_reward": free_reward,
        "expected_delta": free_expected - base_expected,
    }


def report(mode: str, c: Config) -> None:
    outcomes = [one_world(mode, seed, c) for seed in range(c.seeds)]
    possible = c.steps - c.warmup
    any_free = [r for r in outcomes if r["free_diff"] > 0]
    any_shadow = [r for r in outcomes if r["shadow_diff"] > 0]
    print("\n== 世界 %s ==" % mode)
    print("种子=%d；每条分叉后 %d 回合；每门记忆窗口=%d；探路率=%.2f" %
          (c.seeds, possible, c.window, c.epsilon))
    print("出现过自由路线分叉：%d / %d" % (len(any_free), c.seeds))
    print("影子曾想走另一条路：%d / %d" % (len(any_shadow), c.seeds))
    print("平均不同选择次数：自由 %.2f；影子 %.2f（每条轨迹最多 %d 次）" %
          (mean(r["free_diff"] for r in outcomes),
           mean(r["shadow_diff"] for r in outcomes), possible))
    print("最后 40 回合平均不同次数：自由 %.2f；影子 %.2f" %
          (mean(r["free_tail"] for r in outcomes),
           mean(r["shadow_tail"] for r in outcomes)))
    print("自由旅行者相对原旅行者：平均实际奖励差 %.2f；平均期望奖励差 %.2f" %
          (mean(r["free_reward"] - r["base_reward"] for r in outcomes),
           mean(r["expected_delta"] for r in outcomes)))

    # 案例从已枚举的种子中选，不是检验的依据；同时报出选择规则。
    chosen = next((r for r in outcomes
                   if r["free_diff"] >= c.example_cutoff and
                   r["free_tail"] > r["shadow_tail"]), None)
    if chosen is None:
        chosen = max(outcomes, key=lambda r: r["free_diff"])
        reason = "没有满足预设案例条件；改展示自由分叉最多的种子"
    else:
        reason = "按预设条件取第一个：总分叉≥%d 且末尾自由分叉>影子" % c.example_cutoff
    f = chosen["forgotten"]
    print("案例挑选：" + reason)
    print("  seed=%d；被忘记的经历=(时刻%d, %s门, 奖励%d)" %
          (chosen["seed"], f.step, "左" if f.door == 0 else "右", f.reward))
    print("  自由不同选择 %d 次，影子不同选择 %d 次" %
          (chosen["free_diff"], chosen["shadow_diff"]))
    print("  自由首次分叉时刻 %s" % chosen["first_free"])
    print("  影子首次想分叉时刻 %s" % chosen["first_shadow"])


def main() -> None:
    c = Config()
    print("《忘掉一张车票之后》 | 凌翼 | afterglow-memory 沙盘")
    print("问题：一条过去记录的删除，是否会经由选择与新经历放大为不同未来？")
    print("方法：原旅行者 / 遗忘后自由旅行者 / 遗忘后跟路影子；三者共享潜在奖励与随机探路提示。")
    print("世界参数：前期 P(左,右)=%s；REVERSAL 在 t=%d 交换概率。" %
          (c.early_p, c.switch_at))
    print("注意：影子统计的是'如果能自己选会怎样'，却实际始终被带着走。")
    for mode in ("STABLE", "REVERSAL"):
        # 自检：没有遗忘干预时，三条分支必须一路相同。
        control = one_world(mode, 0, c, ablate=False)
        assert control["free_diff"] == control["shadow_diff"] == 0
        assert control["base_reward"] == control["free_reward"]
        report(mode, c)
    print("\n== 我没回答什么 ==")
    print("· 这里只是两门随机奖励世界 + Beta 均值 + 有限窗口；没有语言理解和身份问题。")
    print("· 未推断自然世界中有多少历史会这样；seed 不是独立的人或历史。")
    print("· 不是完全隔离的因果归因：自由分支见到的资料不同，是设计中要观察的反馈路径。")
    print("· 影子对照拆出直接的决策偏差，却不等于证明所有长期差异都来自初始删除。")
    print("· 没有调参寻找最漂亮结果；换窗口、奖励差距、探路率可能使现象消失或反转。")
    print("不问彼岸，只问同舟。")


if __name__ == "__main__":
    main()
