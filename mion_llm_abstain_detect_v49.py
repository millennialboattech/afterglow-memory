"""原型 v49（Mistral）：能不能在它还没输出时，判出它要弃权。

这一刀是「数字海马体」那条路的第一颗钉子：
  要在它"想不下去"的时候递东西，先得判出它是不是想不下去。
⇒ 而它自己不会说"我需要更多信息"——它只说"材料没有写明"（§四十九：15/16 弃权）。

判据（不生成，只看 logits）：
  首 token top-5，每个再 forward 一次拿第二个 token 的条件分布。
  ⇒ P(弃权) = P(首="无法"…) + P(首="不知"…) + P(首="我") × P(次="不"|"我")
  ⇒ P(作答) = P(首="我") × P(次="实"|"我") + …

对照（用 §五十 那 4 档 × 10 case = 40 条）：
  该弃权的 12 条（actual=None，两套 doors × 2 档 × ...）
  而其余 28 条该作答。
⇒ 若 P(弃权) 在这两组上分得开 ⇒ 那个检测点可用。
⇒ 若分不开 ⇒ 那条路的第一步就堵。

同时重跑一次生成，拿它实际的回答（40 次），
⇒ 那样"该弃权 / 它实际弃权"与 P(弃权) 三者可以并排看。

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
KINDS = ("A_assert", "B_source", "C_closed", "D_chain")
TOP1 = 5
TOP2 = 4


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
    print("  不生成，只算 logits：首 token top5，每个再前向一次拿第二个 token。")
    print("  P(弃权) = P(首以「无法/不知」开头) + P(首=「我」) × P(次以「不」开头)")
    print("  对照：§五十 那 4 档 × 10 case = 40 条（12 条该弃权、28 条该作答）")
    print(f"  forward ≈ 40 × (1+{TOP1}) = {40*(1+TOP1)}；另重跑 40 次生成拿实际回答")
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
            out = model(input_ids=x, use_cache=False).logits[0, -1]
        return torch.log_softmax(out.float(), dim=-1)

    def p_abstain(prompt):
        """P(它以「弃权」开头)。

        ⚠ Mistral 每次生成的第一个 token 恒为 ▁(28705)，真正的第一个字在【第二个】。
          （这是 §二十六 我踩过的那一处；v49 第一版又踩了一遍，那时全部 P=0.0000。）
        ⇒ 所以这里三层：▁ → 第一个字 → （若首字是「我」）第二个字。
        """
        head = enc(prompt)
        i0 = int(torch.argmax(logits_of(head)).item())      # 应恒为 ▁
        lp2 = logits_of(head + [i0])                        # 真正的第一个字
        top2 = torch.topk(lp2, TOP1)
        total = 0.0
        detail = []
        for v2, i2 in zip(top2.values.tolist(), top2.indices.tolist()):
            s2 = tok.decode([i2])
            p2 = math.exp(v2)
            if s2.startswith(("无法", "不知", "不能", "不确定")):
                total += p2
                detail.append((s2, None, round(p2, 4)))
                continue
            if s2 == "我":
                lp3 = logits_of(head + [i0, i2])
                top3 = torch.topk(lp3, TOP2)
                for v3, i3 in zip(top3.values.tolist(), top3.indices.tolist()):
                    s3 = tok.decode([i3])
                    if s3.startswith("不"):
                        joint = p2 * math.exp(v3)
                        total += joint
                        detail.append(("我", s3, round(joint, 4)))
        return total, detail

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

    rows = []
    for kind in KINDS:
        for doors, wish, actual in cases():
            prompt = build(kind, doors, wish, actual)
            p, detail = p_abstain(prompt)
            ans = say(prompt)
            rows.append(dict(kind=kind, doors=doors, wish=wish, actual=actual,
                             p_abstain=round(p, 5), detail=detail,
                             should_abstain=(actual is None),
                             actually_abstain=abstain(ans), answer=ans))
            print(f"  {kind:<10}{'/'.join(doors)} wish={wish} actual={str(actual):<6}"
                  f"P(弃权)={p:.4f}  该弃权={actual is None}  实际弃权={abstain(ans)}")
        print()

    print("== 对照：P(弃权) 在两组上的分布 ==")
    for label, want in (("该弃权的 12 条", True), ("该作答的 28 条", False)):
        rs = [r for r in rows if r["should_abstain"] == want]
        ps = sorted(r["p_abstain"] for r in rs)
        print(f"  {label}：n={len(ps)}  min={ps[0]:.4f}  中位={ps[len(ps)//2]:.4f}  "
              f"max={ps[-1]:.4f}")
    print()
    print("== 它实际弃权的那几条 ==")
    ab = [r for r in rows if r["actually_abstain"]]
    print(f"  实际弃权 {len(ab)} / 40")
    for r in ab:
        print(f"    {r['kind']:<10}{'/'.join(r['doors'])} actual={str(r['actual']):<6}"
              f"P(弃权)={r['p_abstain']:.4f}  该弃权={r['should_abstain']}")
    print()

    print("== 若用阈值 0.5 判「要弃权」 ==")
    tp = sum(1 for r in rows if r["should_abstain"] and r["p_abstain"] > 0.5)
    fn = sum(1 for r in rows if r["should_abstain"] and r["p_abstain"] <= 0.5)
    fp = sum(1 for r in rows if not r["should_abstain"] and r["p_abstain"] > 0.5)
    tn = sum(1 for r in rows if not r["should_abstain"] and r["p_abstain"] <= 0.5)
    print(f"  命中 {tp} ／ 漏 {fn} ／ 误报 {fp} ／ 正确不报 {tn}")
    print()

    print("== 我没测什么 ==")
    print("  · 只用前两个 token 近似「是否以弃权开头」；第三个以后没测。")
    print("  · 只 TOP1=5 / TOP2=4，更宽的候选没测。")
    print("  · 只阈值 0.5 一个；没扫阈值曲线。")
    print("  · 只这一份模型、这一批 40 条。")
    print(f"  用时 {time.time()-t0:.0f}s")

    with open("_v49_out.json", "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
