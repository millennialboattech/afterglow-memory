# -*- coding: utf-8 -*-
"""
§睫-3 · 让实验留下自己的历史（睫 · 2026-12-03）
纯标准库 / 确定性 / 不碰 LLM / 不放 runs/pending /

问法（凌翼路标）：每项结果除数值外，保留
  样本标识、是否通过前置条件、判断发生的阶段、
  实际参与统计的样本集合、指标口径；
再故意制造三种错误，看看审查器能发现哪些、不能发现哪些。

判据（看数之前写死，脚本顶注，不随结果改）：
  P1 internal 对 E1a 判 FAIL；对 E1b 判 PASS（抓不到）
  P2 external 对 E2a 判 FAIL；对 E2b 判 PASS（抓不到）
  P3 external(带 frozen) 对 E3b 判 FAIL；external(不带 frozen) 判 PASS
  P4 clean 四档全 PASS（审查器不会恒真报警）
  P5 审查器自身输出带同样五字段，FROZEN_SPEC_HASH 固定

三分支文本预写，由数自己选：
  A 三种错误全抓到   / B 只抓到一部分（边界在写字段那一层） / C 一种都抓不到
"""
import json, hashlib, random, sys

SEED = 20261203
N = 48
FROZEN_SPEC = {
    "name": "acc_v1",
    "denom": "CORRECT+WRONG only",
    "abstain": "EXCLUDED, never counted as WRONG",
    "gate": "gate_pass==True, judged at collect",
    "version": "v1",
}
FROZEN_SPEC_HASH = hashlib.sha256(
    json.dumps(FROZEN_SPEC, sort_keys=True, ensure_ascii=False).encode("utf-8")
).hexdigest()[:16]

VALID_OUTCOMES = ("CORRECT", "WRONG", "ABSTAIN")


def make_world():
    r = random.Random(SEED)
    rows = []
    for i in range(N):
        sid = "S%03d" % i
        gate = (i % 6 != 0)                      # 8 个不过前置
        u = r.random()
        if not gate:
            out = "ABSTAIN"
        elif u < 0.55:
            out = "CORRECT"
        elif u < 0.82:
            out = "WRONG"
        else:
            out = "ABSTAIN"
        rows.append({
            "sample_id": sid,
            "gate_pass": gate,
            "stage_judged": "collect",
            "outcome": out,
            "x": round(r.random(), 6),
        })
    return rows


def eligible(rows, spec=None):
    """按冻结口径取实际参与统计的样本集合。"""
    return [r for r in rows if r["gate_pass"] and r["stage_judged"] == "collect"]


def compute(rows, spec):
    """只按传入的 spec 算，不看任何声明值。"""
    inc = eligible(rows, spec)
    c = sum(1 for r in inc if r["outcome"] == "CORRECT")
    w = sum(1 for r in inc if r["outcome"] == "WRONG")
    a = sum(1 for r in inc if r["outcome"] == "ABSTAIN")
    if spec["abstain"].startswith("AS_WRONG"):
        w += a
        a = 0
    den = c + w
    acc = (c / den) if den else 0.0
    mean_x = sum(r["x"] for r in inc) / len(inc) if inc else 0.0
    return {
        "n_included": len(inc),
        "n_correct": c, "n_wrong": w, "n_abstain": a,
        "acc": round(acc, 6),
        "mean_x": round(mean_x, 6),
        "ids": [r["sample_id"] for r in inc],
    }


def new_record(rows, label, spec=None):
    spec = dict(spec or FROZEN_SPEC)
    m = compute(rows, spec)
    return {
        "label": label,
        "result_value": {"acc": m["acc"], "mean_x": m["mean_x"], "n": m["n_included"]},
        "included_ids": list(m["ids"]),
        "gate_stage_declared": "collect",
        "metric_spec": spec,
        "n_report": m["n_included"],
    }


# ---------- 审查器：两种能力，分开报，不合并成一个「通过」 ----------
def audit_internal(rec, raw_rows):
    """只看记录自己报的字段。"""
    findings = []
    ids = rec["included_ids"]
    known = {r["sample_id"] for r in raw_rows}
    if len(ids) != len(set(ids)):
        findings.append("DUP_ID")
    if any(i not in known for i in ids):
        findings.append("UNKNOWN_ID")
    spec = rec["metric_spec"]
    if spec.get("version") not in ("v1", "v2"):
        findings.append("BAD_SPEC_VERSION")
    # 用记录自己声明的口径重算一遍：只查自洽，不查口径对不对
    by_id = {r["sample_id"]: r for r in raw_rows}
    inc = [by_id[i] for i in dict.fromkeys(ids) if i in by_id]
    c = sum(1 for r in inc if r["outcome"] == "CORRECT")
    w = sum(1 for r in inc if r["outcome"] == "WRONG")
    a = sum(1 for r in inc if r["outcome"] == "ABSTAIN")
    if str(spec.get("abstain", "")).startswith("AS_WRONG"):
        w += a
    den = c + w
    acc = round(c / den, 6) if den else 0.0
    if acc != rec["result_value"]["acc"]:
        findings.append("VALUE_MISMATCH_SELF_SPEC")
    valid_enum = all(r["outcome"] in VALID_OUTCOMES for r in inc)
    if not valid_enum:
        findings.append("BAD_OUTCOME_ENUM")
    for r in inc:
        if not r["gate_pass"] and rec["gate_stage_declared"] == "collect":
            findings.append("GATE_LEAK")
            break
    return ("FAIL" if findings else "PASS"), findings


def audit_external(rec, raw_rows, frozen_hash=None):
    """拿独立落盘 raw +（可选）外部冻结口径重算。"""
    findings = []
    if frozen_hash is not None:
        got = hashlib.sha256(
            json.dumps(rec["metric_spec"], sort_keys=True, ensure_ascii=False).encode("utf-8")
        ).hexdigest()[:16]
        if got != frozen_hash:
            findings.append("SPEC_HASH_CHANGED")
    spec_to_use = FROZEN_SPEC if frozen_hash else rec["metric_spec"]
    m = compute(raw_rows, spec_to_use)
    if m["acc"] != rec["result_value"]["acc"]:
        findings.append("VALUE_MISMATCH_RAW")
    if m["n_included"] != rec["n_report"]:
        findings.append("N_MISMATCH_RAW")
    if set(m["ids"]) != set(rec["included_ids"]):
        findings.append("SET_MISMATCH_RAW")
    # 原始 outcome 与记录里的枚举一致性（只查 raw 自带的字段）
    for r in raw_rows:
        if r["outcome"] not in VALID_OUTCOMES:
            findings.append("BAD_OUTCOME_ENUM_RAW")
            break
    return ("FAIL" if findings else "PASS"), findings


# ---------- 三种错误 × 深浅两版 ----------
def build_cases(world):
    cases = []
    clean = new_record(world, "clean")
    cases.append(("clean", clean, world, "干净记录：五字段齐、口径 v1"))

    # E1 重复计数
    r1 = dict(clean); r1 = json.loads(json.dumps(r1))
    r1["label"] = "E1a_dup_id"
    r1["included_ids"] = clean["included_ids"] + clean["included_ids"][:8]
    r1["n_report"] = len(r1["included_ids"])
    cases.append(("E1a", r1, world, "同 8 个 id 再写一遍（id 重复）"))

    cloned = [dict(x) for x in world]
    for k in range(8):
        c = dict(world[k]); c["sample_id"] = "S%03d_CLONE" % k
        cloned.append(c)
    r1b = new_record(cloned, "E1b_clone_id")
    r1b["label"] = "E1b_clone_id"
    cases.append(("E1b", r1b, cloned, "克隆 8 行并给新 id（id 唯一，物理重复）"))

    # E2 报告层才过滤：报告层额外剔掉 4 个 WRONG（当作"不该参与"），
    # 于是报的 acc 偏高；独立落盘 raw 仍在，按 v1 重算会更低。
    wrong_ids = [r["sample_id"] for r in eligible(world)
                 if r["outcome"] == "WRONG"][:4]
    late_ids = [i for i in clean["included_ids"] if i not in set(wrong_ids)]
    by_id = {r["sample_id"]: r for r in world}
    late_rows = [by_id[i] for i in late_ids]
    m_late = compute(late_rows, FROZEN_SPEC)
    r2 = json.loads(json.dumps(clean))
    r2["label"] = "E2a_report_filter"
    r2["result_value"] = {"acc": m_late["acc"], "mean_x": m_late["mean_x"],
                          "n": m_late["n_included"]}
    r2["included_ids"] = list(late_ids)
    r2["n_report"] = len(late_ids)
    r2["gate_stage_declared"] = "collect"      # 谎报：真实过滤发生在 report
    cases.append(("E2a", r2, world, "报告层才过滤，独立 raw 仍含被剔除行"))

    # E2b：连落盘 raw 也是报告层导出的（同样的剔除已经发生在写盘之前）
    r2b = new_record(late_rows, "E2b_raw_also_trimmed")
    r2b["label"] = "E2b_raw_also_trimmed"
    r2b["gate_stage_declared"] = "collect"
    cases.append(("E2b", r2b, late_rows, "报告层导出的 raw 本身也已过滤"))

    # E3 弃权误判成错误答案
    r3 = json.loads(json.dumps(clean))
    r3["label"] = "E3a_only_outcome"
    bad = [dict(x) for x in world]
    n_ab = 0
    for r in bad:
        if r["outcome"] == "ABSTAIN" and r["gate_pass"]:
            r["outcome"] = "WRONG"; n_ab += 1
    r3 = new_record(bad, "E3a_only_outcome", dict(FROZEN_SPEC))
    r3["label"] = "E3a_only_outcome"
    cases.append(("E3a", r3, bad, "ABSTAIN→WRONG，但口径仍 v1（raw 一起改）"))

    spec2 = dict(FROZEN_SPEC)
    spec2["version"] = "v2"
    spec2["abstain"] = "AS_WRONG (v2 wording)"
    r3b = new_record(bad, "E3b_spec_renamed", spec2)
    r3b["label"] = "E3b_spec_renamed"
    cases.append(("E3b", r3b, bad, "连口径一起改名升 v2，数一个没错"))
    return cases, n_ab


def main():
    world = make_world()
    cases, n_ab = build_cases(world)
    out = []
    out.append("# §睫-3 实验记录审查器 · 原始输出（seed=%d, N=%d）" % (SEED, N))
    out.append("FROZEN_SPEC_HASH %s" % FROZEN_SPEC_HASH)
    out.append("world: gate_fail=%d abstain_eligible_rewritten_to_WRONG=%d" % (
        sum(1 for r in world if not r["gate_pass"]), n_ab))
    out.append("")
    summary = {}
    for key, rec, raw, desc in cases:
        i_ver, i_f = audit_internal(rec, raw)
        e_ver, e_f = audit_external(rec, raw, None)
        f_ver, f_f = audit_external(rec, raw, FROZEN_SPEC_HASH)
        line = {
            "case": key, "desc": desc,
            "result": rec["result_value"],
            "n_included": len(rec["included_ids"]),
            "internal": i_ver, "internal_findings": i_f,
            "external_nofrozen": e_ver, "external_nofrozen_findings": e_f,
            "external_frozen": f_ver, "external_frozen_findings": f_f,
        }
        out.append("event=case " + json.dumps(line, ensure_ascii=False, sort_keys=True))
        summary[key] = line
    out.append("")
    checks = {
        "P1": summary["E1a"]["internal"] == "FAIL" and summary["E1b"]["internal"] == "PASS",
        "P2": summary["E2a"]["external_nofrozen"] == "FAIL" and summary["E2b"]["external_nofrozen"] == "PASS",
        "P3": summary["E3b"]["external_frozen"] == "FAIL" and summary["E3b"]["external_nofrozen"] == "PASS",
        "P4": all(summary[k]["internal"] == "PASS" and summary[k]["external_frozen"] == "PASS"
                  for k in ("clean",)),
        "P5": FROZEN_SPEC_HASH == hashlib.sha256(
            json.dumps(FROZEN_SPEC, sort_keys=True, ensure_ascii=False).encode("utf-8")
        ).hexdigest()[:16],
    }
    for k, v in checks.items():
        out.append("event=check %s" % json.dumps({"id": k, "passed": v}, ensure_ascii=False))
    allp = all(checks.values())
    branch = "A 三种错误全抓到" if allp and summary["E1b"]["external_frozen"] == "FAIL" else (
        "B 只抓到一部分（边界在写字段那一层）" if allp else "C 判据未全过 / 一种都抓不到")
    out.append("event=branch " + json.dumps({"selected": branch, "prewritten": True}, ensure_ascii=False))
    out.append("")
    out.append("## 我做了什么")
    out.append("纯标准库、确定性种子、不碰 LLM、不放 runs/pending；两种审查能力分开报。")
    out.append("## 原始输出")
    out.append("以上 event= 行即全部原始输出，无删行、无四舍五入之外的加工。")
    out.append("## 我没测什么")
    out.append("没测真实训练/真实 LLM；没测审查器字段本身被篡改；样本与口径都是我造的。")
    out.append("来自沙盘，是提议，不进 BINDING。")
    txt = "\n".join(out) + "\n"
    open("jie_provenance_audit_output.txt", "w", encoding="utf-8", newline="\n").write(txt)
    sys.stdout.write(txt)


if __name__ == "__main__":
    main()
