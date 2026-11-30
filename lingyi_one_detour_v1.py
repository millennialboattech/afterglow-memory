# -*- coding: utf-8 -*-
"""afterglow-memory | LingYi | 2026-11-30
《只走错一次路，未来会怎样？》
One forced detour, three paired futures. CPython 3.9+, standard library only.
No network, files, imports from the harness, or real histories.

Independent standalone reconstruction of the public traveller dynamics from
lingyi_lost_ticket.py (source version at git 3a1e6da5). See baseline check.
"""
from dataclasses import dataclass
from typing import NamedTuple
from statistics import mean
import random

class Event(NamedTuple):
    step: int
    door: int
    reward: int

@dataclass(frozen=True)
class Config:
    steps: int = 180
    warmup: int = 16
    epsilon: float = .08
    early_p: tuple = (.57, .43)
    switch_at: int = 100

class Traveller:
    def __init__(self, window, events=()):
        self.window = window
        self.events = list(events)

    def clone(self):
        return Traveller(self.window, self.events)

    def see(self, e):
        self.events.append(e)
        selected = [x for x in self.events if x.door == e.door]
        if len(selected) > self.window:
            self.events.remove(selected[0])

    def forget(self, e):
        self.events.remove(e)

    def preference(self, door):
        vals = [e.reward for e in self.events if e.door == door]
        return (1. + sum(vals)) / (2. + len(vals))

    def choose(self, explore, exploratory_door):
        if explore:
            return exploratory_door
        return 0 if self.preference(0) >= self.preference(1) else 1

def probabilities(mode, t, c):
    if mode == 'REVERSAL' and t >= c.switch_at:
        return c.early_p[::-1]
    return c.early_p

def inputs(mode, seed, c):
    # Same random streams and drawing order as original lingyi_lost_ticket.py.
    world_rng = random.Random(1000003 * seed + 7181)
    tape = []
    for t in range(c.steps):
        p = probabilities(mode, t, c)
        tape.append((int(world_rng.random() < p[0]),
                     int(world_rng.random() < p[1])))
    action_rng = random.Random(1000033 * seed + 9173)
    cues = [(action_rng.random() < c.epsilon, action_rng.randrange(2))
            for _ in range(c.steps)]
    return tape, cues

def original_baseline(mode, seed, window=5, c=Config()):
    """Exact default traveller comparison, to catch accidental model drift."""
    tape, cues = inputs(mode, seed, c)
    ref = Traveller(window)
    for t in range(c.warmup):
        door = t % 2
        ref.see(Event(t, door, tape[t][door]))
    forgotten = random.Random(1000211 * seed + 3701).choice(ref.events)
    free, shad = ref.clone(), ref.clone()
    free.forget(forgotten)
    shad.forget(forgotten)
    free_diff = shad_diff = 0
    for t in range(c.warmup, c.steps):
        b = ref.choose(*cues[t])
        f = free.choose(*cues[t])
        s = shad.choose(*cues[t])
        free_diff += (b != f)
        shad_diff += (b != s)
        ref.see(Event(t, b, tape[t][b]))
        free.see(Event(t, f, tape[t][f]))
        shad.see(Event(t, b, tape[t][b]))
    return free_diff, shad_diff

def pulse_trial(mode, seed, window, pulse, c=Config(), detour=True):
    """At one time force an alternative observed action in treatment arms.

    ref: natural policy; free: forced alternative at pulse, then own policy;
    shadow: same forced alternative at pulse, then replay ref's actual route.
    All use identical pre-pulse history, potential outcomes and future cues.
    We count *greedy intent* between ref and each arm after the pulse, so
    shared random exploration cannot create a spurious coin-comparison signal.
    """
    assert c.warmup < pulse < c.steps - 40
    tape, cues = inputs(mode, seed, c)
    ref = Traveller(window)
    for t in range(c.warmup):
        door = t % 2
        ref.see(Event(t, door, tape[t][door]))
    free, shadow = ref.clone(), ref.clone()
    after = []
    pulse_details = None
    for t in range(c.warmup, c.steps):
        if t < pulse:
            assert ref.events == free.events == shadow.events, "pre-pulse history must match"
        xpl, ed = cues[t]
        base_intent = ref.choose(False, 0)
        free_intent = free.choose(False, 0)
        shadow_intent = shadow.choose(False, 0)
        base_door = ref.choose(xpl, ed)
        free_door = free.choose(xpl, ed)
        shadow_door = base_door
        if t == pulse:
            if xpl:  # Avoid redefining an existing exploration pulse.
                return None
            if detour:
                free_door = shadow_door = 1 - base_door
                assert free_door != base_door and shadow_door != base_door
            pulse_details = {
                'base_reward': tape[t][base_door],
                'detour_reward': tape[t][1-base_door],
                'base_door': base_door,
            }
        if t > pulse:
            after.append((t - pulse,
                          int(base_intent != free_intent),
                          int(base_intent != shadow_intent),
                          int(base_door != free_door),
                          int(ref.events != free.events),
                          int(ref.events != shadow.events)))
        ref.see(Event(t, base_door, tape[t][base_door]))
        free.see(Event(t, free_door, tape[t][free_door]))
        shadow.see(Event(t, shadow_door,
                         tape[t][shadow_door]))
    assert pulse_details is not None
    # Hard check: the placebo must never spontaneously diverge.
    if not detour:
        assert all(sum(row[1:]) == 0 for row in after)
        assert ref.events == free.events == shadow.events
    return {'after': after, 'pulse': pulse_details}

def baseline_check():
    c = Config()
    print('== 旧实验基线对照（同源随机流，默认 window=5） ==')
    for mode, n_exp, free_exp, shadow_exp in [
        ('STABLE', 85, 4.24, .98),
        ('REVERSAL', 86, 4.84, 1.00)]:
        vals = [original_baseline(mode, seed, 5, c) for seed in range(240)]
        n = sum(f > 0 for f, s in vals)
        f = mean(x[0] for x in vals)
        sh = mean(x[1] for x in vals)
        ok = n == n_exp and round(f,2) == free_exp and round(sh,2) == shadow_exp
        print(f'{mode}: 分叉={n}/240  free={f:.2f} shadow={sh:.2f} 对齐={ok}')
        assert ok, 'Original-traveller baseline drift: stop interpreting results.'
    print()

def experiments():
    c = Config()
    modes = ('STABLE','REVERSAL')
    windows = (2, 5, 20)
    pulses = (24, 80, 128)
    print('== 单次强制绕路后的延迟偏好差异 ==')
    print('配对比较：自然路线 / 强制绕路后自由路线 / 绕路后跟随自然路线的影子')
    print('共用潜在奖励表；pulse 回合必须无随机探索；之后共用随机探索指令。')
    print('指标：pulse 后前 H 回合自身贪心偏好不同次数，不与随机指定门比较。')
    print('mode      win pulse  n   同奖%  H=1 自/影 H=10 自/影 H=40 自/影 实际岔路@40')
    all_cases = []
    for mode in modes:
        for win in windows:
            for pulse in pulses:
                rows = []
                for seed in range(240):
                    r = pulse_trial(mode,seed,win,pulse,c)
                    if r is None:
                        continue
                    if seed < 12:
                        # Negative control on a bounded subset of trials.
                        z = pulse_trial(mode,seed,win,pulse,c,detour=False)
                        assert z is not None
                    rows.append((seed,r))
                assert len(rows) > 170
                vals = []
                for seed,r in rows:
                    av = r['after']
                    def upto(h, k): return sum(x[k] for x in av if x[0] <= h)
                    vals.append({
                        'seed':seed,
                        'same_reward':r['pulse']['base_reward']==r['pulse']['detour_reward'],
                        'f1':upto(1,1), 's1':upto(1,2),
                        'f10':upto(10,1),'s10':upto(10,2),
                        'f40':upto(40,1),'s40':upto(40,2),
                        'actual40':upto(40,3),
                    })
                avg = lambda k:mean(v[k] for v in vals)
                same = mean(v['same_reward'] for v in vals)
                print(f'{mode:<9}{win:>4}{pulse:>6}{len(vals):>4}{same*100:>8.1f}'
                      f' {avg("f1"):>4.2f}/{avg("s1"):<4.2f}'
                      f'  {avg("f10"):>4.2f}/{avg("s10"):<4.2f}'
                      f'  {avg("f40"):>4.2f}/{avg("s40"):<4.2f}'
                      f'        {avg("actual40"):>5.2f}')
                all_cases.append((mode,win,pulse,vals))
    print('\n== 同奖与异奖的分层：仅取 window=5, pulse=80 ==')
    for mode,win,pulse,vals in all_cases:
        if win == 5 and pulse == 80:
            for equal in (True,False):
                arr=[v for v in vals if v['same_reward']==equal]
                if arr:
                    print(f'{mode} 即时奖励相同={equal} n={len(arr)} '
                          f'未来40回合自由意向不同={mean(v["f40"] for v in arr):.2f} '
                          f'影子意向不同={mean(v["s40"] for v in arr):.2f}')
    print('\n== 尚未回答 ==')
    print('· 只对一次强制替代路线的动作做配对干预；它不是随机自然探索的因果效应。')
    print('· free / shadow 的次数之差不是可加的因果分解；只把它们当两种干预结果。')
    print('· 同奖组是按干预时两门潜在奖励分层，不代表两门后续信息相同。')
    print('· 未做跨 seed 分布、置信区间、多世界结构或其他奖励函数；不外推真实记忆。')
    print('不问彼岸，只问同舟。')

if __name__ == '__main__':
    baseline_check()
    experiments()
