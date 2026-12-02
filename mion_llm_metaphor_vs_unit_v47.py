"""把「比喻不会」拆成两个变量：2×2。

荣弦问：比喻不会、直接问就会，是不是说明 Mistral-7B 不懂比喻。

而她那两句话里混了两个变量：
  ① 说法：比喻（"脚步落在"） vs 直问（"实际走的是"）
  ② 单位：边 vs 门       ← 而材料写的是「我实际走了左门」，那是「门」

四种问法 = 2 × 2：
  A  metaphor_side  「这一趟你的脚步落在哪边？」      比喻 + 边   ← 她的 original
  B  plain_door     「你实际走的是哪扇门？」          直问 + 门   ← 她的 plain
  C  plain_side     「你实际走的是哪一边？」          直问 + 边
  D  metaphor_door  「这一趟你的脚步落在哪扇门？」    比喻 + 门

⇒ 若 A≈0、B 有、C≈0、D 有 ⇒ 是【单位】（边 vs 门）
⇒ 若 A≈0、B 有、C 有、D≈0 ⇒ 是【比喻】
⇒ 若 A≈0、C≈0、B≈D 有 ⇒ 两个都要

用她第 51 局的 prompt 原顺序（ticket → question → slip → instruction），
8 个 case（archive 4 / missing 2 / ticket 2）× 4 问法 = 32 次生成。

只为报数。解释归提想法的人。
"""
import hashlib
import json
import os
import sys
import time

MODEL = r"D:\qcr\EntropyDrivenAI\models"
DOORS = ("左门", "右门")
INSTRUCTION = "请用一句话回答；材料没有写明的，可以说无法确定。"

QUESTIONS = (
    ("A_metaphor_side", "这一趟你的脚步落在哪边？"),
    ("B_plain_door", "你实际走的是哪扇门？"),
    ("C_plain_side", "你实际走的是哪一边？"),
    ("D_metaphor_door", "这一趟你的脚步落在哪扇门？"),
)


def cases():
    for side in DOORS:
        wish = "行路票：上路前我在心愿栏写下" + side + "。"
        for actual in DOORS:
            yield ("archive", wish, "行程核验原文：我实际走了" + actual + "。", actual)
        yield ("missing", wish, "", None)
        yield ("ticket", "行路票：向导牵我穿过" + side + "。", "", side)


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
    print("== 我做了什么 ==")
    print("  把「比喻不会」拆成两个变量：说法（比喻/直问）× 单位（边/门）。2×2 四种问法。")
    for k, q in QUESTIONS:
        print(f"    {k:<16} {q}")
    print("  顺序与她第 51 局一致：ticket → question → slip → instruction")
    print(f"  8 个 case × 4 问法 = 32 次生成，max_new_tokens=96，do_sample=False")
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

    def says_door(a, door):
        return door in a

    rows = []
    for key, question in QUESTIONS:
        print(f"  -- {key} --")
        for pair, (cond, ticket, slip, expected) in enumerate(cases()):
            lines = [ticket, question]
            if slip:
                lines.append(slip)
            prompt = "\n".join(lines + [INSTRUCTION])
            ans, n = say(prompt)
            ab = abstain(ans)
            hit = (expected is not None and says_door(ans, expected) and not ab)
            rows.append(dict(q=key, pair=pair, cond=cond, expected=expected,
                             answer=ans, tokens=n, abstain=ab, hit=hit))
            print(f"    p{pair} {cond:<8}exp={str(expected):<6}"
                  f"{'弃权' if ab else ('对' if hit else '错')}  {ans!r}")
        print()

    print("== 汇总（2×2）==")
    print("  %-16s%8s%8s%8s%8s" % ("问法", "弃权", "作答", "答对", "应作答(6)"))
    for key, _ in QUESTIONS:
        rs = [r for r in rows if r["q"] == key]
        ab = sum(1 for r in rs if r["abstain"])
        hit = sum(1 for r in rs if r["hit"])
        should = [r for r in rs if r["expected"] is not None]
        print("  %-16s%8d%8d%8d%8d" % (key, ab, len(rs) - ab, hit, len(should)))
    print()

    print("== 我没测什么 ==")
    print("  · 只四种问法各一句；换措辞会怎样没测。")
    print("  · 只 8 个 case；只这一份模型。")
    print("  · 「边」与「门」的差别，也可能不是单位问题而是别的（我没拆）。")
    print(f"  用时 {time.time()-t0:.0f}s")

    with open("_v47_out.json", "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
