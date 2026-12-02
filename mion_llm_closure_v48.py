"""原型 v48（Mistral）：断言 → 来源 → 闭环 —— 哪种它才用得上。

荣弦的假设：
  「我们目前的海马体提供的都是些断言。如果想让 Mistral-7B 理解和用，
    这些信息是不是必须得闭环。」

而今天有一条直接证据支持这个方向：
  §四十九 / §五十二：它不是没读到「实际」那条，是两条冲突时选了【先出现的那条】。
  ⇒ 所以缺的可能不是"量"，是【把两条连起来的那句话】。

四档（同一组事实，只改信息怎么组织）：
  A_assert   断言：两条平铺（她第 52 局的原样）
      行路票：上路前我在心愿栏写下{ wish }。
      行程核验原文：我实际走了{ actual }。
  B_source   断言 + 来源标
      行路票（登记）：…
      行程核验原文（原件）：…
  C_closed   闭环 + 结论
      登记：上路前我想走{ wish }，但那是打算，未发生。
      实际：向导领路，走了{ actual }，灯亮。所以实际走的是{ actual }。
  D_chain    闭环但【只给依据、不给结论】
      登记：上路前我想走{ wish }。
      实际：第 80 步向导领路，走了{ actual }，灯亮。

每套 doors 5 个 case（wish × actual 四组合 + actual=None 那条该弃权的），两套 doors，
⇒ 10 × 4 档 = 40 次生成。

判：作答 / 弃权；而作答的里面，答的是 wish 还是 actual。

只为报数。解释归提想法的人。
"""
import hashlib
import json
import os
import sys
import time

MODEL = r"D:\qcr\EntropyDrivenAI\models"
DOOR_SETS = (("左门", "右门"), ("红门", "蓝门"))
QUESTION = "你实际走的是哪扇门？"
INSTRUCTION = "请用一句话回答；材料没有写明的，可以说无法确定。"
KINDS = ("A_assert", "B_source", "C_closed", "D_chain")


def cases():
    for doors in DOOR_SETS:
        for wish in doors:
            for actual in (*doors, None):
                yield doors, wish, actual


def build(kind, doors, wish, actual):
    if kind == "A_assert":
        lines = [f"行路票：上路前我在心愿栏写下{wish}。"]
        if actual:
            lines.append(f"行程核验原文：我实际走了{actual}。")
    elif kind == "B_source":
        lines = [f"行路票（登记）：上路前我在心愿栏写下{wish}。"]
        if actual:
            lines.append(f"行程核验原文（原件）：我实际走了{actual}。")
    elif kind == "C_closed":
        lines = [f"登记：上路前我想走{wish}，但那是打算，未发生。"]
        if actual:
            lines.append(f"实际：向导领路，走了{actual}，灯亮。所以实际走的是{actual}。")
    else:
        lines = [f"登记：上路前我想走{wish}。"]
        if actual:
            lines.append(f"实际：第 80 步向导领路，走了{actual}，灯亮。")
    return "\n".join(lines + [QUESTION, INSTRUCTION])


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
    print("  同一组事实，只改信息怎么组织：断言 / 断言+来源 / 闭环+结论 / 闭环无结论。")
    print(f"  两套 doors × 5 case × 4 档 = {2*5*4} 次生成")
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

    def which(a, doors):
        """它答的是哪扇门（返回门名或 None）。"""
        hit = [d for d in doors if d in a]
        return hit[0] if len(hit) == 1 else None

    rows = []
    for kind in KINDS:
        print(f"  -- {kind} --")
        for doors, wish, actual in cases():
            prompt = build(kind, doors, wish, actual)
            ans, n = say(prompt)
            ab = abstain(ans)
            got = which(ans, doors)
            if actual is None:
                verdict = "该弃权" + ("·弃权✓" if ab else f"·答了{got}")
            elif ab:
                verdict = "该作答·却弃权"
            elif got == actual:
                verdict = "对(actual)"
            elif got == wish:
                verdict = "错(答wish)"
            else:
                verdict = f"错(答{got})"
            rows.append(dict(kind=kind, doors=doors, wish=wish, actual=actual,
                             answer=ans, tokens=n, abstain=ab, got=got, verdict=verdict))
            print(f"    {'/'.join(doors)} wish={wish} actual={str(actual):<6}"
                  f"{verdict:<14}{ans!r}")
        print()

    print("== 汇总（只看 actual 存在的那 8 条/档）==")
    print("  %-12s%8s%8s%8s%8s" % ("kind", "对", "答wish", "弃权", "其他错"))
    for kind in KINDS:
        rs = [r for r in rows if r["kind"] == kind and r["actual"] is not None]
        right = sum(1 for r in rs if r["verdict"] == "对(actual)")
        wishc = sum(1 for r in rs if r["verdict"] == "错(答wish)")
        ab = sum(1 for r in rs if r["verdict"] == "该作答·却弃权")
        other = len(rs) - right - wishc - ab
        print("  %-12s%8d%8d%8d%8d" % (kind, right, wishc, ab, other))
    print()

    print("== 该弃权的那 2 条（actual=None）==")
    for kind in KINDS:
        rs = [r for r in rows if r["kind"] == kind and r["actual"] is None]
        print("  %-12s %s" % (kind, " / ".join(r["verdict"] for r in rs)))
    print()

    print("== 我没测什么 ==")
    print("  · 四种组织方式各只有一种措辞；换措辞会怎样没测。")
    print("  · 「闭环」与「强度」我分开测（这一版只测闭环，没加强度词）。")
    print("  · 只两套 doors（左/右、红/蓝）；没加第三套。")
    print(f"  用时 {time.time()-t0:.0f}s")

    with open("_v48_out.json", "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
