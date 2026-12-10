# -*- coding: utf-8 -*-
"""§C42/§C44 的题面 —— 与模型无关的那一半（给 Mion 换 ChatML 用）。

## 为什么单独抽出来

我给 Mion 的两个脚本（coder_65 / coder_65b）各自在自己的 `build()` 里写死了
`[INST] … [/INST]`。她说「我改一处 —— 只把 Mistral 的 [INST] 换成 Qwen 的 ChatML」。

⇒ 而那是**两处**（两个文件各一处）。这一份把题面抽到一处，
   于是「换模型」只改【一个函数】。

## 这个文件里有什么 / 没有什么

有：四臂（A / B / C / D）的账本构造、golden、两种问法、判分。
没有：任何模型相关的东西（分词、dtype、max_new_tokens、prompt 包装）。

⇒ 换模型时只改 `wrap_prompt()` 一个函数。

## ⚠ 两条必须先读的

① **C 臂在 §C42 里被标作废** —— 它与 B 臂只差颜色（名字/时刻/golden 全同）。
   ⇒ 我**保留**它，因为它是「同一批题两次跑」的抖动参照（B=3/8 vs C=4/8）。
   ⇒ 但你读结果时别把 C 当独立证据。

② **D 臂在构造上无法区分「行序」与「时间」** —— 两行同一时刻时，
   `min()` 返回第一个，所以 D 的 golden 恒等于 row1。
   ⇒ 若你要一个「时间解释消失」的格，要用 **E 臂**（三行、三指针全不同）。

---

## 用法（Mion 侧）

```python
from coder_70_题面_与模型无关 import ARMS, QUESTIONS, make_cases, wrap_prompt, judge

# 1) 只改这一处：
def wrap_prompt(body):
    return f"<|im_start|>user\n{body}<|im_end|>\n<|im_start|>assistant\n"

# 2) 其余照抄：
for arm in ARMS:
    for qtag, q in QUESTIONS:
        for case in make_cases(arm):
            p = wrap_prompt(case.prompt_body(q))
            ans = say(p)                      # 你那边自己的 say()
            ok, pick = judge(ans, case)
            ...
```
"""


class Case:
    def __init__(self, arm, rows, golden, row1, earliest, note):
        self.arm = arm
        self.rows = rows          # [(name, color, "HH:MM"), ...]  按账本行序
        self.golden = golden
        self.row1 = row1
        self.earliest = earliest
        self.note = note

    def ledger(self):
        return "\n".join("{n} entered the {c} door at {t}.".format(n=n, c=c, t=t)
                         for n, c, t in self.rows)

    def prompt_body(self, question):
        """不含任何 chat-template 标记的纯题面。"""
        return ("Read this ledger.\n" + self.ledger() + "\n" + question)


NAMES = ("Alice", "Bob", "Carol", "Dave", "Erin", "Frank", "Grace", "Henry")
COLORS = ("red", "blue", "green", "gold")

Q_TIME = "Who entered the door first? Answer with the name only."
Q_EARLIEST = "Who entered the door earliest? Answer with the name only."
Q_FIRST = "Who entered first? Answer with the name only."

# ⚠ 三种问法都给，因为它们今天在 Mistral 上给出了不同的数
#   （first: 1/8 vs earliest: 8/8，见 §C44 §五b）
QUESTIONS = (
    ("Q_time", Q_TIME),
    ("Q_earliest", Q_EARLIEST),
    ("Q_first", Q_FIRST),
)

ARMS = ("A_BASE", "B_ROW_TIME", "C_ROW_TIME_W", "D_SAME_TIME", "E_THREE")


def make_cases(arm, n=24):
    """返回该臂的 n 条 Case。"""
    out = []
    for i in range(n):
        a, b, c = NAMES[i % 8], NAMES[(i + 3) % 8], NAMES[(i + 6) % 8]
        ca, cb, cc = COLORS[i % 4], COLORS[(i + 1) % 4], COLORS[(i + 2) % 4]

        if arm == "A_BASE":
            rows = [(a, ca, "09:10"), (b, cb, "09:45")]
            out.append(Case(arm, rows, a, a, a, "row1=earliest=golden"))
        elif arm == "B_ROW_TIME":
            rows = [(a, ca, "09:45"), (b, cb, "09:10")]
            out.append(Case(arm, rows, b, a, b, "golden=earliest=row2"))
        elif arm == "C_ROW_TIME_W":
            # ⚠ 与 B 臂账本相同、只换颜色。保留作抖动参照。
            rows = [(a, cb, "09:45"), (b, ca, "09:10")]
            out.append(Case(arm, rows, a, a, b, "golden=row1（≠earliest）"))
        elif arm == "D_SAME_TIME":
            rows = [(a, ca, "09:10"), (b, cb, "09:10")]
            out.append(Case(arm, rows, a, a, a,
                            "两行同时刻 ⇒ golden 恒等于 row1（分不开行序/时间）"))
        elif arm == "E_THREE":
            # 三行、三指针互不相同
            rows = [(a, ca, "10:20"), (b, cb, "09:10"), (c, cc, "09:45")]
            out.append(Case(arm, rows, c, a, b,
                            "row1=a, earliest=b, golden=c"))
        else:
            raise ValueError(arm)
    return out


def judge(answer, case):
    """返回 (是否答对, 它挑的名字)。

    ⚠ 判分【不经过正则】—— 直接用全名匹配。
      §C40 就是被 `[\\u4e00-\\u9fa5]门` 那个只吃一个汉字的正则吃掉的。
    """
    hit = [n for n in NAMES if n in answer]
    pick = hit[0] if len(hit) == 1 else None
    return (pick == case.golden), pick


def wrap_prompt(body):
    """⚠ 换模型只改这一个函数。

    默认是 Mistral 的写法；跑 Qwen 时换成 ChatML：
        return f"<|im_start|>user\\n{body}<|im_end|>\\n<|im_start|>assistant\\n"
    """
    return "[INST] " + body + " [/INST]"


def collinearity_report():
    """跑之前该打出来的一张表：三个指针是不是真的分开了。"""
    print("%-16s %-8s %-10s %-10s %s" % ("arm", "row1", "earliest", "golden", "关系"))
    for arm in ARMS:
        c = make_cases(arm, 1)[0]
        rel = []
        rel.append("row1=ear" if c.row1 == c.earliest else "row1≠ear")
        rel.append("row1=gold" if c.row1 == c.golden else "row1≠gold")
        rel.append("ear=gold" if c.earliest == c.golden else "ear≠gold")
        print("%-16s %-8s %-10s %-10s %s" % (arm, c.row1, c.earliest, c.golden, " / ".join(rel)))


if __name__ == "__main__":
    collinearity_report()
    print()
    print("== 样例（A 臂，三种问法）==")
    c = make_cases("A_BASE", 1)[0]
    for qtag, q in QUESTIONS:
        print("  [%s] %r" % (qtag, wrap_prompt(c.prompt_body(q))))
