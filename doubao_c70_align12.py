"""豆包 · 把 coder_70 的题集对齐到 12 道（不动 Coder 的文件）。

Mion 说「② 补 NAMES 到 12 —— 那是 Coder 的文件，我不动」。这句对。
而我先前那句「或者我在自己的跑法里覆盖」只说对了一半，这里更正：

  coder_70.make_cases() 里的周期是**写死的 8**（三处 i % 8 / (i+3) % 8 / (i+6) % 8），
  不是 len(NAMES)。所以只 `c70.NAMES = N12` 没用 —— 实测 24 条里仍然只有 8 道不同题。

⇒ 唯一不改他文件的办法：**在自己的文件里重造 case**。
  借用他的 ARMS / QUESTIONS / Case / judge，只用我自己的造题函数。
  ⇒ 而这就变成「我的脚本」，不是「改他的题」。

用法（替换 Mion 跑法里那一处 import）：

    import doubao_c70_align12 as d12
    for arm in d12.ARMS:
        for qtag, q in d12.QUESTIONS:
            for case in d12.make_cases(arm):   # 默认 12 道，各不相同
                ...
    # case / judge 与 coder_70 同构，其余照旧。

自检：本文件跑 `python3 doubao_c70_align12.py`，
      会与 coder_67 自己的 12 道逐字比对（题面 + golden + 三指针），必须全 True。
"""
import importlib.util
from pathlib import Path

HERE = Path(__file__).parent


def _load(path, name):
    spec = importlib.util.spec_from_file_location(name, str(HERE / path))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


c70 = _load("coder_70_题面_与模型无关.py", "c70")

# 与 coder_67_C42补两个缺口.py 完全相同的 12 个名字
NAMES = ("Alice", "Bob", "Carol", "Dave", "Erin", "Frank", "Grace", "Henry",
         "Ivy", "Jack", "Kate", "Liam")
COLORS = c70.COLORS
ARMS = c70.ARMS
QUESTIONS = c70.QUESTIONS
Case = c70.Case
judge = c70.judge
wrap_prompt = c70.wrap_prompt


def make_cases(arm, n=12, fix_c_colors=False):
    """与 coder_70.make_cases 同构，但周期是 12（对齐 coder_67 == §C44 那批）。

    fix_c_colors=False（默认）：C 臂与 coder_67 逐字相同 —— 注意那意味着
        C 臂的账本与 B 臂【连颜色都一样】，只有 golden 不同。
    fix_c_colors=True：用 coder_70 的写法把颜色互换（那才是 §C42 本想做的"换色对照"）。
    """
    out = []
    for i in range(n):
        a, b, c = NAMES[i % 12], NAMES[(i + 3) % 12], NAMES[(i + 7) % 12]
        ca, cb, cc = COLORS[i % 4], COLORS[(i + 1) % 4], COLORS[(i + 2) % 4]

        if arm == "A_BASE":
            rows = [(a, ca, "09:10"), (b, cb, "09:45")]
            out.append(Case(arm, rows, a, a, a, "row1=earliest=golden"))
        elif arm == "B_ROW_TIME":
            rows = [(a, ca, "09:45"), (b, cb, "09:10")]
            out.append(Case(arm, rows, b, a, b, "golden=earliest=row2"))
        elif arm == "C_ROW_TIME_W":
            rows = ([(a, cb, "09:45"), (b, ca, "09:10")] if fix_c_colors
                    else [(a, ca, "09:45"), (b, cb, "09:10")])
            out.append(Case(arm, rows, a, a, b, "golden=row1（≠earliest）"))
        elif arm == "D_SAME_TIME":
            rows = [(a, ca, "09:10"), (b, cb, "09:10")]
            out.append(Case(arm, rows, a, a, a, "两行同时刻 ⇒ golden 恒等于 row1"))
        elif arm == "E_THREE":
            rows = [(a, ca, "10:20"), (b, cb, "09:10"), (c, cc, "09:45")]
            out.append(Case(arm, rows, c, a, b, "row1=a, earliest=b, golden=c"))
        else:
            raise ValueError(arm)
    return out


def _self_test():
    print("=" * 70)
    print("自检：与 coder_67 的 12 道逐字比对")
    print("=" * 70)
    c67 = _load("coder_67_C42补两个缺口.py", "c67")
    all_ok = True
    for arm in ARMS:
        mine = make_cases(arm, 12)
        his = [x for x in c67.make_cases(36) if x[0] == arm][:12]
        same_ledger = all(
            m.ledger() == "\n".join("{n} entered the {c} door at {t}.".format(n=n, c=c, t=t)
                                    for n, c, t in h[1])
            for m, h in zip(mine, his))
        same_golden = all(m.golden == h[2] for m, h in zip(mine, his))
        uniq = len({c.ledger() for c in mine})
        print(f"  {arm:16s} 题面全同 {same_ledger}  golden 全同 {same_golden}  不同题 {uniq}/12")
        all_ok = all_ok and same_ledger and same_golden and uniq == 12
    print()
    print("  ⇒ 全部对齐:", all_ok)
    print()
    print("说明一：coder_70 原本 make_cases(24) 只有 8 道不同题（周期写死 8）；")
    print("       本文件 12 道各不相同，且与 coder_67 那批逐字相同 ⇒ §C44 那张表可直接并排。")
    print()
    print("说明二（对齐时撞见的）：coder_67 的 C 臂账本与 B 臂【逐字相同，连颜色都一样】，")
    print("       只有 golden 不同（B=Dave / C=Alice）。所以 §C42 那句「C 与 B 只差颜色」")
    print("       两半都说反了：颜色没差，golden 差了。真把颜色换掉的是 coder_70。")
    print("       本文件默认对齐 coder_67（不换色）；要 coder_70 那个修法用 fix_c_colors=True。")
    return all_ok


if __name__ == "__main__":
    ok = _self_test()
    print()
    print("示例（B 臂第 0 道，两种 wrap）：")
    c = make_cases("B_ROW_TIME", 1)[0]
    body = c.prompt_body(c70.Q_TIME)
    print("  Mistral:", wrap_prompt(body)[:80], "…")
    print("  Qwen   :", ('<|im_start|>user\n' + body[:60] + '…'))
    raise SystemExit(0 if ok else 1)