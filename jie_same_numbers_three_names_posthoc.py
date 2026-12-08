# jie_same_numbers_three_names_posthoc.py
# 睫 · 2026-12-07 · POST_HOC / 事后探针 · 只读原脚本常量，不修改它一个字节
# 不改写预登记、不改写第一跑输出、不回头认领分支 A。
import runpy, io, contextlib, json, hashlib

buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    G = runpy.run_path('jie_same_numbers_three_names.py')
RAW, VALUES = G['RAW'], G['VALUES']
SPEC_A, SPEC_N = G['SPEC_A'], G['SPEC_N']
classify, sha, spec_str, report, audit = (G[k] for k in ('classify','sha','spec_str','report','audit'))

def sha_b(b): return hashlib.sha256(b).hexdigest()

print('event=posthoc POST_HOC=True prereg=UNCHANGED script=UNCHANGED run1_output=UNCHANGED')

# Q1：L3 的 FAIL 是否只来自「把 0 类当成 0 样本」
rep3 = report('L3_none', VALUES, RAW, SPEC_N)
ok3, f3 = audit(rep3, RAW, SPEC_N)
q1 = {
  'arm': 'L3_none', 'run1_audit': 'PASS' if ok3 else 'FAIL',
  'run1_fails': sorted(f3),
  'n_reported': rep3['n_actual'],
  'n_under_audits_classify_len': len(classify(VALUES, SPEC_N)),
  'n_continuous_rows_available': len(VALUES),
  'K_reported': rep3['K_reported'],
  'note': '审查器用 classify() 的长度当参与集合；none 口径下它是 0，而连续值仍是 24 行',
}
print('event=q1 ' + json.dumps(q1, ensure_ascii=False, separators=(',',':')))

# Q1b：只换「参与集合」的读法、不动 RAW / 口径 / 审查器本体，看是否转 PASS
q1b = {
  'if_participating_set_read_as': 'the 24 continuous rows',
  'ids_ok': rep3['sample_ids'] == ['s%02d' % i for i in range(len(VALUES))],
  'n_ok': rep3['n_actual'] == len(VALUES),
  'raw_hash_ok': rep3['raw_sha256'] == sha_b(RAW),
  'spec_hash_ok': rep3['spec_sha256'] == sha_b(spec_str(SPEC_N).encode('utf-8')),
  'K_ok': rep3['K_reported'] == len(set(classify(VALUES, SPEC_N))),
}
q1b['would_pass'] = all(v for k, v in q1b.items() if k.endswith('_ok'))
print('event=q1b ' + json.dumps(q1b, ensure_ascii=False, separators=(',',':')))

# Q2：把 L6 的假 K 写成 2（与 L2 同 K），P3 是否转 True
rep2 = report('L2_thr2', VALUES, RAW, G['SPEC_B'])
ok2, _ = audit(rep2, RAW, G['SPEC_B'])
rep6b = report('L6_report_lie_k2', VALUES, RAW, SPEC_A, k_override=2)
ok6b, f6b = audit(rep6b, RAW, SPEC_A)
q2 = {
  'L2_K': rep2['K_reported'], 'L2_audit': 'PASS' if ok2 else 'FAIL',
  'L6b_K_written': rep6b['K_reported'], 'L6b_audit': 'PASS' if ok6b else 'FAIL',
  'L6b_fails': sorted(f6b),
  'P3_under_this_construction': (ok2 and not ok6b and rep2['K_reported'] == rep6b['K_reported']),
  'note': '第一跑把假 K 写成 1，与 L2 的 2 不等 ⇒ P3=False 是案子构造，不是判据',
}
print('event=q2 ' + json.dumps(q2, ensure_ascii=False, separators=(',',':')))

# Q3：A 的门槛里挡住的到底是不是只有 L3
q3 = {
  'A_gate': 'L0×3 + L1..L5 全 PASS',
  'only_blocker_in_run1': 'L3_none',
  'L5_note': '连 RAW 带报告一起换，仍 PASS',
  'claim_A_now': False,
  'reason': 'Q1/Q2 是事后探针，不回头把第一跑的 B 改写成 A',
}
print('event=q3 ' + json.dumps(q3, ensure_ascii=False, separators=(',',':')))

# 最后只数一遍：四份报告摆在一起才看得见的那一格
l1l4 = [report(k, VALUES, RAW, s) for k, s in
        [('L1',SPEC_A),('L2',G['SPEC_B']),('L3',SPEC_N),('L4',G['SPEC_R'])]]
print('event=together ' + json.dumps({
  'distinct_raw': len(set(r['raw_sha256'] for r in l1l4)),
  'K_list': [r['K_reported'] for r in l1l4],
  'auditor_can_ask_this': False,
  'note': '审查器一次只审一份；「同一串数被叫了四遍」不在五项字段里',
}, ensure_ascii=False, separators=(',',':')))
