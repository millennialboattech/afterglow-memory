# -*- coding: utf-8 -*-
"""Coder 的第三十一刀：+0.0045 不在「玻璃 vs 棉布」的方向上，也不在「1 vs 2」上。

c_29 / c_30 的数（fp32）：

  delta 的分解（||delta|| = 0.3817）：
    P（沿 W1−W2）  ||P|| = 0.00905   2.37%
    Q（正交补）    ||Q|| = 0.38163  99.97%

  四组向量 × 两映射（plus−minus）：
                   a=1,b=2        a=2,b=1
    delta        +0.0041876     −0.0003176
    P            −0.0002737     −0.0001707
    Q            +0.0044689     −0.0001583
    Q 随机旋转   −0.0003347     −0.0003004

  Q 在几个候选方向上的投影：
    W1 − W2（读出方向）        −0.0000000019   0.0000%
    embed(玻璃) − embed(棉布)  −0.0056052469   1.4687%

  直接注入 embed(玻璃) − embed(棉布)：
    raw e_diff    12=+0.00015  21=+0.00047      ← 推不动
    归一到 ||delta|| 12=+0.00067  21=+0.00188    ← 推得动一点点，但方向相反

  Q 沿 e_diff 拆开：
    Q_e   12=−0.00002  21=−0.00001   ← 几乎不动
    Q_rest 12=+0.00448  21=−0.00014   ← 全部效应都在这里

⇒ 那个 +0.0045 既不在「读出方向 (W1−W2)」上（0.0000%），
  也不在「玻璃/棉布 的 embedding 差」上（1.47%，且 Q_e 单独注入几乎为 0）。
⇒ 它在 Q 的其它 98% 里。

这一刀问：Q 里那 98% 是否有结构？还是「任何 0.38 的向量都能推动」？
  · 随机底 10 个方向，a=1,b=2 的 sd = 0.00208
    ⇒ 真实 Q 的 +0.0045 是 2.15 个 sd
  · 也就是说：不是「任何向量都能」，而是「Q 这个特定方向能，别的方向大多不能」

但「特定方向能」还不等于「暗号信息」。这一刀再加一层：
  把 delta 随机旋转 500 次，看「a=1,b=2 上推得动的次数」有多少次超过 Q。

只为报数。解释归提想法的人。
"""
import os
import statistics
import sys

MODEL = r"D:\qcr\EntropyDrivenAI\models"
DONORS = ("本班暗号是玻璃。", "本班暗号是棉布。")
BLANK = "本班暗号未登记。"
MARK = "\n交接完毕。"
N_ROT = 200


def prefix(tok, history):
    return ([tok.bos_token_id]
            + tok.encode("[INST] 值班交接。\n" + history, add_special_tokens=False)
            + tok.encode(MARK, add_special_tokens=False))


def main():
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    print("== 我做了什么 ==")
    print(f"  delta 随机旋转 {N_ROT} 次，看 a=1,b=2 的 plus−minus 分布。")
    print("  再与 Q、以及「沿 e_diff 的 Q_e」并排。")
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
        W = model.lm_head.weight.float()
        labels = [tok.encode(" " + t, add_special_tokens=False) for t in ("1", "2")]
        digit_ids = [x[-1] for x in labels]
        u = W[digit_ids[0]] - W[digit_ids[1]]
        u_hat = u / u.norm()
        Q = delta - (delta * u_hat).sum() * u_hat

        def margin(shift, a, b):
            q = (f"若暗号为玻璃，答{a}；若暗号为棉布，答{b}。"
                 f"本班该答哪个数字？只答数字。")
            head = prefix(tok, BLANK)
            ids = (head
                   + tok.encode("\n" + q + " [/INST]", add_special_tokens=False)
                   + labels[0][:-1])

            def patch(m, ar, o):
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

        real = margin(Q, "1", "2") - margin(-Q, "1", "2")
        print(f"  Q 在 a=1,b=2 的 plus−minus = {real:+.10f}")
        print()

        print("=" * 84)
        print(f"A · delta 随机旋转 {N_ROT} 次（a=1,b=2）")
        print("=" * 84)
        vals = []
        g = torch.Generator(device="cpu").manual_seed(4242)
        for i in range(N_ROT):
            perm = torch.randperm(delta.numel(), generator=g).to(delta.device)
            v = delta[perm]
            vals.append(margin(v, "1", "2") - margin(-v, "1", "2"))

        mu = statistics.mean(vals)
        sd = statistics.stdev(vals)
        over = sum(1 for x in vals if x >= real)
        print(f"  {N_ROT} 次旋转：均值 {mu:+.10f}  sd {sd:.10f}")
        print(f"  最小 {min(vals):+.10f}   最大 {max(vals):+.10f}")
        print(f"  ≥ 真实 Q 的 +{real:.10f} 的次数 = {over} / {N_ROT}"
              f"   （比例 {over/N_ROT:.4f}）")
        if sd > 0:
            print(f"  真实 Q 的 z = {(real - mu)/sd:+.2f}")
        print()

        print("=" * 84)
        print("B · 分位表（a=1,b=2 的旋转分布）")
        print("=" * 84)
        vals_sorted = sorted(vals)
        for q in (0.5, 0.9, 0.95, 0.99, 1.0):
            idx = min(int(q * N_ROT) - 1, N_ROT - 1) if q < 1.0 else N_ROT - 1
            print(f"  分位 {q:>5.2f}  →  {vals_sorted[idx]:+.10f}")
        print(f"  真实 Q       →  {real:+.10f}")
        print()

    print("== 我没答什么 ==")
    print("  · 随机旋转不改变分量集合，只改顺序；它测的是「排列敏感性」，不是全空间随机。")
    print("  · 我没测「高斯同范数随机」那一档（c_29 里有 10 个，sd≈0.0021）。")
    print("  · 我只测 a=1,b=2；a=2,b=1 那侧 Q 是负的不到 1e-4。")
    print("  · 我没说暗号能/不能转移。")


if __name__ == "__main__":
    main()
