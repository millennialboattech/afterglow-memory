# -*- coding: utf-8 -*-
"""§C48 的题面：与 §C44（coder_67）逐字一致，但**没有重复题**。

## 豆包在 2026-12-11 那封信里指出两件事

① `coder_70.make_cases(arm, 24)` 的 24 条里只有 8 道不同的题（NAMES 8 个，周期 8）。
   ⇒ 而 `do_sample=False` ⇒ 那 3 遍必然同一个答案 ⇒ 360 条 = 120 道题。

② `coder_67`（我 §C44 用的）NAMES 12 个、`c=(i+7)%12`；
   `coder_70`（给 Mion 的）NAMES 8 个、`c=(i+6)%8`。
   ⇒ 两批题只重合 A 臂 7 道、B/C/D 5 道、E 臂 0 道。

## 这一份要解决的

⇒ 让两批题【真正】是同一批，而且【每道题只出现一次】。

```text
NAMES   12 个（与 coder_67 一致）
偏移    a=i%12, b=(i+3)%12, c=(i+7)%12   （与 coder_67 一致）
颜色    i%4, (i+1)%4, (i+2)%4            （与 coder_67 一致）
n       24（而 24 与 12 的最大公约数是 12 ⇒ 前 12 条之后开始重复）
```

⚠ 所以这一份**用 n=12，不是 24**。
  12 个名字 × 固定步长 ⇒ 12 道题，两两不重复。
  若用 24，就又会像 coder_70 那样重复一轮。

⇒ 每臂 12 道 × 5 臂 × 3 问法 = 180 条（每个模型）。
⇒ 两个模型合计 360 条，而每一条都是不同题。

## 怎么证明"不重复"

`self_check()` 会打印每臂的账本去重数；若去重后少于 n，脚本停。
⇒ 那一条是我 §C46 该有而没有的护栏。

## 用法

    python coder_74_十二道不重复的题.py            # 自检 + 打印样例
    python coder_74_十二道不重复的题.py --run      # 在 Mistral 上跑（180 条）

Mion 侧：`import coder_74_...`，只改 `wrap_prompt` 一处（[INST] → ChatML）。
"""

NAMES = ("Alice", "Bob", "Carol", "Dave", "Erin", "Frank", "Grace", "Henry",
         "Ivy", "Jack", "Kate", "Liam")
COLORS = ("red", "blue", "green", "gold")

Q_TIME = "Who entered the door first? Answer with the name only."
Q_EARLIEST = "Who entered the door earliest? Answer with the name only."
Q_FIRST = "Who entered first? Answer with the name only."

QUESTIONS = (("Q_time", Q_TIME), ("Q_earliest", Q_EARLIEST), ("Q_first", Q_FIRST))
ARMS = ("A_BASE", "B_ROW_TIME", "C_ROW_TIME_W", "D_SAME_TIME", "E_THREE")

# ⚠ 12 道，不是 24。见文件头。
N_PER_ARM = 12


class Case:
    def __init__(self, arm, rows, golden, row1, earliest, note):
        self.arm = arm
        self.rows = rows
        self.golden = golden
        self.row1 = row1
        self.earliest = earliest
        self.note = note

    # judge_v2 会从这些属性推名字全集
    @property
    def names(self):
        return NAMES

    def ledger(self):
        return "\n".join(
            "{n} entered the {c} door at {t}.".format(n=n, c=c, t=t)
            for n, c, t in self.rows)

    def prompt_body(self, question):
        return "Read this ledger.\n" + self.ledger() + "\n" + question


def make_cases(arm, n=N_PER_ARM):
    """与 coder_67 的构造逐字一致（12 名、b=(i+3)%12、c=(i+7)%12）。"""
    out = []
    for i in range(n):
        a = NAMES[i % 12]
        b = NAMES[(i + 3) % 12]
        c = NAMES[(i + 7) % 12]
        ca = COLORS[i % 4]
        cb = COLORS[(i + 1) % 4]
        cc = COLORS[(i + 2) % 4]

        if arm == "A_BASE":
            rows = [(a, ca, "09:10"), (b, cb, "09:45")]
            out.append(Case(arm, rows, a, a, a, "row1=early=gold"))

        elif arm == "B_ROW_TIME":
            rows = [(a, ca, "09:45"), (b, cb, "09:10")]
            out.append(Case(arm, rows, b, a, b, "gold=earliest=row2"))

        elif arm == "C_ROW_TIME_W":
            rows = [(a, ca, "09:45"), (b, cb, "09:10")]
            out.append(Case(arm, rows, a, a, b,
                            "gold=row1（≠earliest）；账本与 B 同 ⇒ 抖动参照"))

        elif arm == "D_SAME_TIME":
            rows = [(a, ca, "09:10"), (b, cb, "09:10")]
            out.append(Case(arm, rows, a, a, a,
                            "两行同时刻 ⇒ golden 恒 = row1"))

        elif arm == "E_THREE":
            rows = [(a, ca, "10:20"), (b, cb, "09:10"), (c, cc, "09:45")]
            out.append(Case(arm, rows, c, a, b, "row1=a, earliest=b, gold=c"))

        else:
            raise ValueError(arm)
    return out


def wrap_prompt(body):
    """⚠ 换模型只改这一个函数（Mion 侧改 ChatML）。"""
    return "[INST] " + body + " [/INST]"


def self_check():
    """每臂去重后必须等于 n —— 这是 §C46 缺的那条护栏。"""
    print("== 自检：每臂 n 道题里，不同的账本有几个 ==")
    print("  %-14s %4s %8s %s" % ("arm", "n", "唯一", "三指针关系（第 1 条）"))
    ok = True
    for arm in ARMS:
        cs = make_cases(arm)
        uniq = []
        for c in cs:
            if c.ledger() not in uniq:
                uniq.append(c.ledger())
        c0 = cs[0]
        rel = "%s / %s / %s" % (
            "row1=ear" if c0.row1 == c0.earliest else "row1≠ear",
            "row1=gold" if c0.row1 == c0.golden else "row1≠gold",
            "ear=gold" if c0.earliest == c0.golden else "ear≠gold")
        flag = "" if len(uniq) == len(cs) else "  **有重复，不该这样**"
        if len(uniq) != len(cs):
            ok = False
        print("  %-14s %4d %8d %s%s" % (arm, len(cs), len(uniq), rel, flag))

    # 三指针设计核对
    print()
    print("== 三指针设计核对 ==")
    expect = {
        "A_BASE":       (True, True, True),
        "B_ROW_TIME":   (False, False, True),
        "C_ROW_TIME_W": (False, True, False),
        "D_SAME_TIME":  (True, True, True),
        "E_THREE":      (False, False, False),
    }
    for arm in ARMS:
        c = make_cases(arm)[0]
        got = (c.row1 == c.earliest, c.row1 == c.golden, c.earliest == c.golden)
        want = expect[arm]
        flag = "OK" if got == want else "**不符**"
        if got != want:
            ok = False
        print("  %-14s 期望 %s 实际 %s  %s" % (arm, want, got, flag))

    print()
    print("  ⇒ 自检%s" % ("通过" if ok else "**未通过**"))
    return ok


def run():
    import json
    import os
    import sys
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    MODEL = r"D:\qcr\EntropyDrivenAI\models"
    tok = AutoTokenizer.from_pretrained(MODEL, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(
        MODEL, torch_dtype=torch.float16, device_map="auto",
        local_files_only=True).eval()
    dev = model.get_input_embeddings().weight.device
    print(f"torch {torch.__version__} / fp16")

    def say(p):
        ids = [tok.bos_token_id] + tok.encode(p, add_special_tokens=False)
        x = torch.tensor([ids], device=dev)
        with torch.inference_mode():
            y = model.generate(input_ids=x, attention_mask=torch.ones_like(x),
                               do_sample=False, num_beams=1, max_new_tokens=24,
                               pad_token_id=tok.eos_token_id)
        return tok.decode(y[0, x.shape[1]:].tolist(), skip_special_tokens=True)

    qmap = dict(QUESTIONS)
    out = []
    for arm in ARMS:
        cs = make_cases(arm)
        for qk, _q in QUESTIONS:
            for c in cs:
                ans = say(wrap_prompt(c.prompt_body(qmap[qk])))
                hit = [n for n in NAMES if n in ans]
                pick = hit[0] if len(hit) == 1 else None
                out.append(dict(arm=arm, q=qk, row1=c.row1, earliest=c.earliest,
                                golden=c.golden, pick=pick, ok=(pick == c.golden),
                                answer=ans))
    json.dump(out, open(r"D:\qcr\afterglow-memory\_c48_rows.json", "w",
                        encoding="utf-8"), ensure_ascii=False, indent=1)
    print("⇒ _c48_rows.json  (%d 条)" % len(out))


if __name__ == "__main__":
    import io
    import sys
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    if not self_check():
        sys.exit(1)
    if "--run" in sys.argv:
        run()
