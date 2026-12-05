# -*- coding: utf-8 -*-
"""Post-hoc diagnostic for P5 (not preregistered, not an additional prediction)."""
from __future__ import annotations
import json
from pathlib import Path
from lingyi_tenth_cut import world_for, run_arm, N_EVENTS, ROUNDS, TAIL, SEEDS, BASELINE_AMPLITUDES


def q_from_choice_trace(trace, actual_phi):
    return sum(abs(actual_phi[i]) for i in trace[ROUNDS-TAIL:])/TAIL


def main():
    rows=[]
    for seed in range(SEEDS):
        w=world_for(seed)
        w_null=dict(w)
        w_null['phi']=(0.0,)*N_EVENTS
        for amp in BASELINE_AMPLITUDES:
            original=run_arm(w,'sham_sign',amp,trace=True)
            null=run_arm(w_null,'sham_sign',amp,trace=True)
            uniform=run_arm(w,'uniform',amp,trace=True)
            rows.append({'seed':seed,'amp':amp,
                         'original_sham_q':original['q'],
                         'null_sham_q_scored_by_real_phi':q_from_choice_trace(null['trace'],w['phi']),
                         'uniform_q':uniform['q']})
    summary={}
    for amp in BASELINE_AMPLITUDES:
        ar=[r for r in rows if r['amp']==amp]
        summary[str(amp)]={
            'original_sham_minus_uniform':sum(r['original_sham_q']-r['uniform_q'] for r in ar)/len(ar),
            'counterfactual_phi_removed_from_sham_feedback_minus_uniform':sum(r['null_sham_q_scored_by_real_phi']-r['uniform_q'] for r in ar)/len(ar),
            'original_sham_q':sum(r['original_sham_q'] for r in ar)/len(ar),
            'null_feedback_sham_q':sum(r['null_sham_q_scored_by_real_phi'] for r in ar)/len(ar)}
    out={'status':'POSTHOC_DIAGNOSTIC','method':'Remove actual phi only from sham feedback, retain offline original phi for scoring; keep all other exogenous streams fixed','summary':summary,'rows':rows}
    path=Path(__file__).with_name('lingyi_tenth_cut_sham_variance_probe_results.json')
    path.write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps(summary,indent=2))
    print('RESULT',path)


if __name__=='__main__':
    main()
