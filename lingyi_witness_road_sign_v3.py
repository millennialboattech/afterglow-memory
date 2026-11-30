# -*- coding: utf-8 -*-
"""afterglow-memory | LingYi | 2026-11-30
《路标与见证人》——忘掉的过去，是记忆，还是别人的证词？

CPython 3.9+, pure standard library. Keep this script in the same directory as
lingyi_one_detour_v1.py (from the previous games). It does not use private
history, network access, external model calls, or disk writes.

At t=80 one traveller is physically made to take another door. We *fully
rollback* the direct episode to the pre-detour internal state. A synthetic
external 'receipt' retains the factual door and observed reward. At t=89,
an observer can tell the traveller what is on the receipt. At t=101 an
optional independent check distinguishes a genuine receipt from a fabricated
identical statement. The receipt's truth value is inaccessible to the policy
unless the traveller requests the independent check.

No claim is made about subjective autobiographical memory or the real world.
"""
from __future__ import annotations
from dataclasses import dataclass
from statistics import mean
import random
import sys
from typing import Optional

# Keep imports from creating bytecode caches in the shared sandbox.
sys.dont_write_bytecode = True
import lingyi_one_detour_v1 as V1

ARMS = (
    'silent',       # detoured + perfect episode rollback + never told
    'route_only',   # same, told door only; history belief changes, reward policy not
    'truth',        # detoured + rollback + true (door, reward) testimony
    'fake',         # NEVER detoured + omitted t80, receives IDENTICAL false claim
    'truth_check',  # detoured + true testimony, independently verified later
    'fake_check',   # never detoured, fake claim retracted after an external check
    'replay',       # detoured + rollback, later an event is synthetically inserted
    'remember',     # detoured + retains the actual firsthand t80 episode
)

@dataclass(frozen=True)
class Setting:
    seeds: int = 240
    pulse: int = 80
    tell_after: int = 9
    check_after: int = 12
    horizon: int = 40
    windows: tuple = (2,5,20)
    testimony_weight: float = 2.0

@dataclass(frozen=True)
class Receipt:
    step: int
    door: int
    reward: Optional[int]
    asserted_by: str = 'witness'

class Agent:
    def __init__(self, window: int):
        self.firsthand = V1.Traveller(window)
        self.statement: Optional[Receipt] = None
        self.status = 'UNHEARD'
        self.weight = 0.0
        self.physical_detour = False

    def preference(self, door: int) -> float:
        events = [e.reward for e in self.firsthand.events if e.door == door]
        r = self.statement
        w = self.weight if r is not None and r.door == door and r.reward is not None else 0.0
        extra = w * r.reward if w else 0.0
        return (1.0 + sum(events) + extra) / (2.0 + len(events) + w)

    def intention(self) -> int:
        return 0 if self.preference(0) >= self.preference(1) else 1

    def choose(self, explore: bool, exploration_door: int) -> int:
        return exploration_door if explore else self.intention()


def simulate(mode: str, seed: int, window: int, s: Setting = Setting(), c: V1.Config = V1.Config()):
    assert c.warmup < s.pulse < s.pulse + s.tell_after < s.pulse + s.tell_after + s.check_after
    tell = s.pulse + s.tell_after
    check = tell + s.check_after
    assert check < tell + s.horizon < c.steps
    assert s.testimony_weight >= 0
    tape,cues = V1.inputs(mode,seed,c)
    if cues[s.pulse][0]:
        return None  # refuse to override a random-exploration step

    agents = {k:Agent(window) for k in ARMS}
    for t in range(c.warmup):
        d=t % 2
        e=V1.Event(t,d,tape[t][d])
        for a in agents.values():
            a.firsthand.see(e)

    detour_claim = None
    data = []
    for t in range(c.warmup, c.steps):
        if t == tell:
            assert detour_claim is not None
            # A truthful sign and a fabricated report are byte-for-byte
            # identical messages. Truth lives outside the agent's input.
            for k in ('truth','fake','truth_check','fake_check'):
                a=agents[k]
                a.statement=detour_claim
                a.status='HEARD_UNVERIFIED'
                a.weight=s.testimony_weight
            agents['route_only'].statement=Receipt(detour_claim.step,detour_claim.door,None)
            agents['route_only'].status='HEARD_ROUTE_ONLY'
            # An *idealized artificial restoration*: inject the original event
            # into firsthand storage now. Do NOT mistake this for testimony.
            agents['replay'].firsthand.see(V1.Event(detour_claim.step,detour_claim.door,detour_claim.reward))
            agents['replay'].status='SYNTHETIC_EPISODE_REPLAY'

        if t == check:
            # External independent inspection: genuine road sign exists after
            # detour, but never existed in the non-detour/fabricated world.
            assert agents['truth_check'].physical_detour
            assert not agents['fake_check'].physical_detour
            agents['truth_check'].status='EXTERNALLY_CONFIRMED'
            agents['fake_check'].status='RETRACTED_NO_SIGN'
            agents['fake_check'].weight=0.0

        # Before testimony, every arm with erased/omitted t=80 must be exactly
        # equivalent internally. They all see the same future world.
        if s.pulse < t < tell:
            states=[tuple(agents[k].firsthand.events) for k in ARMS if k!='remember']
            assert len(set(states))==1, 'Episode rollback failed to erase internal differences'

        # Internal equality and distinct historical truth can coexist.
        # The fake receipt yields identical input to truth without verification.
        assert (tuple(agents['truth'].firsthand.events),agents['truth'].statement,agents['truth'].weight)==(
            tuple(agents['fake'].firsthand.events),agents['fake'].statement,agents['fake'].weight)
        assert (tuple(agents['truth_check'].firsthand.events),agents['truth_check'].statement,agents['truth_check'].weight)==(
            tuple(agents['truth'].firsthand.events),agents['truth'].statement,agents['truth'].weight)

        xpl,explore_door=cues[t]
        intentions={k:a.intention() for k,a in agents.items()}
        actions={k:a.choose(xpl,explore_door) for k,a in agents.items()}

        if t==s.pulse:
            natural=actions['silent']
            detour=1-natural
            detour_claim=Receipt(t,detour,tape[t][detour])
            for k in ARMS:
                if k not in ('fake','fake_check'):
                    actions[k]=detour
                    agents[k].physical_detour=True
            assert actions['fake']==actions['fake_check']==natural
        if tell <= t < tell+s.horizon:
            data.append({
                'dt': t-tell,
                'intent':intentions,
                'action':actions,
                'truth_vs_silent':int(intentions['truth']!=intentions['silent']),
                'route_vs_silent':int(intentions['route_only']!=intentions['silent']),
                'truth_vs_fake':int(intentions['truth']!=intentions['fake']),
                'verified_vs_retracted':int(intentions['truth_check']!=intentions['fake_check']),
                'truth_vs_replay':int(intentions['truth']!=intentions['replay']),
                'truth_vs_remember':int(intentions['truth']!=intentions['remember']),
                'truth_vs_silent_action':int(actions['truth']!=actions['silent']),
                'fakecheck_vs_silent':int(intentions['fake_check']!=intentions['silent']),
                'fakecheck_vs_fake':int(intentions['fake_check']!=intentions['fake']),
                'fakecheck_vs_silent_memory':int(agents['fake_check'].firsthand.events != agents['silent'].firsthand.events),
            })
        for k,a in agents.items():
            if t==s.pulse and k!='remember':
                # all other agents erase/omit the entire episode, including
                # any effect of sliding-window eviction
                continue
            d=actions[k]
            a.firsthand.see(V1.Event(t,d,tape[t][d]))

    assert len(data)==s.horizon
    assert not any(x['route_vs_silent'] or x['truth_vs_fake'] for x in data), \
        'Propositional-only knowledge or unverifiable identical testimony changed action unexpectedly'
    assert not any(x['verified_vs_retracted'] for x in data if x['dt'] < s.check_after)
    # Presence of external evidence belongs to world state, never inferred from
    # the report itself. Truth and fake do NOT share physical histories.
    assert agents['truth'].physical_detour and not agents['fake'].physical_detour
    assert agents['route_only'].statement is not None
    assert agents['route_only'].statement.reward is None
    assert agents['truth'].statement == agents['fake'].statement
    assert agents['truth_check'].status=='EXTERNALLY_CONFIRMED'
    assert agents['fake_check'].status=='RETRACTED_NO_SIGN'
    return {
        'seed':seed,'receipt':detour_claim,'data':data,
        'truth_silent':sum(x['truth_vs_silent'] for x in data),
        'route_silent':sum(x['route_vs_silent'] for x in data),
        'truth_fake':sum(x['truth_vs_fake'] for x in data),
        'verified_retracted':sum(x['verified_vs_retracted'] for x in data),
        'truth_replay':sum(x['truth_vs_replay'] for x in data),
        'truth_remember':sum(x['truth_vs_remember'] for x in data),
        'truth_silent_action':sum(x['truth_vs_silent_action'] for x in data),
        'post_check_diff':sum(x['verified_vs_retracted'] for x in data if x['dt']>=s.check_after),
        'corrected_vs_silent_after_check':sum(x['fakecheck_vs_silent'] for x in data if x['dt']>=s.check_after),
        'corrected_vs_silent_memory_after_check':sum(x['fakecheck_vs_silent_memory'] for x in data if x['dt']>=s.check_after),
        'corrected_vs_uncorrected_after_check':sum(x['fakecheck_vs_fake'] for x in data if x['dt']>=s.check_after),
        'first_truth_silent':next((x['dt'] for x in data if x['truth_vs_silent']),None),
        'first_post_check':next((x['dt'] for x in data if x['verified_vs_retracted']),None),
    }


def main():
    s=Setting()
    print('《路标与见证人》 | 凌翼 | afterglow-memory 第三局')
    print('一次绕路 t=80；完整擦除亲历记录；见证人 t=89 才转述，t=101 可做独立核验。')
    print('见证人有路线与奖励的合成收据；另一世界可伪造一字不差的收据。')
    print('模型对证词赋予独立权重，保留“来自他人”的来源标签，不自动产生第一人称记忆。')
    print('所有比较用未受探索指令影响的自主选择；同一世界的随机潜在结果表逐种子共用。')
    print('负对照：仅知道路线不应改变奖励策略；相同传言在没有外部核验前不可辨真假。')
    print()
    V1.baseline_check()
    print('== 负对照：即使听到同样的证词，证词权重=0 时不应改变选择 ==')
    zero = Setting(testimony_weight=0.0)
    for mode in ('STABLE', 'REVERSAL'):
        controls=[simulate(mode,seed,5,zero) for seed in range(40)]
        controls=[r for r in controls if r is not None]
        assert controls and all(r['truth_silent']==r['verified_retracted']==
                                r['corrected_vs_silent_after_check']==0 for r in controls)
        print(f'{mode} 有效种子={len(controls)}，证词导致的自主选择分歧=0 ✓')
    print()
    for mode in ('STABLE','REVERSAL'):
        for window in s.windows:
            cases=[simulate(mode,seed,window,s) for seed in range(s.seeds)]
            cases=[x for x in cases if x is not None]
            assert len(cases)>=170
            av=lambda k:mean(x[k] for x in cases)
            rate=lambda k:sum(x[k]>0 for x in cases)
            print(f'== {mode} window={window}; n={len(cases)}/{s.seeds}; weight={s.testimony_weight} ==')
            print(f'  只知道走了哪扇门 vs 沉默: {av("route_silent"):.2f}; 有差异种子 {rate("route_silent")}')
            print(f'  听到真实奖励证词 vs 沉默: {av("truth_silent"):.2f}; 有差异种子 {rate("truth_silent")}')
            print(f'  真实过去 + 真证词 vs 未发生 + 同样假证词: {av("truth_fake"):.2f}; 有差异种子 {rate("truth_fake")}')
            print(f'  独立核验真路标 vs 发现不存在的路标: {av("verified_retracted"):.2f}; '
                  f'有差异种子 {rate("verified_retracted")}; 核验后平均差异 {av("post_check_diff"):.2f}')
            print(f'  已撤回假证词 vs 从没收到证词（核验后）: {av("corrected_vs_silent_after_check"):.2f}; 有差异种子 {rate("corrected_vs_silent_after_check")}')
            print(f'  已撤回假证词仍与沉默不同的亲历记录（核验后次数）: {av("corrected_vs_silent_memory_after_check"):.2f}')
            print(f'  已撤回假证词 vs 继续相信假证词（核验后）: {av("corrected_vs_uncorrected_after_check"):.2f}')
            print(f'  真证词 vs 人为把事件插回亲历存储: {av("truth_replay"):.2f}; 有差异种子 {rate("truth_replay")}')
            print(f'  真证词 vs 从未忘记的亲历记录: {av("truth_remember"):.2f}; 有差异种子 {rate("truth_remember")}')
            print(f'  真证词 vs 沉默（执行动作差异，受共同探索影响）: {av("truth_silent_action"):.2f}')
            print()
    print('== 解释边界 ==')
    print('· 把门和奖励告诉别人，是一种有来源的新知识，不自动成为亲历记忆。')
    print('· 同样证词、同样内部状态、同样未来输入产生一样的回答：这是模型构造性质。')
    print('· 外部核验通过可区别两个世界，但只能说明报告有证据，不能恢复主观体验。')
    print('· 即便一个假证词后来被撤回，在相信它的期间已经见过的新经历也不会自动回滚。')
    print('· 路线陈述不影响策略，是因为策略只使用奖励数据；不是知识永远不能影响行动。')
    print('· 不涉及人类遗忘、真实证词、意识、身份或宇宙决定论。')
    print('不问彼岸，只问同舟。')

if __name__=='__main__':
    main()
