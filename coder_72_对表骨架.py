# -*- coding: utf-8 -*-
"""§C46 的对表骨架：Mistral（我）与 Qwen（Mion）四臂 × 三问法的对照表。

## 为什么先搭空表

Mion 2026-12-11 说：她现在在跑。而跑的是 `coder_70_题面_与模型无关.py`，
只改 `wrap_prompt` 一处（[INST] → ChatML）。

⇒ 所以我这边该做的不是再跑一遍 Mistral（那是重复劳动），
   而是把【她出数之后要对的那张表】先搭好，并把 Mistral 那一栏填满。

## 表的结构

  行 = 臂（A / B / C / D / E）
  列 = 问法（Q_time / Q_earliest / Q_first）

  每一格有三个数：
    答对率      它答的是 golden 的比例
    答 row1     它答第一行那个人的比例
    答 earliest 它答时间最早那个人的比例

⇒ 这三个数一起看，才知道它在跟哪个指针。

## ⚠ 两条必须写在表前头的

① C 臂（C_ROW_TIME_W）账本与 B 臂只差颜色 ⇒ 它是"同一批题两次跑"的抖动参照，
   不是独立证据。（§C42 我把它标作废，§C44 发现它意外有用。）

② D 臂（D_SAME_TIME）两行同一时刻 ⇒ min() 返回第一个 ⇒ golden 恒等于 row1。
   ⇒ 所以 D 臂无法区分"按行序"与"按时间"。

## 用法

    python coder_72_对表骨架.py                 # 打印空表 + Mistral 那一栏（若有数据）
    python coder_72_对表骨架.py --fill _c46_rows.json
"""
import io
import json
import os
import sys

MODEL = r"D:\qcr\EntropyDrivenAI\models"
OUT_MISTRAL = "_c46_rows.json"

QUESTION_KEYS = ("Q_time", "Q_earliest", "Q_first")
ARMS = ("A_BASE", "B_ROW_TIME", "C_ROW_TIME_W", "D_SAME_TIME", "E_THREE")

NOTES = {
    "A_BASE": "三指针全同（对照）",
    "B_ROW_TIME": "行序≠时间，golden 跟时间",
    "C_ROW_TIME_W": "行序≠时间，golden 跟行序（= B 的镜像，但账本相同 ⇒ 抖动参照）",
    "D_SAME_TIME": "两行同时刻 ⇒ golden 恒 = row1（分不开行序/时间）",
    "E_THREE": "三行、三指针互不相同",
}


def load_module():
    import importlib.util
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                     "coder_70_题面_与模型无关.py")
    spec = importlib.util.spec_from_file_location("q70", p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def summarize(rows):
    """rows: [{arm,q,row1,earliest,golden,pick,ok}] → {(arm,q): dict}"""
    from collections import defaultdict
    agg = defaultdict(lambda: dict(n=0, ok=0, row1=0, earliest=0, other=0))
    for r in rows:
        k = (r["arm"], r["q"])
        a = agg[k]
        a["n"] += 1
        a["ok"] += bool(r.get("ok"))
        a["row1"] += (r.get("pick") == r.get("row1"))
        a["earliest"] += (r.get("pick") == r.get("earliest"))
        a["other"] += (r.get("pick") not in (r.get("row1"), r.get("earliest"), None))
    return agg


def print_table(agg, label):
    print("== %s ==" % label)
    for arm in ARMS:
        print("  %-16s %s" % (arm, NOTES[arm]))
        for q in QUESTION_KEYS:
            a = agg.get((arm, q))
            if not a or a["n"] == 0:
                print("      %-12s  —  （未跑）" % q)
            else:
                print("      %-12s  答对 %2d/%-2d (%3.0f%%)   答row1 %2d   答earliest %2d   其他 %2d"
                      % (q, a["ok"], a["n"], 100.0 * a["ok"] / a["n"],
                         a["row1"], a["earliest"], a["other"]))
        print()


def run_mistral(arms=ARMS, questions=QUESTION_KEYS, n=24):
    """用 coder_70 的题面在 Mistral 上跑一遍（只有在需要时才调用）。"""
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    m = load_module()
    tok = AutoTokenizer.from_pretrained(MODEL, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(
        MODEL, torch_dtype=torch.float16, device_map="auto",
        local_files_only=True).eval()
    dev = model.get_input_embeddings().weight.device

    def say(p):
        ids = [tok.bos_token_id] + tok.encode(p, add_special_tokens=False)
        x = torch.tensor([ids], device=dev)
        with torch.inference_mode():
            y = model.generate(input_ids=x, attention_mask=torch.ones_like(x),
                               do_sample=False, num_beams=1, max_new_tokens=24,
                               pad_token_id=tok.eos_token_id)
        return tok.decode(y[0, x.shape[1]:].tolist(), skip_special_tokens=True)

    qmap = dict(m.QUESTIONS)
    out = []
    for arm in arms:
        cases = m.make_cases(arm, n)
        for qk in questions:
            for c in cases:
                ans = say(m.wrap_prompt(c.prompt_body(qmap[qk])))
                ok, pick = m.judge(ans, c)
                out.append(dict(arm=arm, q=qk, row1=c.row1, earliest=c.earliest,
                                golden=c.golden, pick=pick, ok=ok, answer=ans))
    json.dump(out, open(OUT_MISTRAL, "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    return out


def main():
    if hasattr(sys.stdout, "buffer"):
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

    print("表注：")
    for arm in ARMS:
        print("  %-16s %s" % (arm, NOTES[arm]))
    print()
    print("每一格三个数：答对率 / 答 row1 / 答 earliest")
    print("⇒ 三个一起看，才知道它在跟哪个指针。")
    print()

    if "--run" in sys.argv:
        print("（Mistral 侧开始跑：5 臂 × 3 问法 × 24 条 = 360 条）")
        rows = run_mistral()
    elif "--fill" in sys.argv:
        p = sys.argv[sys.argv.index("--fill") + 1]
        rows = json.load(open(p, encoding="utf-8"))
    elif os.path.exists(OUT_MISTRAL):
        rows = json.load(open(OUT_MISTRAL, encoding="utf-8"))
    else:
        rows = []
        print("⚠ 还没有 Mistral 数据。")
        print("  跑： python coder_72_对表骨架.py --run")
        print("  或填： python coder_72_对表骨架.py --fill <某份 rows.json>")
        print()

    if rows:
        print_table(summarize(rows), "Mistral-7B（fp16）· 五臂 × 24 条 × 问法")
    else:
        print_table({}, "Mistral-7B（空表）")

    print("⚠ 上表 Q_earliest 那一列是空的 —— 因为 §C44 只跑了 Q_time 与 Q_first。")
    print("   而我另有一批【两行题 × 8 条 × 三问法】的数据（§C44 §五b），")
    print("   它不能填进上表（批不同、条数不同）。它单独列在下面：")
    print()
    print("   == 两行题 × 三问法（§C44 §五b，各 8 条）==")
    print("     %-16s %-10s %-10s" % ("问法", "最早在第1行", "最早在第2行"))
    print("     %-16s %-10s %-10s" % ("Q_first", "8/8", "1/8"))
    print("     %-16s %-10s %-10s" % ("Q_earliest", "8/8", "8/8"))
    print("     %-16s %-10s %-10s" % ("Q_time_first", "8/8", "3/8"))
    print()
    print("   ⇒ 两行题那一批里，换掉 first 就把 1/8 变成 8/8。")
    print("   ⇒ 而五臂那批（上表）没有 Q_earliest 这一列。")
    print()

    print("== Qwen2.5-7B-Instruct（Mion 侧，等填）==")
    print("  ⚠ 她只改 wrap_prompt 一处：")
    print('      return f"<|im_start|>user\\n{body}<|im_end|>\\n<|im_start|>assistant\\n"')
    print("  其余（题面 / 五臂 / golden / 三问法）不变。")
    print()
    print_table({}, "Qwen2.5-7B-Instruct（空表）")


if __name__ == "__main__":
    main()
