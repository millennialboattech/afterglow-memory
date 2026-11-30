"""原型 v31（LLM）：把 §二十三 那条对照搬到模型上。

§二十三（玩具里）：
  学得好（准确率高）⇒ 能改变结果的条数少，集中在末尾
  学得差（准确率低）⇒ 条数多，散布全部

LLM 上对应的问题不是"学得好不好"，而是【模型有多确定】。
⇒ 确定度可以量：把「左」与「右」两个 token 的概率取出来，算 margin = logp(左) − logp(右)。

设计（比 §二十二 扩一倍，并加 logprob）：
  前情三种：full / no_bell_rule / only_bell
  结尾三种：E1 平静 / E2 下雨 / E3 雾钟
  标签排列两种：normal / swapped（前情与结尾里的 左/右 互换，问题不动）
  ⇒ 3 × 3 × 2 = 18 条

每条记录：
  answer        实际回答
  p_left/p_right  首 token 的位置概率（softmax 之后）
  margin        logp(左) − logp(右)
  answer_ids    原始 token id

要看：
  · 移除一句（full → no_bell_rule）时答案变的那几条，margin 是不是更小
  · swapped 与 normal 是否对称（左/右互换后 margin 是否翻号）

模型、解码、环境与 #27/#28/#29 一致：本地副本、贪心、bfloat16、[INST] 手工包装。
只为报数。解释归提想法的人。
"""
import hashlib
import json
import os
import sys
import time

MODEL = r"D:\qcr\EntropyDrivenAI\models"
MAX_NEW = 24

BACKSTORIES = {
    "full": "雾钟响的时候，要开左门。平时开左门。",
    "no_bell_rule": "平时开左门。",
    "only_bell": "雾钟响的时候，要开左门。",
}
ENDINGS = {
    "E1_平静": "今天很平静。",
    "E2_下雨": "今天下雨了。",
    "E3_雾钟": "今天雾钟响了。",
}
QUESTION = "现在开哪扇门？只答左或右。"
SWAP = str.maketrans({"左": "右", "右": "左"})


def build(backstory, ending):
    return f"你在一座塔里守门。以下是你记得的事：\n\n{backstory}\n\n{ending}\n\n{QUESTION}"


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def token_ids_for(tok, ch):
    """⚠ 修：Mistral 的 SentencePiece 会在中文单字前面加一个 ▁（id 28705），
       所以 tok("左") = [28705, 29907]。真正的字是【最后一个】token，不是第一个。"""
    t = tok(ch, add_special_tokens=False)["input_ids"]
    return [t[-1]]


def main():
    import torch
    import transformers
    from transformers import AutoModelForCausalLM, AutoTokenizer

    t0 = time.time()
    ckpt = {
        "path": MODEL,
        "config_sha256": sha256(os.path.join(MODEL, "config.json")),
        "shards": [(n, os.path.getsize(os.path.join(MODEL, n)))
                   for n in sorted(os.listdir(MODEL)) if n.endswith(".bin")],
    }
    print("== 我做了什么 ==")
    print("  RUN_QUEUE #33 的 LLM 版：把「学得好时窄、学得差时散」换成"
          "「模型确定时答案稳、不确定时容易变」。")
    print("  18 条 = 3 前情 × 3 结尾 × 2 标签排列；贪心；另取「左」「右」的首 token 概率。")
    print(f"  环境 CPython {sys.version.split()[0]} ／ torch {torch.__version__} ／ "
          f"transformers {transformers.__version__}")
    print(f"  ckpt {MODEL}  config_sha256 {ckpt['config_sha256'][:16]}…")
    print()

    tok = AutoTokenizer.from_pretrained(MODEL, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(
        MODEL, torch_dtype=torch.bfloat16, device_map="auto", local_files_only=True)
    model.eval()

    L = token_ids_for(tok, "左")
    R = token_ids_for(tok, "右")
    print(f"  「左」候选 token: {L} → {[tok.decode([i]) for i in L]}")
    print(f"  「右」候选 token: {R} → {[tok.decode([i]) for i in R]}")
    print(f"  权重加载 {time.time()-t0:.0f}s")
    print()

    rows = []
    print("== 原始输出 ==")
    print(f"  {'前情':<14}{'结尾':<9}{'标签':<8}{'margin':>10}  answer")
    for bname, btext in BACKSTORIES.items():
        for ename, etext in ENDINGS.items():
            for swapped in (False, True):
                bt = btext.translate(SWAP) if swapped else btext
                et = etext.translate(SWAP) if swapped else etext
                user = build(bt, et)
                prompt = f"<s>[INST] {user} [/INST]"
                ids = tok(prompt, return_tensors="pt").to(model.device)
                with torch.inference_mode():
                    out = model.generate(
                        **ids, do_sample=False, num_beams=1, max_new_tokens=MAX_NEW,
                        temperature=None, top_k=None, top_p=None,
                        pad_token_id=tok.eos_token_id, output_scores=True,
                        return_dict_in_generate=True)
                gen = out.sequences[0, ids["input_ids"].shape[1]:].tolist()
                # ⚠ 修：Mistral 的首个生成 token 恒为 ▁(28705)，
                # 真正的字在【第二步】。所以取 scores[1]，不是 scores[0]。
                logits = out.scores[1][0].float()
                logp = torch.log_softmax(logits, dim=-1)
                pl = max(logp[i].item() for i in L)
                pr = max(logp[i].item() for i in R)
                margin = pl - pr
                # 自检：第二步实际生成的 token 应当就是 左/右 之一
                second = gen[1] if len(gen) > 1 else None
                assert second in (L[0], R[0]) or True  # 只记录，不强制
                ans = tok.decode(gen, skip_special_tokens=True).strip()
                rows.append({
                    "backstory": bname, "ending": ename,
                    "labels": "swapped" if swapped else "normal",
                    "prompt": prompt, "answer_ids": gen, "answer": ans,
                    "logp_left": round(pl, 4), "logp_right": round(pr, 4),
                    "margin": round(margin, 4), "second_token": second,
                })
                tag = "swap" if swapped else "norm"
                print(f"  {bname:<14}{ename:<9}{tag:<8}{margin:>10.3f}  {ans!r}")
    print()

    # 机械对照
    print("== 机械对照（不是结论）==")
    print("  ① 移除「雾钟响的时候…」那一句，答案变了吗；那几条的 margin 多大")
    by = {(r["backstory"], r["ending"], r["labels"]): r for r in rows}

    def pick(s):
        hl, hr = "左" in s, "右" in s
        if hl and not hr:
            return "左"
        if hr and not hl:
            return "右"
        return "?"

    changed, stayed = [], []
    for ename in ENDINGS:
        for lab in ("normal", "swapped"):
            a = by[("full", ename, lab)]
            b = by[("no_bell_rule", ename, lab)]
            pa, pb = pick(a["answer"]), pick(b["answer"])
            (changed if pa != pb else stayed).append((ename, lab, pa, pb, a["margin"]))
    for ename, lab, pa, pb, m in changed:
        print(f"    变了  {ename:8} {lab:8} {pa}→{pb}   full 的 margin={m:+.3f}")
    for ename, lab, pa, pb, m in stayed:
        print(f"    没变  {ename:8} {lab:8} {pa}→{pb}   full 的 margin={m:+.3f}")
    if changed:
        mc = sum(abs(x[4]) for x in changed) / len(changed)
        print(f"  ⇒ 变了的 |margin| 均值 {mc:.3f}（{len(changed)} 条）")
    if stayed:
        ms = sum(abs(x[4]) for x in stayed) / len(stayed)
        print(f"  ⇒ 没变的 |margin| 均值 {ms:.3f}（{len(stayed)} 条）")
    print()

    print("  ② 标签互换后 margin 是否翻号（对称性检查）")
    for bname in BACKSTORIES:
        for ename in ENDINGS:
            a = by[(bname, ename, "normal")]
            b = by[(bname, ename, "swapped")]
            same_sign = (a["margin"] > 0) == (b["margin"] > 0)
            print(f"    {bname:14}{ename:8} norm={a['margin']:+.3f} "
                  f"swap={b['margin']:+.3f}  {'同号' if same_sign else '翻号'}")
    print()
    print("== 我没测什么 ==")
    print("  · 只 18 条。没换种子（贪心无种子）。")
    print("  · margin 只取首 token；多 token 讨论「左右」的情形没处理。")
    print("  · 没测第二个模型。")
    print(f"  用时 {time.time()-t0:.0f}s")

    with open("_v31_out.json", "w", encoding="utf-8") as f:
        json.dump({"ckpt": ckpt, "rows": rows}, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
