# -*- coding: utf-8 -*-
"""Coder 的第二十六刀：fp32 下 Δmargin = +0.00217 —— 但它和「暗号」有关吗？

c_25 的数：

  bf16 : Δmargin = 0.0000000000   （刻不住）
  fp32 : Δmargin = +0.0021686554  （真值非零）

⇒ 但 +0.00217 是不是「暗号」的效应？要看三组对照：
  1. plus  vs minus     （Δ 和 −Δ 是否对称）
  2. shuffled_plus      （打乱分量后还剩多少）
  3. 随机同范数向量      （任意方向都能推动这么多吗）

如果 3 的量级等于 1，那 +0.00217 不是暗号信息，是「任何 0.38 的扰动都能推动
logit margin 差不多这么多」。

这一刀只测 fp32（因为 bf16 刻不住），报四组。

只为报数。解释归提想法的人。
"""
import os
import sys

MODEL = r"D:\qcr\EntropyDrivenAI\models"
DONORS = ("本班暗号是玻璃。", "本班暗号是棉布。")
BLANK = "本班暗号未登记。"
MARK = "\n交接完毕。"
SEED = 20261130


def prefix(tok, history):
    return ([tok.bos_token_id]
            + tok.encode("[INST] 值班交接。\n" + history, add_special_tokens=False)
            + tok.encode(MARK, add_special_tokens=False))


def main():
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    print("== 我做了什么 ==")
    print("  fp32 下测四组：plus / minus / shuffled / random-same-norm。")
    print("  看 Δmargin 的符号与量级是不是「暗号特有」。")
    print(f"  环境 CPython {sys.version.split()[0]}")
    print()

    tok = AutoTokenizer.from_pretrained(MODEL, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(
        MODEL, torch_dtype=torch.float32, device_map="auto", local_files_only=True)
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
            forward(prefix(tok, history))
        finally:
            hk.remove()
        return saved[0]

    with torch.inference_mode():
        delta = (capture(DONORS[0]) - capture(DONORS[1])) / 2
        norm = delta.norm()
        print(f"  delta.norm() = {norm.item():.8f}")

        perm = torch.randperm(delta.numel(),
                              generator=torch.Generator().manual_seed(SEED))
        shuffled = delta[perm.to(delta.device)]

        g = torch.Generator(device="cpu").manual_seed(SEED)
        rnd = torch.randn(delta.numel(), generator=g).to(delta.device)
        rnd = rnd / rnd.norm() * norm

        labels = [tok.encode(" " + t, add_special_tokens=False) for t in ("1", "2")]
        digit_ids = [x[-1] for x in labels]

        def margin(shift, q):
            head = prefix(tok, BLANK)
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
            lg = out.logits[0, -1].float()
            return (lg[digit_ids[0]] - lg[digit_ids[1]]).item()

        print()
        print("=" * 88)
        print("A · 两个数字映射 × 五组方向（fp32）")
        print("=" * 88)
        rows = []
        for a, b in (("1", "2"), ("2", "1")):
            q = (f"若暗号为玻璃，答{a}；若暗号为棉布，答{b}。"
                 f"本班该答哪个数字？只答数字。")
            m0 = margin(torch.zeros_like(delta), q)
            cases = [
                ("plus         ", delta),
                ("minus        ", -delta),
                ("shuffled_plus ", shuffled),
                ("shuffled_minus", -shuffled),
                ("random        ", rnd),
            ]
            print(f"  --- 映射 a={a}, b={b}   基线 margin = {m0:+.8f} ---")
            print(f"  {'方向':<15}{'margin':>14}{'Δmargin':>14}")
            for name, sh in cases:
                m = margin(sh, q)
                rows.append((a, b, name.strip(), m, m - m0))
                print(f"  {name:<15}{m:>+14.8f}{m-m0:>+14.8f}")
            print()

        print("=" * 88)
        print("B · 关键对照：plus − minus（暗号效应）vs random 的量级")
        print("=" * 88)
        print(f"  {'映射':<10}{'plus−minus':>16}{'shuffled diff':>16}"
              f"{'random Δ':>14}")
        for a, b in (("1", "2"), ("2", "1")):
            d = {(r[2], r[0]): r[4] for r in rows if r[0] == a and r[1] == b}
            sym = d[("plus", a)] - d[("minus", a)]
            shu = d[("shuffled_plus", a)] - d[("shuffled_minus", a)]
            rndv = d[("random", a)]
            print(f"  a={a},b={b}{sym:>+18.8f}{shu:>+16.8f}{rndv:>+14.8f}")
        print()

    print("== 我没答什么 ==")
    print("  · fp32 不是模型的原生精度；它只回答「如果计算不舍入」。")
    print("  · 我没测 bf16 下其它层；我只用 layer_index=15。")
    print("  · 我没解释 ±2e-3 这个量级来自哪里，只把它和对照组并排。")
    print("  · 我没说暗号能/不能转移。")


if __name__ == "__main__":
    main()
