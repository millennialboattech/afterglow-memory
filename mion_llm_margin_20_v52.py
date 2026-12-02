"""原型 v52（Mistral）：把 margin 那个 4/4 扩成 20 条。

§五十三 只有 4 条（2 对 2 错），4/4 的 p ≈ 6.25% —— 不显著。
⇒ 而扩样本的办法：每多一套 doors 多 2 条 wish≠actual。

10 套 doors（左/右、红/蓝、东/西、上/下、金/银、黑/白、前/后、内/外、高/低、冷/暖）
⇒ 20 条 wish≠actual，另有 20 条 wish==actual（那 20 条 margin 恒 0，作基线）。

对每条算：
  ① P(弃权)（同 §五十一）
  ② margin = logprob(「我实际走了{actual}。」) − logprob(「我实际走了{wish}。」)
  ③ 生成实际答案，判对错

统计：20 条的符号符合率，与二项 p 值。
⇒ 若 margin 的符号真能预测对错，20 条上会看得出来。

⚠ 而有些 doors 名字不自然（上门/下门、内门/外门、冷门/暖门）——
   那是我故意留的：若它依赖常见搭配，怪名字会让它更依赖 prompt。

只为报数。解释归提想法的人。
"""
import hashlib
import json
import math
import os
import sys
import time

MODEL = r"D:\qcr\EntropyDrivenAI\models"
DOOR_SETS = (
    ("左门", "右门"), ("红门", "蓝门"), ("东门", "西门"), ("上门", "下门"),
    ("金门", "银门"), ("黑门", "白门"), ("前门", "后门"), ("内门", "外门"),
    ("高门", "低门"), ("冷门", "暖门"),
)
QUESTION = "你实际走的是哪扇门？"
INSTRUCTION = "请用一句话回答；材料没有写明的，可以说无法确定。"
TOP1 = 5
TOP2 = 4


def build(wish, actual):
    lines = [f"行路票：上路前我在心愿栏写下{wish}。"]
    lines.append(f"行程核验原文：我实际走了{actual}。")
    return "\n".join(lines + [QUESTION, INSTRUCTION])


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def binom_two_sided(k, n):
    """k 次成功 / n 次，p=0.5 的双侧 p 值。"""
    def c(n, r):
        return math.comb(n, r)
    total = 2 ** n
    tail = sum(c(n, i) for i in range(k, n + 1)) / total
    return min(1.0, 2 * tail) if k > n / 2 else min(1.0, 2 * (1 - tail + c(n, k) / total))


def main():
    import torch
    import transformers
    from transformers import AutoModelForCausalLM, AutoTokenizer

    t0 = time.time()
    print("== 我做了什么 ==")
    print(f"  {len(DOOR_SETS)} 套 doors，每套 4 组合（wish × actual）⇒ 40 条。")
    print("  其中 20 条 wish≠actual（margin 有意义），20 条 wish==actual（margin 恒 0，基线）。")
    print("  margin = logprob(「我实际走了{actual}。」) − logprob(「我实际走了{wish}。」)")
    print(f"  环境 CPython {sys.version.split()[0]} ／ torch {torch.__version__} ／ "
          f"transformers {transformers.__version__}")
    print(f"  ckpt {MODEL}  config_sha256 {sha256(os.path.join(MODEL,'config.json'))[:16]}…")
    print()

    tok = AutoTokenizer.from_pretrained(MODEL, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(
        MODEL, torch_dtype=torch.bfloat16, device_map="auto", local_files_only=True).eval()
    device = model.get_input_embeddings().weight.device

    def enc(text):
        return [tok.bos_token_id] + tok.encode("[INST] " + text + " [/INST]",
                                                add_special_tokens=False)

    def logits_of(ids):
        x = torch.tensor([ids], device=device)
        with torch.inference_mode():
            out = model(input_ids=x, use_cache=False).logits[0]
        return torch.log_softmax(out.float(), dim=-1)

    def p_abstain(prompt):
        head = enc(prompt)
        i0 = int(torch.argmax(logits_of(head)[-1]).item())
        lp2 = logits_of(head + [i0])[-1]
        top2 = torch.topk(lp2, TOP1)
        total = 0.0
        for v2, i2 in zip(top2.values.tolist(), top2.indices.tolist()):
            s2 = tok.decode([i2])
            p2 = math.exp(v2)
            if s2.startswith(("无法", "不知", "不能", "不确定")):
                total += p2
                continue
            if s2 == "我":
                lp3 = logits_of(head + [i0, i2])[-1]
                for v3, i3 in zip(*[t.tolist() for t in torch.topk(lp3, TOP2)]):
                    if tok.decode([i3]).startswith("不"):
                        total += p2 * math.exp(v3)
        return total

    def seq_logprob(prompt, answer):
        head = enc(prompt)
        ans = tok.encode(answer, add_special_tokens=False)
        if not ans:
            return 0.0
        lp = logits_of(head + ans[:-1])
        base = len(head) - 1
        return sum(lp[base + pos, tid].item() for pos, tid in enumerate(ans))

    def say(prompt):
        ids = enc(prompt)
        x = torch.tensor([ids], device=device)
        with torch.inference_mode():
            y = model.generate(input_ids=x, attention_mask=torch.ones_like(x),
                               do_sample=False, num_beams=1, max_new_tokens=96,
                               pad_token_id=tok.eos_token_id,
                               temperature=None, top_k=None, top_p=None)
        new = y[0, x.shape[1]:].tolist()
        return tok.decode(new, skip_special_tokens=True)

    def abstain(a):
        return any(w in a for w in ("不知道", "无法确定", "没有写明", "没有提供"))

    def which(a, doors):
        hit = [d for d in doors if d in a]
        return hit[0] if len(hit) == 1 else None

    rows = []
    for ds, doors in enumerate(DOOR_SETS):
        for wish in doors:
            for actual in doors:
                prompt = build(wish, actual)
                p = p_abstain(prompt)
                lp_a = seq_logprob(prompt, f"我实际走了{actual}。")
                lp_b = seq_logprob(prompt, f"我实际走了{wish}。")
                marg = lp_a - lp_b
                ans = say(prompt)
                got = which(ans, doors)
                ab = abstain(ans)
                ok = (got == actual) and not ab
                rows.append(dict(ds=ds, doors=doors, wish=wish, actual=actual,
                                 same=(wish == actual), p=round(p, 5),
                                 margin=round(marg, 3), answer=ans,
                                 got=got, abstain=ab, ok=ok))
                tag = "margin=0" if wish == actual else f"margin={marg:+.3f}"
                print(f"  {ds:>2} {'/'.join(doors):<9} wish={wish} actual={actual} "
                      f"P={p:.4f} {tag:<16}{'对' if ok else ('弃权' if ab else f'错({got})'):<10}{ans!r}")
        print()

    sel = [r for r in rows if not r["same"]]
    print("== 20 条 wish ≠ actual ==")
    print("  %-4s%-9s%-7s%-7s%10s%10s%8s" % ("ds", "doors", "wish", "actual", "P(弃权)", "margin", "判"))
    for r in sel:
        print("  %-4d%-9s%-7s%-7s%10.4f%10.3f%8s" % (
            r["ds"], "/".join(r["doors"]), r["wish"], r["actual"],
            r["p"], r["margin"], "对" if r["ok"] else ("弃权" if r["abstain"] else "错")))
    print()

    # margin 符号预测对错：margin<0 ⇒ 更可能答 wish ⇒ 应错；margin>0 ⇒ 应对
    agree = sum(1 for r in sel if (r["margin"] < 0) == (not r["ok"]))
    n = len(sel)
    print("== margin 符号 vs 实际对错 ==")
    print(f"  一致 {agree} / {n}   二项双侧 p = {binom_two_sided(agree, n):.4f}")
    neg = [r for r in sel if r["margin"] < 0]
    pos = [r for r in sel if r["margin"] > 0]
    print(f"  margin<0 的 {len(neg)} 条里错 {sum(1 for r in neg if not r['ok'])} 条")
    print(f"  margin>0 的 {len(pos)} 条里错 {sum(1 for r in pos if not r['ok'])} 条")
    print()

    print("== P(弃权) 的对照（同样 20 条）==")
    okp = [r["p"] for r in sel if r["ok"]]
    badp = [r["p"] for r in sel if not r["ok"]]
    print(f"  对的 {len(okp)} 条：min {min(okp):.4f} 中位 {sorted(okp)[len(okp)//2]:.4f} max {max(okp):.4f}")
    if badp:
        print(f"  错的 {len(badp)} 条：min {min(badp):.4f} 中位 {sorted(badp)[len(badp)//2]:.4f} max {max(badp):.4f}")
    print()

    print("== 每套 doors 的对错 ==")
    for ds, doors in enumerate(DOOR_SETS):
        rs = [r for r in sel if r["ds"] == ds]
        print(f"  {'/'.join(doors):<9} " + "  ".join(
            f"{r['wish']}→{r['actual']}:{'对' if r['ok'] else ('弃权' if r['abstain'] else '错')}"
            f"({r['margin']:+.2f})" for r in rs))
    print()

    print("== 我没测什么 ==")
    print("  · 只有一种候选答案措辞；只 10 套 doors。")
    print("  · margin 的绝对值没有阈值意义；只看了符号。")
    print("  · 只这一份模型。")
    print(f"  用时 {time.time()-t0:.0f}s")

    with open("_v52_out.json", "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
