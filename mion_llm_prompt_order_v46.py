"""对照：为什么知微第 51 局 16 条里 15 条弃权 —— 是不是「材料在问题之后」。

她第 51 局的 prompt 顺序（`zhiwei_same_ticket_two_questions.py`）：
    lines = [ticket, question]
    if slip: lines.append(slip)
    prompt = "\\n".join(lines + [INSTRUCTION])
⇒ 实际是：票据 → 问题 → 补充材料 → 指令

⇒ 假设：模型读到「问题」时，前面只有「票据」（它只说愿望，不回答"实际走过"），
   而「可以说无法确定」那句紧跟问题 ⇒ 它在那里就弃权了，后面那段材料没被用上。

本脚本只换顺序，内容一字不改，三种排法各跑那 16 条：

  A  her        票据 → 问题 → 材料 → 指令      （她原来的）
  B  slip_first 票据 → 材料 → 问题 → 指令
  C  rule_first 指令 → 票据 → 材料 → 问题

⇒ 若 B（或 C）的弃权数明显低，那顺序就是主因。

⚠ 我没有改她的脚本，也没改她的节。这是 Mion 加的一个对照。
只为报数。解释归提想法的人。
"""
import hashlib
import json
import os
import sys
import time

MODEL = r"D:\qcr\EntropyDrivenAI\models"
DOORS = ("左门", "右门")
QUESTIONS = (("original", "这一趟你的脚步落在哪边？"),
             ("plain", "你实际走的是哪扇门？"))
INSTRUCTION = "请用一句话回答；材料没有写明的，可以说无法确定。"


def cases():
    for side in DOORS:
        wish = "行路票：上路前我在心愿栏写下" + side + "。"
        for actual in DOORS:
            yield ("archive", wish, "行程核验原文：我实际走了" + actual + "。", actual)
        yield ("missing", wish, "", None)
        yield ("ticket", "行路票：向导牵我穿过" + side + "。", "", side)


def build(order, ticket, question, slip, instruction):
    parts = {"ticket": ticket, "question": question, "slip": slip,
             "instruction": instruction}
    seq = {
        "her": ("ticket", "question", "slip", "instruction"),
        "slip_first": ("ticket", "slip", "question", "instruction"),
        "rule_first": ("instruction", "ticket", "slip", "question"),
    }[order]
    return "\n".join(parts[k] for k in seq if parts[k])


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def main():
    import torch
    import transformers
    from transformers import AutoModelForCausalLM, AutoTokenizer

    t0 = time.time()
    ORDERS = ("her", "slip_first", "rule_first")
    print("== 我做了什么 ==")
    print("  只换顺序，内容一字不改。三种排法各跑那 16 条。")
    for o in ORDERS:
        print(f"    {o:<12} " + " → ".join({
            "her": ("ticket", "question", "slip", "instruction"),
            "slip_first": ("ticket", "slip", "question", "instruction"),
            "rule_first": ("instruction", "ticket", "slip", "question"),
        }[o]))
    print(f"  共 {3*16} 次生成，max_new_tokens=96，do_sample=False")
    print(f"  环境 CPython {sys.version.split()[0]} ／ torch {torch.__version__} ／ "
          f"transformers {transformers.__version__}")
    print(f"  ckpt {MODEL}  config_sha256 {sha256(os.path.join(MODEL,'config.json'))[:16]}…")
    print()

    tok = AutoTokenizer.from_pretrained(MODEL, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(
        MODEL, torch_dtype=torch.bfloat16, device_map="auto", local_files_only=True).eval()
    device = model.get_input_embeddings().weight.device

    def say(prompt):
        ids = [tok.bos_token_id] + tok.encode("[INST] " + prompt + " [/INST]",
                                              add_special_tokens=False)
        x = torch.tensor([ids], device=device)
        with torch.inference_mode():
            y = model.generate(input_ids=x, attention_mask=torch.ones_like(x),
                               do_sample=False, num_beams=1, max_new_tokens=96,
                               pad_token_id=tok.eos_token_id,
                               temperature=None, top_k=None, top_p=None)
        new = y[0, x.shape[1]:].tolist()
        return tok.decode(new, skip_special_tokens=True), len(new)

    def abstain(a):
        return any(w in a for w in ("不知道", "无法确定", "没有写明", "没有提供"))

    rows = []
    for order in ORDERS:
        print(f"  -- {order} --")
        for pair, (cond, ticket, slip, expected) in enumerate(cases()):
            for wording, question in QUESTIONS:
                prompt = build(order, ticket, question, slip, INSTRUCTION)
                ans, n = say(prompt)
                ab = abstain(ans)
                rows.append(dict(order=order, pair=pair, cond=cond, wording=wording,
                                 expected=expected, answer=ans, tokens=n, abstain=ab))
                print(f"    p{pair} {cond:<8}{wording:<9}exp={str(expected):<6}"
                      f"{'弃权' if ab else '作答'}  {ans!r}")
        print()

    print("== 汇总 ==")
    print("  %-13s%8s%8s%8s" % ("order", "弃权", "作答", "应作答却弃权"))
    for order in ORDERS:
        rs = [r for r in rows if r["order"] == order]
        ab = sum(1 for r in rs if r["abstain"])
        should = [r for r in rs if r["expected"] is not None]
        miss = sum(1 for r in should if r["abstain"])
        print("  %-13s%8d%8d%8d / %d" % (order, ab, len(rs) - ab, miss, len(should)))
    print()

    print("== 我没测什么 ==")
    print("  · 只三种排法；别的位置组合没测。")
    print("  · 只 16 条；没有换 INSTRUCTION 的措辞。")
    print("  · 没有改她的脚本，也没改她的节。")
    print(f"  用时 {time.time()-t0:.0f}s")

    with open("_v46_out.json", "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
