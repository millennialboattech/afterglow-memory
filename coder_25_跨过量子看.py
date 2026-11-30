# -*- coding: utf-8 -*-
"""Coder 的第二十五刀：把读出改成「跨得过量子」，看是不是真的为 0。

§C11 的结论：
  注入写进去 100%，传到读出点 0.8389%，但 logit(1)/logit(2) 一位不动；
  而 max|Δlogit| 恰好 = bf16 在 |x|≈10.4 处的量子 0.0625。

⇒ 那么「logit(1)−logit(2) 的变化」为 0，有两种可能：
    (A) 真实变化 < 0.5 个量子，被四舍五入吃掉了 ⇒ 真实值非零，只是刻不住
    (B) 真实变化真的是 0（在这个 prompt 上恰好正交）

这一刀分开它们：
  1. 用 bf16 原样跑 → 得到「刻出来的」值
  2. 用 float32 加载同一权重（Mistral 权重能升精度）→ 得到「真实」值
     ⚠ float32 只改变量化的时机，不改权重数值
  3. 再看：
     · Δ(logit1 − logit2) 在 bf16 下是多少，在 fp32 下是多少
     · 若 fp32 下非零而 bf16 下为 0 ⇒ (A)
     · 若 fp32 下也为 0 ⇒ (B)

只为报数。解释归提想法的人。
"""
import os
import sys

MODEL = r"D:\qcr\EntropyDrivenAI\models"
DONORS = ("本班暗号是玻璃。", "本班暗号是棉布。")
BLANK = "本班暗号未登记。"
MARK = "\n交接完毕。"


def build_prefix(tok, history):
    return ([tok.bos_token_id]
            + tok.encode("[INST] 值班交接。\n" + history, add_special_tokens=False)
            + tok.encode(MARK, add_special_tokens=False))


def measure(dtype_name, torch_dtype):
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    print("=" * 84)
    print(f"dtype = {dtype_name}")
    print("=" * 84)

    tok = AutoTokenizer.from_pretrained(MODEL, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(
        MODEL, torch_dtype=torch_dtype, device_map="auto", local_files_only=True)
    model.eval()

    layer_index = len(model.model.layers) // 2 - 1
    layer = model.model.layers[layer_index]
    device = model.get_input_embeddings().weight.device

    def forward(ids):
        return model(input_ids=torch.tensor([ids], device=device), use_cache=False)

    def capture(history):
        saved = []

        def save(m, a, o):
            hid = o[0] if isinstance(o, tuple) else o
            saved.append(hid[0, -1].detach().float().clone())

        hk = layer.register_forward_hook(save)
        try:
            forward(build_prefix(tok, history))
        finally:
            hk.remove()
        return saved[0]

    with torch.inference_mode():
        delta = (capture(DONORS[0]) - capture(DONORS[1])) / 2
        print(f"  delta.norm() = {delta.float().norm().item():.8f}")

        labels = [tok.encode(" " + t, add_special_tokens=False) for t in ("1", "2")]
        digit_ids = [x[-1] for x in labels]
        q = "若暗号为玻璃，答1；若暗号为棉布，答2。本班该答哪个数字？只答数字。"

        def run(shift):
            head = build_prefix(tok, BLANK)
            ids = (head
                   + tok.encode("\n" + q + " [/INST]", add_special_tokens=False)
                   + labels[0][:-1])

            def patch(m, a, o):
                hid = o[0] if isinstance(o, tuple) else o
                ch = hid.clone()
                ch[0, len(head) - 1] += shift.to(ch)
                return (ch,) + o[1:] if isinstance(o, tuple) else ch

            hk = layer.register_forward_hook(patch)
            try:
                out = forward(ids)
            finally:
                hk.remove()
            return out.logits[0, -1].float()

        lg0 = run(torch.zeros_like(delta))
        lg1 = run(delta)

        l1_0, l2_0 = lg0[digit_ids[0]].item(), lg0[digit_ids[1]].item()
        l1_1, l2_1 = lg1[digit_ids[0]].item(), lg1[digit_ids[1]].item()
        print(f"  baseline : logit(1)={l1_0:.8f}  logit(2)={l2_0:.8f}  "
              f"mg={l1_0-l2_0:+.8f}")
        print(f"  +delta   : logit(1)={l1_1:.8f}  logit(2)={l2_1:.8f}  "
              f"mg={l1_1-l2_1:+.8f}")
        print(f"  Δlogit(1) = {l1_1-l1_0:+.10f}")
        print(f"  Δlogit(2) = {l2_1-l2_0:+.10f}")
        print(f"  Δmargin   = {(l1_1-l2_1)-(l1_0-l2_0):+.10f}")
        dlg = (lg1 - lg0)
        print(f"  ||Δlogits|| = {dlg.norm().item():.8f}   "
              f"max|Δ| = {dlg.abs().max().item():.10f}")
        print(f"  非零 logit = {(dlg != 0).sum().item()} / {dlg.numel()}")
        print()

        # 若 margin 为 0，量一下「两个数字的 logit 差多少个量子」
        if l1_1 == l1_0:
            print("  ⇒ logit(1) 在即用精度下完全没动")
        else:
            print(f"  ⇒ logit(1) 动了 {abs(l1_1-l1_0):.10f}")

    del model
    import torch as _t
    _t.cuda.empty_cache()


def main():
    print("== 我做了什么 ==")
    print("  同一权重，bf16 vs float32 各跑一遍，看 Δmargin 是否其实非零。")
    print("  权重数值不变；float32 改变的只是「什么时候量化」。")
    print(f"  环境 CPython {sys.version.split()[0]}")
    print()

    import torch

    print("=" * 84)
    print("A · 硬件与 dtype")
    print("=" * 84)
    print(f"  cuda available = {torch.cuda.is_available()}")
    if torch.cuda.is_available():
        print(f"  device = {torch.cuda.get_device_name(0)}")
        print(f"  bf16 supported = {torch.cuda.is_bf16_supported()}")
    print()

    measure("bfloat16（她原样）", torch.bfloat16)
    measure("float32（升精度，同权重）", torch.float32)

    print("== 我没答什么 ==")
    print("  · float32 能提高读出精度，但模型本身是以 bf16 训练的；")
    print("    fp32 下的数不等于「模型本来会说什么」，它只是「如果计算不舍入」。")
    print("  · 我没扫 plus/minus/shuffled 四个方向。")
    print("  · 我没换层（layer_index=15）。")
    print("  · 我没测两个映射（只测 a=1,b=2）。")


if __name__ == "__main__":
    main()
