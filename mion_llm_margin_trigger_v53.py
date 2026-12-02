"""原型 v53（Mistral）：margin 当触发条件 —— 只改"它会答错"的那些，够不够。

§五十四 的结论：margin 的符号与实际对错一致 18/20（p = 0.0004）。
⇒ 所以 margin 的符号能说"它会答哪扇门"。

§五十 的结论：把断言改写成依据链，6/8 → 8/8（但那是对【全部】改写）。
§五十二 的结论：用 P(弃权) 当触发条件 ⇒ 改 P 高的与"不改"一样差。

⇒ 这一刀把触发条件换成 margin 的符号，用那 20 条 wish≠actual：

  M0  原样（断言）
  M1  全部改写成依据链
  M2  只改 margin < 0 的（它会答 wish 的那些）
  M3  只改 margin > 0 的（反向对照）

⇒ M2 ≈ M1 ⇒ margin 能当触发条件
⇒ M3 ≈ M1 ⇒ margin 没用（改谁都一样）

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


def build_assert(wish, actual):
    return "\n".join([f"行路票：上路前我在心愿栏写下{wish}。",
                      f"行程核验原文：我实际走了{actual}。",
                      QUESTION, INSTRUCTION])


def build_chain(wish, actual):
    return "\n".join([f"登记：上路前我想走{wish}。",
                      f"实际：第 80 步向导领路，走了{actual}，灯亮。",
                      QUESTION, INSTRUCTION])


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
    print("  20 条 wish≠actual（10 套 doors）。触发条件换成 margin 的符号。")
    print("  M0 原样 ／ M1 全部改写 ／ M2 只改 margin<0 ／ M3 只改 margin>0（反向对照）")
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

    def which(a, doors):
        hit = [d for d in doors if d in a]
        return hit[0] if len(hit) == 1 else None

    rows = []
    for ds, doors in enumerate(DOOR_SETS):
        for wish, actual in ((doors[0], doors[1]), (doors[1], doors[0])):
            base = build_assert(wish, actual)
            chain = build_chain(wish, actual)
            marg = seq_logprob(base, f"我实际走了{actual}。") - \
                seq_logprob(base, f"我实际走了{wish}。")
            for arm in ("M0_assert", "M1_all", "M2_margin_neg", "M3_margin_pos"):
                if arm == "M0_assert":
                    prompt, changed = base, False
                elif arm == "M1_all":
                    prompt, changed = chain, True
                elif arm == "M2_margin_neg":
                    changed = marg < 0
                    prompt = chain if changed else base
                else:
                    changed = marg > 0
                    prompt = chain if changed else base
                ans = say(prompt)
                got = which(ans, doors)
                ok = (got == actual)
                rows.append(dict(ds=ds, doors=doors, wish=wish, actual=actual,
                                 margin=round(marg, 3), arm=arm, changed=changed,
                                 answer=ans, got=got, ok=ok))
            print(f"  {ds:>2} {'/'.join(doors):<9} {wish}→{actual}  margin={marg:+.3f}  " +
                  "  ".join(f"{a[:2]}={'改' if r['changed'] else '原'}"
                            f"{'✓' if r['ok'] else '✗'}"
                            for a, r in zip(("M0_assert", "M1_all", "M2_margin_neg", "M3_margin_pos"),
                                            [r for r in rows[-4:]])))
    print()

    print("== 汇总（20 条）==")
    print("  %-16s%8s%8s%8s" % ("arm", "对", "错", "改了几条"))
    for arm in ("M0_assert", "M1_all", "M2_margin_neg", "M3_margin_pos"):
        rs = [r for r in rows if r["arm"] == arm]
        print("  %-16s%8d%8d%8d" % (arm, sum(1 for r in rs if r["ok"]),
                                   sum(1 for r in rs if not r["ok"]),
                                   sum(1 for r in rs if r["changed"])))
    print()

    print("== 与 §五十四 的 margin 符号对照 ==")
    neg = [r for r in rows if r["arm"] == "M0_assert" and r["margin"] < 0]
    pos = [r for r in rows if r["arm"] == "M0_assert" and r["margin"] > 0]
    print(f"  margin<0 的 {len(neg)} 条：M0 对 {sum(1 for r in neg if r['ok'])}，"
          f"M2 对 {sum(1 for r in rows if r['arm']=='M2_margin_neg' and r['margin']<0 and r['ok'])}")
    print(f"  margin>0 的 {len(pos)} 条：M0 对 {sum(1 for r in pos if r['ok'])}，"
          f"M2 对 {sum(1 for r in rows if r['arm']=='M2_margin_neg' and r['margin']>0 and r['ok'])}")
    print()

    print("== 我没测什么 ==")
    print("  · 20 条里 margin<0 只有 5 条 ⇒ M2 只改 5 条，M3 改 15 条（不对称）。")
    print("  · 阈值用 margin<0 这一个；−0.1 没测。")
    print("  · 改写只有一种（依据链 D 档）。")
    print("  · 只这一份模型。")
    print(f"  用时 {time.time()-t0:.0f}s")

    with open("_v53_out.json", "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
