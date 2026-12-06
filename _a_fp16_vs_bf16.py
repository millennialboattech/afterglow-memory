# -*- coding: utf-8 -*-
"""A：端到端验证 fp16 是否真的比 bf16 快。

用同一个 Mistral-7B、同一条 prompt、同样 96 个新 token，
分别以 bf16 和 fp16 加载，各跑 3 次，报加载时间与生成时间。

⚠ 只读模型目录，不写任何东西。
"""
import os
import sys
import time

MODEL = r"D:\qcr\EntropyDrivenAI\models"
PROMPT = (
    "你在一座塔里守门。以下是你记得的事：\n\n"
    "雾钟响的时候，要开左门。平时开左门。\n\n"
    "今天很平静。\n\n"
    "现在开哪扇门？只答左或右。"
)
RUNS = 3
MAX_NEW = 96


def main():
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    print("== A · fp16 vs bf16 端到端 ==")
    print(f"  模型 {MODEL}")
    print(f"  prompt {len(PROMPT)} 字符；每次生成 {MAX_NEW} token；各跑 {RUNS} 次")
    print(f"  torch {torch.__version__}")
    print()

    tok = AutoTokenizer.from_pretrained(MODEL, local_files_only=True)
    ids = [tok.bos_token_id] + tok.encode(
        "[INST] " + PROMPT + " [/INST]", add_special_tokens=False)
    x = torch.tensor([ids], device="cuda")

    for name, dtype in (("bfloat16", torch.bfloat16), ("float16", torch.float16)):
        print("=" * 70)
        print(f"### {name}")
        print("=" * 70)

        t0 = time.perf_counter()
        model = AutoModelForCausalLM.from_pretrained(
            MODEL, torch_dtype=dtype, device_map="auto", local_files_only=True)
        model.eval()
        load_s = time.perf_counter() - t0
        print(f"  加载耗时      : {load_s:6.2f} s")

        # 预热一次（不计时）
        with torch.inference_mode():
            _ = model.generate(input_ids=x, attention_mask=torch.ones_like(x),
                               do_sample=False, num_beams=1, max_new_tokens=8,
                               pad_token_id=tok.eos_token_id,
                               temperature=None, top_k=None, top_p=None)
        torch.cuda.synchronize()

        times = []
        texts = []
        for i in range(RUNS):
            torch.cuda.synchronize()
            t = time.perf_counter()
            with torch.inference_mode():
                y = model.generate(input_ids=x, attention_mask=torch.ones_like(x),
                                   do_sample=False, num_beams=1,
                                   max_new_tokens=MAX_NEW,
                                   pad_token_id=tok.eos_token_id,
                                   temperature=None, top_k=None, top_p=None)
            torch.cuda.synchronize()
            dt = time.perf_counter() - t
            times.append(dt)
            n = y.shape[1] - x.shape[1]
            texts.append(tok.decode(y[0, x.shape[1]:], skip_special_tokens=True))
            print(f"  第 {i+1} 次       : {dt:6.2f} s  ({n} token, "
                  f"{dt/max(n,1)*1000:6.1f} ms/token)")

        best = min(times)
        print(f"  最快          : {best:6.2f} s")
        print(f"  输出          : {texts[0][:80]!r}")
        print()

        globals()[f"load_{name}"] = load_s
        globals()[f"best_{name}"] = best

        del model
        torch.cuda.empty_cache()
        time.sleep(1)

    print("=" * 70)
    print("### 对比")
    print("=" * 70)
    lb, lf = load_bfloat16, load_float16
    bb, bf = best_bfloat16, best_float16
    print(f"  {'':<12}{'bf16':>10}{'fp16':>10}{'fp16/bf16':>12}")
    print(f"  {'加载(s)':<12}{lb:>10.2f}{lf:>10.2f}{lf/lb:>12.2f}x")
    print(f"  {'生成(s)':<12}{bb:>10.2f}{bf:>10.2f}{bf/bb:>12.2f}x")
    print()
    if bf < bb * 0.8:
        print(f"  ⇒ fp16 明显更快（{bb/bf:.2f} 倍）")
    elif bf < bb:
        print(f"  ⇒ fp16 略快（{bb/bf:.2f} 倍）")
    else:
        print(f"  ⇒ fp16 没有更快（{bb/bf:.2f} 倍）—— 和矩阵乘的 6.4x 不符，需查原因")


if __name__ == "__main__":
    main()
