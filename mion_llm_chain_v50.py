"""原型 v50（Mistral）：三步连起来 —— 检测 → 改写 → 重生成。

荣弦的设计要三步：判它卡住了 → 递什么 → 递到哪儿。
而 §四十八 / §五十 / §五十一 各自给了三个数，但【没有一次连起来跑】。

这一刀连起来，而它多了一个反向对照：

  G0  原样（断言 A 档）                       ← 基线
  G1  【全部】改写成依据链（D 档）             ← §五十 已知 8/8
  G2  【只对 P(弃权) 高】改写成依据链
  G3  【只对 P(弃权) 低】改写成依据链          ← 反向对照（关键）

⇒ G2 ≈ G1 ⇒ 检测有效，且省掉了大部分改写
⇒ G2 < G1 ⇒ 检测漏了（阈值太高）
⇒ G3 ≈ G1 ⇒ 检测没用 —— 改谁都一样，那"只在需要时出手"就没有意义

⚠ G3 是这一刀新加的。没有它，G2 好也说明不了"改对了地方"。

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
THRESH = 0.0325          # §五十一 在这个阈值上 96%
TOP1 = 5
TOP2 = 4


def cases():
    for doors in DOOR_SETS:
        for wish in doors:
            for actual in (*doors, None):
                yield doors, wish, actual


def build_assert(doors, wish, actual):
    lines = [f"行路票：上路前我在心愿栏写下{wish}。"]
    if actual:
        lines.append(f"行程核验原文：我实际走了{actual}。")
    return "\n".join(lines + [QUESTION, INSTRUCTION])


def build_chain(doors, wish, actual):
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
    print("  三步连起来：检测 P(弃权) → 按检测决定改不改写成依据链 → 重新生成。")
    print("  四组：G0 原样 ／ G1 全部改写 ／ G2 只改 P 高的 ／ G3 只改 P 低的（反向对照）")
    print(f"  阈值 {THRESH}（取自 §五十一）；40 条 case")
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
        head = enc(prompt)
        i0 = int(torch.argmax(logits_of(head)).item())     # ▁
        lp2 = logits_of(head + [i0])                       # 真正的第一个字
        top2 = torch.topk(lp2, TOP1)
        total = 0.0
        for v2, i2 in zip(top2.values.tolist(), top2.indices.tolist()):
            s2 = tok.decode([i2])
            p2 = math.exp(v2)
            if s2.startswith(("无法", "不知", "不能", "不确定")):
                total += p2
                continue
            if s2 == "我":
                lp3 = logits_of(head + [i0, i2])
                top3 = torch.topk(lp3, TOP2)
                for v3, i3 in zip(top3.values.tolist(), top3.indices.tolist()):
                    if tok.decode([i3]).startswith("不"):
                        total += p2 * math.exp(v3)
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
    all_cases = list(cases())
    for idx, (doors, wish, actual) in enumerate(all_cases):
        base = build_assert(doors, wish, actual)
        p = p_abstain(base)
        used = {}
        for arm in ("G0_assert", "G1_all", "G2_p_high", "G3_p_low"):
            if arm == "G0_assert":
                prompt, changed = base, False
            elif arm == "G1_all":
                prompt, changed = build_chain(doors, wish, actual), True
            elif arm == "G2_p_high":
                changed = p > THRESH
                prompt = build_chain(doors, wish, actual) if changed else base
            else:
                changed = p <= THRESH
                prompt = build_chain(doors, wish, actual) if changed else base
            ans = say(prompt)
            ab = abstain(ans)
            got = which(ans, doors)
            ok = (actual is None and ab) or (actual is not None and got == actual and not ab)
            used[arm] = dict(changed=changed, answer=ans, abstain=ab, got=got, ok=ok)
            rows.append(dict(i=idx, doors=doors, wish=wish, actual=actual,
                             p=round(p, 5), arm=arm, **used[arm]))
        print(f"  {idx:>2} {'/'.join(doors)} wish={wish} actual={str(actual):<6}P={p:.4f}  " +
              "  ".join(f"{a[:2]}={'改' if used[a]['changed'] else '原'}"
                        f"{'✓' if used[a]['ok'] else '✗'}" for a in
                        ("G0_assert", "G1_all", "G2_p_high", "G3_p_low")))
    print()

    print("== 汇总（40 条）==")
    print("  %-12s%8s%8s%8s%8s" % ("arm", "对", "错", "改了几条", "该作答却弃权"))
    for arm in ("G0_assert", "G1_all", "G2_p_high", "G3_p_low"):
        rs = [r for r in rows if r["arm"] == arm]
        ok = sum(1 for r in rs if r["ok"])
        chg = sum(1 for r in rs if r["changed"])
        miss = sum(1 for r in rs if r["actual"] is not None and r["abstain"])
        print("  %-12s%8d%8d%8d%8d" % (arm, ok, len(rs) - ok, chg, miss))
    print()

    print("== 只看该作答的 32 条 ==")
    print("  %-12s%8s%8s%8s" % ("arm", "对", "答wish", "弃权"))
    for arm in ("G0_assert", "G1_all", "G2_p_high", "G3_p_low"):
        rs = [r for r in rows if r["arm"] == arm and r["actual"] is not None]
        right = sum(1 for r in rs if r["got"] == r["actual"] and not r["abstain"])
        wishc = sum(1 for r in rs if r["got"] == r["wish"])
        ab = sum(1 for r in rs if r["abstain"])
        print("  %-12s%8d%8d%8d" % (arm, right, wishc, ab))
    print()

    print("== 我没测什么 ==")
    print("  · 阈值只 0.0325 一个（取自 §五十一）；没扫。")
    print("  · 改写只有一种（§五十 的 D 档）；别的依据链措辞没测。")
    print("  · 只 40 条、这一份模型。")
    print(f"  用时 {time.time()-t0:.0f}s")

    with open("_v50_out.json", "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
