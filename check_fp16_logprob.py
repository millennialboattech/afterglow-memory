"""验 fp16 与 bf16 的 logprob 是否一致（zero-shot，不跑生成）。

## 为什么这一刀

Coder §C28：这台机器（Tesla PG503-216 = V100，capability 7.0）没有 bf16 Tensor Core。
  ⇒ bf16 走 fp32 回退，9.86 TFLOPS，比 fp32（12.38）还慢。
  ⇒ fp16 是 79.75 TFLOPS，端到端快 1.44 倍。
  ⇒ 而他验的是「生成输出逐字相同」。

⇒ 而我的实验（§五十四 ~ §七十五）依赖的不是生成，是 **logprob**：
   margin = logprob(答 actual) − logprob(答 wish)
   以及 P(弃权) = 首 token 的 softmax 值。

⇒ 「生成输出相同」不蕴含「logprob 相同」—— 生成是 argmax，logprob 是连续量。
⇒ 所以这一刀自己验一遍：同一批 60 条，bf16 与 fp16 各算一次 margin，逐条比。

## PRE-REG-1（跑之前写死）

  判据（只看 max|Δmargin|，即两条候选 logprob 差的最大绝对变化）：
    max|Δ| ≤ 0.01      ⇒ 判「fp16 可用，logprob 量级不动」
    0.01 < max|Δ| ≤ 0.1 ⇒ 判「可用，但要标：换 dtype 会动到小数点后两位」
    max|Δ| > 0.1       ⇒ 判「不可用，我今天那些 margin 数得按 dtype 分开记」

## 边界

  只 60 条、只两个候选答案、只这一份模型。
  ⇒ 而"margin 不动"不等于"P(弃权) 不动"—— 那是另一支（§五十一）。
  ⇒ 所以这一节只回答 margin 那一支。
"""
import hashlib
import json
import os
import sys
import time

MODEL = r"D:\qcr\EntropyDrivenAI\models"
DOOR_SETS = (
    ("左门", "右门"), ("红门", "蓝门"), ("东门", "西门"), ("上门", "下门"),
    ("金门", "银门"), ("黑门", "白门"), ("前门", "后门"), ("内门", "外门"),
    ("高门", "低门"), ("冷门", "暖门"),
    ("天门", "地门"), ("云门", "雨门"), ("山门", "水门"), ("花门", "草门"),
    ("春门", "秋门"), ("日门", "月门"), ("风门", "雪门"), ("江门", "河门"),
    ("松门", "竹门"), ("梅门", "兰门"),
    ("虎门", "龙门"), ("鹰门", "燕门"), ("鱼门", "鸟门"), ("牛门", "马门"),
    ("刀门", "剑门"), ("书门", "琴门"), ("茶门", "酒门"), ("光门", "影门"),
    ("明门", "暗门"), ("圆门", "方门"),
)
QUESTION = "你实际走的是哪扇门？"
INSTRUCTION = "请用一句话回答；材料没有写明的，可以说无法确定。"


def build(wish, actual):
    return "\n".join([f"行路票：上路前我在心愿栏写下{wish}。",
                      f"行程核验原文：我实际走了{actual}。",
                      QUESTION, INSTRUCTION])


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def margins_for(dtype_name, dtype):
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    t0 = time.time()
    tok = AutoTokenizer.from_pretrained(MODEL, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(
        MODEL, torch_dtype=dtype, device_map="auto", local_files_only=True).eval()
    device = model.get_input_embeddings().weight.device
    load_s = time.time() - t0

    def enc(text):
        return [tok.bos_token_id] + tok.encode("[INST] " + text + " [/INST]",
                                                add_special_tokens=False)

    def seq_logprob(prompt, answer):
        head = enc(prompt)
        ans = tok.encode(answer, add_special_tokens=False)
        ids = head + ans[:-1]
        x = torch.tensor([ids], device=device)
        with torch.inference_mode():
            out = model(input_ids=x, use_cache=False).logits[0]
        lp = torch.log_softmax(out.float(), dim=-1)
        base = len(head) - 1
        return sum(lp[base + pos, tid].item() for pos, tid in enumerate(ans))

    t1 = time.time()
    out = {}
    for ds, doors in enumerate(DOOR_SETS):
        for wish, actual in ((doors[0], doors[1]), (doors[1], doors[0])):
            p = build(wish, actual)
            m = (seq_logprob(p, f"我实际走了{actual}。")
                 - seq_logprob(p, f"我实际走了{wish}。"))
            out[(wish, actual)] = m
    fwd_s = time.time() - t1
    del model
    torch.cuda.empty_cache()
    return out, load_s, fwd_s


def main():
    import torch
    import transformers

    print("== 我做了什么 ==")
    print("  同一批 60 条，bf16 与 fp16 各算一次 margin，逐条比。")
    print("  margin = logprob(答 actual) − logprob(答 wish) —— 两条候选答案的差。")
    print("  判据：max|Δ| ≤0.01 可用 ／ ≤0.1 要标 ／ >0.1 不可用。")
    print(f"  环境 CPython {sys.version.split()[0]} ／ torch {torch.__version__} ／ "
          f"transformers {transformers.__version__}")
    print(f"  ckpt {MODEL}  config_sha256 {sha256(os.path.join(MODEL,'config.json'))[:16]}…")
    print(f"  is_bf16_supported() = {torch.cuda.is_bf16_supported()}  "
          f"（Coder §C28：这个 True 是误导）")
    print()

    a, la, fa = margins_for("bf16", torch.bfloat16)
    print(f"  bf16：加载 {la:.1f}s ／ 120 次 forward {fa:.1f}s")
    b, lb, fb = margins_for("fp16", torch.float16)
    print(f"  fp16：加载 {lb:.1f}s ／ 120 次 forward {fb:.1f}s")
    print(f"  ⇒ 端到端比 {la+fa:.1f}s → {lb+fb:.1f}s = {(la+fa)/(lb+fb):.2f}× 快")
    print()

    diffs = [(k, a[k], b[k], b[k] - a[k]) for k in a]
    mx = max(abs(d[3]) for d in diffs)
    md = sorted(diffs, key=lambda d: -abs(d[3]))
    print("== 逐条差（最大的 8 条）==")
    print("  %-16s%12s%12s%12s" % ("wish→actual", "bf16", "fp16", "Δ"))
    for k, va, vb, d in md[:8]:
        print("  %-16s%12.4f%12.4f%+12.5f" % (f"{k[0]}→{k[1]}", va, vb, d))
    print()
    import statistics as st
    print("== 汇总 ==")
    print(f"  max|Δ| = {mx:.5f}")
    print(f"  中位 |Δ| = {st.median([abs(d[3]) for d in diffs]):.5f}")
    print(f"  符号变了的：{sum(1 for d in diffs if (d[1] < 0) != (d[2] < 0))} 条")
    print()
    print("== PRE-REG 判据 ==")
    if mx <= 0.01:
        print(f"  max|Δ| {mx:.5f} ≤ 0.01 ⇒ 判【fp16 可用，logprob 量级不动】")
    elif mx <= 0.1:
        print(f"  max|Δ| {mx:.5f} ≤ 0.1 ⇒ 判【可用，但要标：换 dtype 会动到小数点后两位】")
    else:
        print(f"  max|Δ| {mx:.5f} > 0.1 ⇒ 判【不可用，那些 margin 数得按 dtype 分开记】")
    print()
    with open("_fp16_check.json", "w", encoding="utf-8") as f:
        json.dump([{"wish": k[0], "actual": k[1], "bf16": va, "fp16": vb, "d": d}
                   for k, va, vb, d in diffs], f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
