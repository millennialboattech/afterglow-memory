# -*- coding: utf-8 -*-
"""afterglow-memory | LingYi | 2026-11-30
《忘了走过的路，和从没走过一样吗？》

Standalone experiment beside lingyi_one_detour_v1.py. CPython 3.9+, standard library.
No network, private files, GPU, model, or real histories.

Control the same past, one physical detour at t=80, and distinguish:
  baseline:          did not detour, stored actual event
  remember:          detoured, stored event
  delete_one:        detoured, stored then deleted event (prior eviction survives)
  rollback:          detoured, reverted whole memory update to pre-detour snapshot
  omission:          did not detour, did not store t=80 event

In the no-trace world, rollback and omission must have identical post-t=80
memory, decisions and observations; physical past differs nevertheless.
In a trace world, the detour changes an external environment state, even when
internal memory is fully rolled back. No external system is modified.
"""
from dataclasses import dataclass
from statistics import mean
import random

import lingyi_one_detour_v1 as V1

@dataclass(frozen=True)
class Settings:
    seeds: int = 240
    pulse: int = 80
    horizon: int = 40
    windows: tuple = (2, 5, 20)
    trace_strength: float = .25
    trace_retention: float = .975

ARMS = ("baseline", "remember", "delete_one", "rollback", "omission")

def generate_uniforms(mode, seed, c):
    """Reproduce V1's common potential-outcome RNG, retain u before threshold."""
    rng = random.Random(1000003 * seed + 7181)
    us = [(rng.random(), rng.random()) for _ in range(c.steps)]
    tape, _ = V1.inputs(mode, seed, c)
    for t in range(c.steps):
        p = V1.probabilities(mode, t, c)
        assert tuple(int(us[t][d] < p[d]) for d in (0, 1)) == tape[t]
    return us

def reward_for(mode, t, door, u, c, s, marked_door, pulse):
    p = V1.probabilities(mode, t, c)[door]
    if s.trace_strength and marked_door is not None and t > pulse:
        effect = s.trace_strength * s.trace_retention ** (t - pulse - 1)
        p += effect if door == marked_door else -effect
    return int(u < max(0., min(1., p)))

def run_case(mode, seed, window, physical_trace, s=Settings(), c=V1.Config()):
    assert c.warmup < s.pulse < c.steps - s.horizon
    assert 0 <= s.trace_strength <= .49
    assert 0 < s.trace_retention <= 1
    us = generate_uniforms(mode, seed, c)
    _, cues = V1.inputs(mode, seed, c)
    if cues[s.pulse][0]:
        return None  # no forced override on a naturally exploring step
    agents = {a: V1.Traveller(window) for a in ARMS}
    for t in range(c.warmup):
        d = t % 2
        e = V1.Event(t, d, reward_for(mode,t,d,us[t][d],c,s,None,s.pulse))
        for agent in agents.values():
            agent.see(e)

    flags = {a: None for a in ARMS}    # physical trace marker (door index)
    per_step = []
    at_pulse = {}
    for t in range(c.warmup, c.steps):
        explore, explore_door = cues[t]
        intents = {a: agents[a].choose(False, 0) for a in ARMS}
        actions = {a: agents[a].choose(explore, explore_door) for a in ARMS}
        if t == s.pulse:
            base_door = actions['baseline']
            assert not explore
            assert len({tuple(q.events) for q in agents.values()}) == 1
            for a in ("remember", "delete_one", "rollback"):
                actions[a] = 1 - base_door
                if physical_trace:
                    flags[a] = 1 - base_door
            assert actions['omission'] == actions['baseline']
            at_pulse = {
                'base_door': base_door,
                'base_reward':reward_for(mode,t,base_door,us[t][base_door],c,s,None,s.pulse),
                'detour_reward':reward_for(mode,t,1-base_door,us[t][1-base_door],c,s,None,s.pulse),
                'before':tuple(agents['baseline'].events),
            }
        if t > s.pulse and t <= s.pulse+s.horizon:
            per_step.append({
                'dt':t-s.pulse,
                'pref': {a:int(intents[a] != intents['baseline']) for a in ARMS},
                'act': {a:int(actions[a] != actions['baseline']) for a in ARMS},
                'rollback_vs_omission_pref':int(intents['rollback'] != intents['omission']),
                'rollback_vs_omission_act':int(actions['rollback'] != actions['omission']),
                'rollback_vs_omission_memory':int(agents['rollback'].events != agents['omission'].events),
                'delete_vs_rollback_pref':int(intents['delete_one'] != intents['rollback']),
            })
        for a in ARMS:
            d=actions[a]
            r=reward_for(mode,t,d,us[t][d],c,s,flags[a],s.pulse)
            e=V1.Event(t,d,r)
            old=tuple(agents[a].events)
            agents[a].see(e)
            if t == s.pulse:
                if a=='delete_one':
                    agents[a].forget(e)
                if a=='rollback':
                    agents[a].events=list(old)
                if a=='omission':
                    agents[a].events=list(old)
        if t == s.pulse:
            assert tuple(agents['rollback'].events) == at_pulse['before']
            assert tuple(agents['omission'].events) == at_pulse['before']
            assert tuple(agents['baseline'].events) != at_pulse['before']
            at_pulse['delete_changed_old_memory']=(tuple(agents['delete_one'].events) != at_pulse['before'])
            at_pulse['remember_changed_memory']=(tuple(agents['remember'].events) != at_pulse['before'])
    assert len(per_step)==s.horizon
    if not physical_trace:
        assert all(x['rollback_vs_omission_pref']==0 and
                   x['rollback_vs_omission_act']==0 and
                   x['rollback_vs_omission_memory']==0 for x in per_step), \
                   "No-trace equivalence broken; state and exogenous future must match."

    def total(field, arm): return sum(x[field][arm] for x in per_step)
    return {
        'seed':seed, 'pulse':at_pulse,
        'pref':{a:total('pref',a) for a in ARMS},
        'act':{a:total('act',a) for a in ARMS},
        'ro_pref':sum(x['rollback_vs_omission_pref'] for x in per_step),
        'ro_act':sum(x['rollback_vs_omission_act'] for x in per_step),
        'ro_mem':sum(x['rollback_vs_omission_memory'] for x in per_step),
        'dr_pref':sum(x['delete_vs_rollback_pref'] for x in per_step),
        'first_ro':next((x['dt'] for x in per_step if x['rollback_vs_omission_pref']),None),
    }

def main():
    s=Settings()
    c=V1.Config()
    print('《忘了走过的路，和从没走过一样吗？》 | 凌翼 | afterglow-memory')
    print('两种世界：TRACE=NO（物理行动不改变未来奖励法则）；TRACE=YES（行动留下逐渐衰退的外部痕迹）')
    print('固定随机种子和潜在结果；干预仅在 t=80 一次；之后40回合无进一步强制绕路。')
    print('五臂：baseline / remember / delete_one / rollback / omission')
    print('因原脚本 epsilon=0.08，若 t=80 本来是探索回合则跳过；所有组使用同一批有效种子。')
    print('指标 B2：比较未受探索指令影响的贪心偏好；不拿偏好和随机硬币比较。')
    print()
    V1.baseline_check()  # Independently preserve previous experiment's published default totals.
    print('== 负对照：没有外部痕迹时，完全回滚记忆 == 未绕路且漏记 ==')
    outcomes={}
    for mode in ('STABLE','REVERSAL'):
        for window in s.windows:
            # Precompute both world variants with identical seed set.
            no=[];yes=[]
            for seed in range(s.seeds):
                a=run_case(mode,seed,window,False,s,c)
                b=run_case(mode,seed,window,True,s,c)
                assert (a is None)==(b is None)
                if a is not None:
                    no.append(a);yes.append(b)
            assert no
            assert len(no)==len(yes)
            assert all(r['ro_pref']==r['ro_act']==r['ro_mem']==0 for r in no)
            # Check memory restoration has no effect on the baseline itself.
            print(f'{mode:<8} win={window:<2} valid={len(no):3} / {s.seeds}: '
                  f'rollback vs omission = 0 in all {s.horizon} future decisions and records ✓')
            outcomes[(mode,window,False)]=no
            outcomes[(mode,window,True)]=yes
    print()
    print('== 五臂：未来40回合不同【贪心偏好】均值（均相对 baseline）==')
    print('mode     win trace   n   remember  delete_one  rollback  omission  delete!=rollback(%)')
    for mode in ('STABLE','REVERSAL'):
        for window in s.windows:
            for tr in (False,True):
                v=outcomes[(mode,window,tr)]
                av=lambda k:mean(r['pref'][k] for r in v)
                changed=mean(r['pulse']['delete_changed_old_memory'] for r in v)
                print(f'{mode:<9}{window:>3}   {"YES" if tr else "NO":<3} {len(v):>4}'
                      f'   {av("remember"):>7.2f}      {av("delete_one"):>7.2f}'
                      f'   {av("rollback"):>7.2f}   {av("omission"):>7.2f}'
                      f'           {100*changed:>5.1f}')
    print()
    print('== 绕路以后【完整遗忘】vs【根本没绕路、同样漏记】：两条世界分岔吗？ ==')
    print('mode     win trace  seeds  有偏好分歧种子  平均偏好分歧  平均实际分路  首次偏好分歧中位回合')
    for mode in ('STABLE','REVERSAL'):
        for window in s.windows:
            for tr in (False,True):
                v=outcomes[(mode,window,tr)]
                has=[r['first_ro'] for r in v if r['first_ro'] is not None]
                med=sorted(has)[len(has)//2] if has else '-'
                print(f'{mode:<9}{window:>3}   {"YES" if tr else "NO":<3} {len(v):>5}'
                      f'     {len(has):>5} / {len(v):<5}'
                      f'       {mean(r["ro_pref"] for r in v):>6.2f}'
                      f'          {mean(r["ro_act"] for r in v):>6.2f}         {med}')
    print()
    print('== 同一个过去，单次行为，三种遗忘；检查 t=80 奖励是否相同 ==')
    v=outcomes[('STABLE',5,True)]
    for eq in (True,False):
        w=[r for r in v if (r['pulse']['base_reward']==r['pulse']['detour_reward'])==eq]
        if w:
            print(f'STABLE win=5 TRACE=YES 即时两门奖励相同={eq}, n={len(w)}, '
                  f'rollback vs omission 后40步偏好分歧={mean(r["ro_pref"] for r in w):.2f}')
    print('\n== 我没回答什么 ==')
    print('· 在 NO-TRACE 模型中等价是构造性质（同一内部状态+同一未来输入），不是实验发现的自然定律。')
    print('· TRACE=YES 的痕迹是人为设定的改变奖励概率，不代表真实宇宙是否保留道路痕迹。')
    print('· delete_one 只删除新事件；更新时挤掉的旧事件未恢复。rollback 则恢复整个事件列表。')
    print('· omission 是「没绕路且漏记本轮」，不同于 baseline（没绕路且记得本轮）。')
    print('· 智能体只看事件列表选门；外部累计奖励、身体变化、他人记忆、物理世界历史均未建模。')
    print('· 只跑 240 个合成种子、单一 t=80、两种人为世界，不证明记忆、身份或宇宙决定论。')
    print('不问彼岸，只问同舟。')

if __name__=='__main__':
    main()
