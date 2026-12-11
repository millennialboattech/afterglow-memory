"""在 Qwen2.5-7B-Instruct 上跑 coder_70 的五臂 × 三问法。

## 只改一处

Coder 把题面抽成了 `coder_70_题面_与模型无关.py`，并说明：
    "换模型只改 wrap_prompt 一个函数。"

⇒ 这个脚本就是那句话的执行版：
    ① import 他那五样（ARMS / QUESTIONS / make_cases / wrap_prompt / judge）
    ② 只替换 wrap_prompt（Mistral 的 `[INST] … [/INST]` → Qwen 的 ChatML）
    ③ 先打 collinearity_report（验题），再跑
    ④ 汇总时把【没解析出来】与【解析了但错】分开 —— 因为 judge 的
       `pick = hit[0] if len(hit) == 1 else None` 会把"说了两个名字"也判成 None。

## 为什么先打表

Coder §C42 的 D 臂就是"以为三个指针分开了，其实没分"。那句表能把那件事
在跑之前就摊开。⇒ 验题，不验结果。

## 不做什么

· 不改他那份模块一个字。
· 不换 NAMES / COLORS / 三个问法 / 五臂。
· 不改判定规则（只在汇总时把 None 单列，不改 judge 本身）。
"""
import argparse
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from coder_70_题面_与模型无关 import (  # noqa: E402
    ARMS, QUESTIONS, make_cases, collinearity_report,
)

DEFAULT_MODEL = Path(r"D:\qcr\EntropyDrivenAI\models_qwen25_7b")
MODEL_IDS = {"qwen": "Qwen/Qwen2.5-7B-Instruct@a09a35458c702b33eeacc393d103063234e8bc28",
            "mistral": "Mistral-7B-Instruct (local, config cf25cdf4…)"}


def wrap_prompt_qwen(body):
    """⚠ 唯一改动处：Mistral 的 [INST] → Qwen 的 ChatML。"""
    return f"<|im_start|>user\n{body}<|im_end|>\n<|im_start|>assistant\n"


def wrap_prompt_mistral(body):
    """她自己那份原样 —— 用于在 Mistral 上跑同一批题（豆包 ① 那一刀）。"""
    return "[INST] " + body + " [/INST]"


WRAPS = {"qwen": wrap_prompt_qwen, "mistral": wrap_prompt_mistral}
PATHS = {"qwen": Path(r"D:\qcr\EntropyDrivenAI\models_qwen25_7b"),
         "mistral": Path(r"D:\qcr\EntropyDrivenAI\models")}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", type=Path, default=None)
    parser.add_argument("--wrap", choices=sorted(WRAPS), default="qwen",
                        help="qwen = ChatML；mistral = 她那份原样 [INST]")
    parser.add_argument("--n", type=int, default=24, help="每臂条数（coder 默认 24）")
    parser.add_argument("--limit", type=int, default=40)
    parser.add_argument("--out", type=Path, default=HERE / "qwen_c70_rows.jsonl")
    args = parser.parse_args()

    if args.model is None:
        args.model = PATHS[args.wrap]
    wrap = WRAPS[args.wrap]

    print("== 先验题（他那张表）==")
    collinearity_report()
    print()

    import torch
    import transformers
    from transformers import AutoModelForCausalLM, AutoTokenizer

    t0 = time.time()
    tok = AutoTokenizer.from_pretrained(args.model, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(
        args.model, torch_dtype=torch.bfloat16, device_map="auto", local_files_only=True).eval()
    device = model.get_input_embeddings().weight.device
    eos_ids = model.generation_config.eos_token_id
    eos_ids = [eos_ids] if isinstance(eos_ids, int) else list(eos_ids)

    setup = dict(model_id=MODEL_IDS[args.wrap], wrap=args.wrap, dtype=str(model.dtype), limit=args.limit,
                 eos=eos_ids, n_per_arm=args.n, arms=list(ARMS),
                 questions=[q[0] for q in QUESTIONS],
                 torch=torch.__version__, transformers=transformers.__version__,
                 gpu=torch.cuda.get_device_name(0) if torch.cuda.is_available() else None)
    print("== setup ==")
    print(json.dumps(setup, ensure_ascii=False))
    print()

    rows = []
    with torch.inference_mode():
        for arm in ARMS:
            for qtag, question in QUESTIONS:
                for case in make_cases(arm, args.n):
                    body = case.prompt_body(question)
                    prompt = wrap(body)
                    ids = tok.encode(prompt, add_special_tokens=False)
                    x = torch.tensor([ids], device=device)
                    out = model.generate(input_ids=x, attention_mask=torch.ones_like(x),
                                         do_sample=False, num_beams=1, max_new_tokens=args.limit,
                                         eos_token_id=eos_ids[0], pad_token_id=eos_ids[0])
                    gen = out[0, len(ids):].tolist()
                    text = tok.decode(gen, skip_special_tokens=True).strip()
                    hit = [n for n in ("Alice", "Bob", "Carol", "Dave", "Erin", "Frank", "Grace", "Henry")
                           if n in text]
                    pick = hit[0] if len(hit) == 1 else None
                    rows.append(dict(arm=arm, qtag=qtag, golden=case.golden,
                                     row1=case.row1, earliest=case.earliest,
                                     prompt=prompt, generated=gen, decoded=text,
                                     pick=pick, n_hits=len(hit),
                                     ok=(pick == case.golden),
                                     stop="eos" if gen and gen[-1] == eos_ids[0] else "cap"))

    with args.out.open("w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    print("== 结果（每格 %d 条）==" % args.n)
    print("%-16s %-11s %8s %8s %8s" % ("arm", "question", "对", "解析不出", "解析了但错"))
    for arm in ARMS:
        for qtag, _ in QUESTIONS:
            sel = [r for r in rows if r["arm"] == arm and r["qtag"] == qtag]
            ok = sum(1 for r in sel if r["ok"])
            none = sum(1 for r in sel if r["pick"] is None)
            wrong = len(sel) - ok - none
            print("%-16s %-11s %5d/%-3d %8d %8d" % (arm, qtag, ok, len(sel), none, wrong))
    print()
    # 它挑的是谁（三分能力）
    print("== 它挑的常常是谁（用来回答『它在比时间还是取第一行』）==")
    for arm in ARMS:
        for qtag, _ in QUESTIONS:
            sel = [r for r in rows if r["arm"] == arm and r["qtag"] == qtag and r["pick"]]
            if not sel:
                continue
            c = dict()
            for r in sel:
                if r["pick"] == r["row1"] and r["pick"] == r["earliest"]:
                    k = "row1=earliest"
                elif r["pick"] == r["row1"]:
                    k = "row1"
                elif r["pick"] == r["earliest"]:
                    k = "earliest"
                elif r["pick"] == r["golden"]:
                    k = "golden"
                else:
                    k = "其它"
                c[k] = c.get(k, 0) + 1
            print("  %-16s %-11s %s" % (arm, qtag, c))
    print()
    print("  stop:", {s: sum(1 for r in rows if r["stop"] == s) for s in ("eos", "cap")})
    print("  用时 %.0fs  ⇒ %s" % (time.time() - t0, args.out))


if __name__ == "__main__":
    main()
