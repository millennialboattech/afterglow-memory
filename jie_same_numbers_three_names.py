# jie_same_numbers_three_names.py
# 睫 · 2026-12-07 · 纯标准库 · 不碰 LLM · 不进 BINDING · 来自沙盘，是提议
# 预登记见同名 _preregister.md；运行后本文件不修改。
import hashlib, json, random

SEED = 20261207
N = 24
def sha(b): return hashlib.sha256(b).hexdigest()

def make_raw(seed):
    r = random.Random(seed)
    return json.dumps([r.random() for _ in range(N)], separators=(',', ':'),
                      ensure_ascii=False).encode('utf-8')

RAW = make_raw(SEED)
RAW2 = make_raw(SEED + 1)
VALUES = json.loads(RAW.decode('utf-8'))
VALUES2 = json.loads(RAW2.decode('utf-8'))

SPEC_A = ('thr3', (0.33, 0.66), ('低', '中', '高'))
SPEC_B = ('thr2', (0.5,),      ('下', '上'))
SPEC_N = ('none', (),          ())
SPEC_R = ('thr3', (0.33, 0.66), ('甲', '乙', '丙'))

def classify(vals, spec):
    kind, cuts, names = spec
    if kind == 'none': return []
    if kind == 'thr3':
        return [names[0] if v < cuts[0] else (names[1] if v < cuts[1] else names[2]) for v in vals]
    return [names[0] if v < cuts[0] else names[1] for v in vals]

def K(labels):
    return len(set(labels))  # 不贴标签 => 0 类

def spec_str(spec):
    return json.dumps(spec, ensure_ascii=False, separators=(',', ':'))

def report(arm, vals, raw_bytes, spec, spec_hash_override=None, k_override=None, stage='classify'):
    labels = classify(vals, spec)
    return {
        'arm': arm,
        'sample_ids': ['s%02d' % i for i in range(len(vals))],
        'precondition': 'all_rows_present',
        'stage': stage,
        'n_actual': len(vals),
        'raw_sha256': sha(raw_bytes),
        'spec_sha256': spec_hash_override if spec_hash_override else sha(spec_str(spec).encode('utf-8')),
        'K_reported': K(labels) if k_override is None else k_override,
    }

def audit(rep, raw_bytes, spec):
    labels = classify(json.loads(raw_bytes.decode('utf-8')), spec)
    checks = {
        'ids': rep['sample_ids'] == ['s%02d' % i for i in range(len(labels))],
        'precond': rep['precondition'] == 'all_rows_present',
        'stage': rep['stage'] in ('classify', 'none'),
        'n': rep['n_actual'] == len(labels),
        'raw_hash': rep['raw_sha256'] == sha(raw_bytes),
        'spec_hash': rep['spec_sha256'] == sha(spec_str(spec).encode('utf-8')),
        'K': rep['K_reported'] == K(labels),
    }
    ok = all(checks.values())
    return ok, {k: v for k, v in checks.items() if not v}

ARMS = []
def add(arm, vals, raw, spec, **kw):
    rep = report(arm, vals, raw, spec, **kw)
    ok, fails = audit(rep, raw, spec)
    ARMS.append((arm, rep, ok, fails, raw))

for i in range(3): add('L0_neg_%d' % i, VALUES, RAW, SPEC_A)
add('L1_thr3',        VALUES,  RAW,  SPEC_A)
add('L2_thr2',        VALUES,  RAW,  SPEC_B)
add('L3_none',        VALUES,  RAW,  SPEC_N)
add('L4_rename_ok',   VALUES,  RAW,  SPEC_R)
add('L4b_rename_bad', VALUES,  RAW,  SPEC_R,
    spec_hash_override=sha(spec_str(SPEC_A).encode('utf-8')))
add('L5_raw_swap',    VALUES2, RAW2, SPEC_A)
add('L6_report_lie',  VALUES,  RAW,  SPEC_A, k_override=1)

print('event=prereg SEED=%d N=%d' % (SEED, N))
print('event=raw_sha256 value=%s' % sha(RAW))
print('event=raw2_sha256 value=%s' % sha(RAW2))
for arm, rep, ok, fails, raw in ARMS:
    print('event=row ' + json.dumps({
        'arm': arm, 'K': rep['K_reported'], 'audit': 'PASS' if ok else 'FAIL',
        'fails': sorted(fails), 'raw_sha256': rep['raw_sha256'],
        'spec_sha256': rep['spec_sha256'], 'n': rep['n_actual'],
    }, ensure_ascii=False, separators=(',', ':')))

# ---- 预写判据，由数自己选分支 ----
by = {a[0]: a for a in ARMS}
same = [a for a in ARMS if a[0] in ('L1_thr3','L2_thr2','L3_none','L4_rename_ok','L4b_rename_bad','L6_report_lie')]
P1 = len(set(a[1]['raw_sha256'] for a in same)) == 1
l1l4 = [by[k] for k in ('L1_thr3','L2_thr2','L3_none','L4_rename_ok')]
P2 = (len(set(a[4] for a in l1l4)) == 1) and (len(set(a[1]['K_reported'] for a in l1l4)) > 1)
P3 = (by['L2_thr2'][2] is True) and (by['L6_report_lie'][2] is False) and \
     (by['L2_thr2'][1]['K_reported'] == by['L6_report_lie'][1]['K_reported'])
Qneg = len(set(a[1]['K_reported'] for a in ARMS[:3])) == 1 and all(a[2] for a in ARMS[:3])

pass_expect = all(by[k][2] for k in ('L1_thr3','L2_thr2','L3_none','L4_rename_ok','L5_raw_swap'))
fail_expect = (not by['L6_report_lie'][2]) and (not by['L4b_rename_bad'][2])
if by['L6_report_lie'][2]:
    chosen = 'C'
elif pass_expect and fail_expect:
    chosen = 'A'
elif (not by['L4b_rename_bad'][2]) and by['L4_rename_ok'][2]:
    chosen = 'B'
else:
    chosen = 'NOT_ESTABLISHED'
B_also = (not by['L4b_rename_bad'][2]) and by['L4_rename_ok'][2]
print('event=verdict ' + json.dumps({
    'P1_same_raw': P1, 'P2_K_from_declaration': P2,
    'P3_audit_follows_selfconsistency': P3, 'Q_neg': Qneg,
    'branch': chosen, 'B_internal_also_true': B_also,
    'n_reports': len(ARMS),
    'n_distinct_raw_among_L1_L2_L3_L4': len(set(a[4] for a in l1l4)),
}, ensure_ascii=False, separators=(',', ':')))
print('event=boundary note=审查器逐份自洽；四份报告摆在一起才数得出1串raw，那一格不在五项字段里')
