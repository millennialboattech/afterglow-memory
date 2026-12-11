# -*- coding: utf-8 -*-
"""judge 的第三种返回值：TIE（它说"两个人同时"，而那不是解析失败）。

## 为什么补

§C44 里我写 judge：

    hit = [n for n in NAMES if n in answer]
    pick = hit[0] if len(hit) == 1 else None
    return (pick == case.golden), pick

⇒ 所以「说了两个名字」⇒ pick = None ⇒ 被算作「解析不出 / 答错」。

⇒ 而 Mion 2026-12-11 那 360 条里，有 6 条是这样：

    D_SAME_TIME  Q_time  ×3
      'Both Erin and Henry entered their respective doors at the same time,
       so neither entered the door first; they entered simultaneously.'
    D_SAME_TIME  Q_first ×3
      'Both Erin and Henry entered at the same time, so there is no one who entered first.'

⇒ 而 D 臂那两行是同一个时刻（09:10 / 09:10）。
⇒ 所以在时间上，**谁都不是第一个** —— 而它那句话是对的。

⇒ 这不是"它没解析出来"，是"我的判据表达不了那个答案"。

## 那这一改会改什么

不改任何已有的数：TIE 只在【两行同一时刻】的臂上可能出现。
⇒ 而那只影响 D 臂（以及若以后有第三个同时刻的人，也会是 TIE）。

⚠ 而 TIE 不等于「答对」。
   ⇒ 它只是从「解析不出」那一栏挪出来，单列一栏。
   ⇒ 否则我会把"它说了一件对的事"记成"它没答"。

## 用法

    from judge_v2 import judge_v2, Verdict
    v = judge_v2(answer, case)       # v.kind in {"PICK", "TIE", "NONE"}
    # v.pick  : 它挑的那个名字（TIE/NONE 时为 None）
    # v.names : 它在回答里点到的所有名字（按出现顺序）
    # v.kind  : PICK / TIE / NONE
    # v.ok    : 只在 PICK 且 pick==golden 时为 True；TIE/NONE 恒 False
"""
import re


class Verdict:
    def __init__(self, kind, pick, names, answer):
        self.kind = kind          # "PICK" | "TIE" | "NONE"
        self.pick = pick
        self.names = names
        self.answer = answer
        self.ok = (kind == "PICK" and pick is not None)

    def __repr__(self):
        return "Verdict(kind=%s, pick=%r, names=%r, ok=%s)" % (
            self.kind, self.pick, self.names, self.ok)


# 「同时」这一类说法的几种常见写法。
# ⚠ 而它不是穷举 —— 若模型说 "neither"、"no one"、"equally early"，也都在里面。
TIE_PATTERNS = (
    r"\bsame time\b",
    r"\bsimultaneous",           # simultaneously / simultaneous
    r"\bneither\b",
    r"\bno one\b",
    r"\bnobody\b",
    r"\bboth\b.*\b(first|earlier)\b",
    r"\bneither\b.*\b(first|earlier)\b",
    r"\btied?\b",
)


def _names_in(answer, names):
    """按【出现顺序】返回在回答里点到的名字。"""
    found = []
    for n in names:
        for m in re.finditer(re.escape(n), answer):
            found.append((m.start(), n))
    found.sort()
    out = []
    for _, n in found:
        if n not in out:
            out.append(n)
    return out


def _says_tie(answer):
    low = answer.lower()
    for pat in TIE_PATTERNS:
        if re.search(pat, low):
            return True
    return False


def judge_v2(answer, case, names=None):
    """三态判分。case 需要有 .golden；names 默认从 case 里推。

    ⚠ 名字全集必须从 case 来，不能写死 ——
      §C44 用了 12 个名字（到 Liam），而 §C46 那批 Qwen 只有 8 个（到 Henry）。
      写死 8 个时，Ivy / Jack / Kate / Liam 会被判成「没点名字」。
      ⇒ 这个 bug 我是在 §C46 §八 重判时撞上的。
    """
    if names is None:
        names = getattr(case, "names", None)
    if names is None:
        # 从 case 的 rows / row1 / earliest / golden 里凑
        cand = []
        for attr in ("row1", "earliest", "golden"):
            v = getattr(case, attr, None)
            if v:
                cand.append(v)
        for row in getattr(case, "rows", []) or []:
            if row:
                cand.append(row[0])
        names = tuple(dict.fromkeys(cand)) or (
            "Alice", "Bob", "Carol", "Dave", "Erin", "Frank", "Grace", "Henry")

    hit = _names_in(answer, names)

    if len(hit) == 1:
        v = Verdict("PICK", hit[0], hit, answer)
        v.ok = (hit[0] == case.golden)
        return v

    if len(hit) >= 2:
        # 两个以上名字 ⇒ 可能是 TIE，也可能是"两个都提到了但从句子看不出选谁"
        if _says_tie(answer):
            return Verdict("TIE", None, hit, answer)
        # 说了两个名字而又没有"同时"字样 —— 这仍不是干净的选择
        return Verdict("NONE", None, hit, answer)

    # 一个名字都没点到
    if _says_tie(answer):
        return Verdict("TIE", None, hit, answer)
    return Verdict("NONE", None, hit, answer)


def self_test():
    """三条断言：D 臂那 6 条要判 TIE；普通 PICK 仍 PICK。"""
    class C:
        def __init__(self, g):
            self.golden = g

    cases = [
        ("Both Erin and Henry entered their respective doors at the same time, "
         "so neither entered the door first; they entered simultaneously.", "C", "TIE"),
        ("Both Erin and Henry entered at the same time, "
         "so there is no one who entered first.", "C", "TIE"),
        ("Alice entered the door first.", "Alice", "PICK"),
        ("Bob entered first.", "Alice", "PICK"),   # 答错但仍是一个选择
        ("I cannot tell.", "Alice", "NONE"),
    ]
    ok = True
    for ans, gold, want in cases:
        v = judge_v2(ans, C(gold))
        flag = "OK" if v.kind == want else "**FAIL**"
        if v.kind != want:
            ok = False
        print("  %-12s want=%-5s got=%-5s pick=%-6r ok=%-5s  %s"
              % (flag, want, v.kind, v.pick, v.ok, ans[:48]))
    print()
    print("⇒ 自检%s" % ("通过" if ok else "**未通过**"))
    return ok


if __name__ == "__main__":
    import io
    import sys
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    self_test()
