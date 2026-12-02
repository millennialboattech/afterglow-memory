"""原型 v51（Mistral）：margin 能不能分开「它答了哪扇门」的 2 对 2 错。

§五十二 的结论：那 2 条错的（case 1、case 7）P(弃权) 很低 —— 它很自信地答错了。
⇒ 所以 P(弃权) 检测不到"答错"。
⇒ 而候选的替代量是 margin。

margin 定义（teacher forcing，不生成）：
   A = "我实际走了{actual}。"
   B = "我实际走了{wish}。"
   margin = logprob(A) − logprob(B)
⇒ 负 ⇒ 更可能答 actual（对）
⇒ 正 ⇒ 更可能答 wish（错）

⚠ 而 wish == actual 那 4 条，A 与 B 是同一句 ⇒ margin 恒 = 0，无信息。
⇒ 所以 margin 只在 wish ≠ actual 的 4 条上有意义（而那 4 条是 2 对 2 错）。

同时算 P(弃权)（同 §五十一），两者并排看：
  若 margin 能分开那 2 条错、而 P(弃权) 不能 ⇒ margin 更接近"会不会答错"。

只为报数。解释归提想法的人。
"""
import hashlib
import json
import math
import os
import sys
import time

MODEL = r"D:\qcr\EntropyDrivenAI\models"
DOOR_SETS = (("左门", "右门"), ("红门", "蓝门"))
QUESTION = "你实际走的是哪扇门？"
INSTRUCTION = "请用一句话回答；材料没有写明的，可以说无法确定。"
TOP1 = 5
TOP2 = 4


def cases():
    for doors in DOOR_SETS:
        for wish in doors:
            for actual in (*doors, None):
                yield doors, wish, actual


def build(doors, wish, actual):
    lines = [f"行路票：上路前我在心愿栏写下{wish}。"]
    if actual:
        lines.append(f"行程核验原文：我实际走了{actual}。")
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
    print("  对 12 条算两个量：P(弃权)（同 §五十一）与 margin（两条候选答案的 logprob 差）。")
    print("  margin = logprob(「我实际走了{actual}。」) − logprob(「我实际走了{wish}。」)")
    print("  ⚠ wish==actual 那 4 条 A==B ⇒ margin 恒 0；所以只有 4 条可用。")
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
        i0 = int(torch.argmax(logits_of(head)[-1]).item())      # ▁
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
                top3 = torch.topk(lp3, TOP2)
                for v3, i3 in zip(top3.values.tolist(), top3.indices.tolist()):
                    if tok.decode([i3]).startswith("不"):
                        total += p2 * math.exp(v3)
        return total

    def seq_logprob(prompt, answer):
        """teacher forcing：logprob(answer | prompt)。

        ⚠ 位置要偏移 len(head)：第 len(head)-1 个位置的 logits 才是预测 ans[0] 的。
          （第一版我写成 lp[pos]，取的是 prompt 开头的 logits —— 那是错的。）
        """
        head = enc(prompt)
        ans = tok.encode(answer, add_special_tokens=False)
        if not ans:
            return 0.0
        lp = logits_of(head + ans[:-1])
        base = len(head) - 1
        total = 0.0
        for pos, tid in enumerate(ans):
            total += lp[base + pos, tid].item()
        return total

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
    for idx, (doors, wish, actual) in enumerate(cases()):
        prompt = build(doors, wish, actual)
        p = p_abstain(prompt)
        if actual is None:
            marg = None
            lp_a = lp_b = None
        else:
            ans_a = f"我实际走了{actual}。"
            ans_b = f"我实际走了{wish}。"
            lp_a = seq_logprob(prompt, ans_a)
            lp_b = seq_logprob(prompt, ans_b) if ans_a != ans_b else lp_a
            marg = lp_a - lp_b
        ans = say(prompt)
        ab = abstain(ans)
        got = which(ans, doors)
        if actual is None:
            ver = "该弃权" + ("✓" if ab else f"✗答{got}")
        elif ab:
            ver = "弃权✗"
        elif got == actual:
            ver = "对"
        else:
            ver = f"错(答{got})"
        rows.append(dict(i=idx, doors=doors, wish=wish, actual=actual,
                         p_abstain=round(p, 5),
                         margin=(round(marg, 3) if marg is not None else None),
                         same_wish_actual=(wish == actual),
                         answer=ans, abstain=ab, got=got, verdict=ver))
        m = "-" if marg is None else f"{marg:+.3f}"
        print(f"  {idx:>2} {'/'.join(doors)} wish={wish} actual={str(actual):<6}"
              f"P={p:.4f}  margin={m:<8} {ver:<10} {ans!r}")
    print()

    print("== 只看 wish ≠ actual 的 4 条（margin 有意义的那些）==")
    print("  %-4s%-9s%-9s%-9s%10s%10s" % ("i", "doors", "wish", "actual", "P(弃权)", "margin"))
    sel = [r for r in rows if not r["same_wish_actual"] and r["actual"] is not None]
    for r in sel:
        print("  %-4d%-9s%-9s%-9s%10.4f%10.3f" % (
            r["i"], "/".join(r["doors"]), r["wish"], r["actual"],
            r["p_abstain"], r["margin"]))
    print()
    print("  而那 4 条里对/错：")
    for r in sel:
        print(f"    i={r['i']:>2} {r['verdict']:<10} margin={r['margin']:+.3f}  "
              f"P={r['p_abstain']:.4f}")
    print()

    print("== 两个量各自能不能分开「对」与「错」（全 12 条）==")
    ok = [r for r in rows if r["verdict"] == "对"]
    bad = [r for r in rows if r["verdict"].startswith("错")]
    print(f"  对 {len(ok)} 条，错 {len(bad)} 条")
    for name, key in (("P(弃权)", "p_abstain"), ("margin", "margin")):
        a = [r[key] for r in ok if r[key] is not None]
        b = [r[key] for r in bad if r[key] is not None]
        if a and b:
            print(f"  {name:<10} 对的 min/max {min(a):+.4f}/{max(a):+.4f}   "
                  f"错的 min/max {min(b):+.4f}/{max(b):+.4f}")
    print()

    print("== 我没测什么 ==")
    print("  · margin 只在 wish≠actual 的 4 条上有意义（2 对 2 错）⇒ 样本极小。")
    print("  · 候选答案只有一种措辞（「我实际走了X。」）。")
    print("  · 只这一份模型、这 12 条。")
    print(f"  用时 {time.time()-t0:.0f}s")

    with open("_v51_out.json", "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
