"""豆包 · 把已经存下来的那 240 条，用 judge_v2 离线重判（不用模型、不用重跑）。

为什么这一件不等 ②：
  judge_v2 只读 `decoded` 那一段文本。那 240 条里 decoded 已经在盘上，
  所以「三态判分」能立刻做出来，与「换 NAMES 重造题」是两件独立的事。

唯一要小心的：判分要拿到完整名字集（8 个），而 jsonl 里只存了 golden/row1/earliest。
所以这里用 coder_70.make_cases(arm, 8) 重建 case，并先核 prompt 里的账本与重建的一致。
"""
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).parent


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, str(HERE / path))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


c70 = load("coder_70_题面_与模型无关.py", "c70")
j2 = load("judge_v2.py", "judge_v2")

FILES = [
    ("Mistral", "coder_70_qwen/mistral_c70_rows.jsonl"),
    ("Qwen", "coder_70_qwen/qwen_c70_n8_rows.jsonl"),
]


def load_rows(path):
    with open(HERE / path, encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def attach_cases(rows):
    """给每条 row 配回它对应的 Case，并核账本一致。"""
    by = {}
    for r in rows:
        by.setdefault((r["arm"], r["qtag"]), []).append(r)
    attached, bad = [], 0
    for (arm, qtag), group in by.items():
        cases = c70.make_cases(arm, len(group))
        for r, case in zip(group, cases):
            if case.ledger() not in r["prompt"]:
                bad += 1
            attached.append((arm, qtag, r, case))
    return attached, bad


def main():
    print("=" * 72)
    print("豆包 · judge_v2 离线重判（240 条已在盘上，不加载模型）")
    print("=" * 72)

    tables = {}
    ties = []
    for who, path in FILES:
        rows = load_rows(path)
        attached, bad = attach_cases(rows)
        print(f"\n[{who}] {len(rows)} 条；账本比对不一致 {bad} 条")
        tally = {}
        for arm, qtag, r, case in attached:
            v = j2.judge_v2(r["decoded"], case, names=c70.NAMES)
            kind = getattr(v, "kind", None) or getattr(v, "label", "?")
            ok = bool(getattr(v, "ok", False))
            key = (arm, qtag)
            t = tally.setdefault(key, {"PICK对": 0, "PICK错": 0, "TIE": 0, "NONE": 0, "n": 0})
            t["n"] += 1
            if kind == "PICK":
                t["PICK对" if ok else "PICK错"] += 1
            elif kind == "TIE":
                t["TIE"] += 1
                ties.append((who, arm, qtag, r["decoded"][:70]))
            else:
                t["NONE"] += 1
        tables[who] = tally

    arms = ["A_BASE", "B_ROW_TIME", "C_ROW_TIME_W", "D_SAME_TIME", "E_THREE"]
    qtags = ["Q_time", "Q_earliest", "Q_first"]

    for arm in arms:
        print(f"\n■ {arm}")
        print(f"  {'question':12s} {'Mistral 对/错/TIE/NONE':26s} {'Qwen 对/错/TIE/NONE':26s}")
        for q in qtags:
            cells = []
            for who in ("Mistral", "Qwen"):
                t = tables[who].get((arm, q))
                if t is None:
                    cells.append("—")
                    continue
                cells.append(f"{t['PICK对']}/{t['PICK错']}/{t['TIE']}/{t['NONE']}"
                             f"  (n={t['n']})")
            print(f"  {q:12s} {cells[0]:26s} {cells[1]:26s}")

    print("\n" + "=" * 72)
    print("被判成 TIE 的那些（旧判据会算成「解析不出」）")
    print("=" * 72)
    for who, arm, qtag, text in ties:
        print(f"  [{who}] {arm} / {qtag}")
        print(f"      {text}…")
    print(f"\n共 {len(ties)} 条")
    w = {}
    for who, arm, qtag, _ in ties:
        w[(who, arm)] = w.get((who, arm), 0) + 1
    print("按 (谁, 臂) 汇总：", dict(w) if w else "（无）")


if __name__ == "__main__":
    main()