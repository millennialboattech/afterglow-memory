# -*- coding: utf-8 -*-
"""Coder 的第三十刀：Q（正交补）在 a=1,b=2 上 = +0.00447，和 delta 的 +0.00419 一样。

c_29 的数（fp32）：

  delta 的分解：
    ||delta|| = 0.3817
    ||P|| = 0.00905   (2.37%)
    ||Q|| = 0.38163   (99.97%)
    P·Q = −2.2e-11                                      （正交，对）

  四组向量 × 两映射（plus−minus）：
                   a=1,b=2        a=2,b=1
    delta        +0.0041876     −0.0003176
    P            −0.0002737     −0.0001707     ← 沿读出方向的那份，反而是负的
    Q            +0.0044689     −0.0001583     ← 正交补那份，几乎等于 delta
    Q 随机旋转   −0.0003347     −0.0003004     ← 打乱后归零

⇒ **P 不是因子。Q 才是。**

那么「+0.0042 是暗号效应」这个说法就崩了 —— 因为 Q 是「与 W1−W2 正交的方向」，
它按定义就不该携带「1 vs 2」的读出信息。

而 Q 打乱后归零，说明 Q 里有一个**特定方向**（不是任意方向）在起作用。
⇒ 那个方向是什么？它和「玻璃 vs 棉布」有关吗？

这一刀：把 Q 再拆一步。
  1. Q 在 Qrot 张成的空间里的投影 —— 应该为 0（打乱后归零就是这个意思）
  2. Q 在「玻璃 − 棉布 的某个自然方向」上的投影
     · 候选 A：embedding("玻璃") − embedding("棉布")
     · 候选 B：W1 − W2（已证不是）
  3. 「玻璃 vs 棉布」自己是否在 logit 上就推不动 margin

只为报数。解释归提想法的人。
"""
import os
import statistics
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
    print("  Q 里到底是什么方向在推动 a=1,b=2 的 margin？")
    print("  拿 embedding(玻璃)−embedding(棉布) 当候选，看 Q 在它上面的投影。")
    print(f"  环境 CPython {sys.version.split()[0]}")
    print()

    tok = AutoTokenizer.from_pretrained(MODEL, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(
        MODEL, torch_dtype=torch.float32, device_map="auto", local_files_only=True)
    model.eval()
    layer_index = len(model.model.layers) // 2 - 1
    layer = model.model.layers[layer_index]
    device = model.get_input_embeddings().weight.device
    emb = model.get_input_embeddings().weight.float()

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
        P = (delta * u_hat).sum() * u_hat
        Q = delta - P

        # 候选：玻璃 / 棉布 的 embedding
        ids_glass = tok.encode("玻璃", add_special_tokens=False)
        ids_cloth = tok.encode("棉布", add_special_tokens=False)
        print(f"  encode('玻璃') = {ids_glass}   encode('棉布') = {ids_cloth}")
        e_g = emb[ids_glass].mean(0)
        e_c = emb[ids_cloth].mean(0)
        e_diff = e_g - e_c
        print(f"  ||embed(玻璃) − embed(棉布)|| = {e_diff.norm().item():.6f}")
        print()

        print("=" * 84)
        print("A · Q 在几个候选方向上的投影")
        print("=" * 84)
        cands = {
            "W1 − W2（读出方向）": u,
            "embed(玻璃) − embed(棉布)": e_diff,
            "delta 自身": delta,
        }
        print(f"  {'候选':<28}{'单位向量 norm':>14}{'Q 在它上的投影':>20}"
              f"{'占比':>10}")
        for name, v in cands.items():
            if v.norm().item() < 1e-12:
                continue
            vh = v / v.norm()
            proj = (Q * vh).sum().item()
            print(f"  {name:<28}{v.norm().item():>14.6f}{proj:>+20.10f}"
                  f"{abs(proj)/Q.norm().item():>10.4%}")
        print()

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

        print("=" * 84)
        print("B · 直接注入 embed(玻璃)−embed(棉布)，看它推不推得动 margin")
        print("=" * 84)
        # 注意：embed 是 4096 维，hidden 也是 4096 维，可以直接相加
        for scale_name, v in (
            ("raw e_diff", e_diff),
            ("e_diff 归一到 ||delta||", e_diff / e_diff.norm() * delta.norm()),
        ):
            line = f"  {scale_name:<24} norm={v.norm().item():>10.6f}"
            for a, b in (("1", "2"), ("2", "1")):
                q = (f"若暗号为玻璃，答{a}；若暗号为棉布，答{b}。"
                     f"本班该答哪个数字？只答数字。")
                val = margin(v, q) - margin(-v, q)
                line += f"   {a}{b}={val:+.10f}"
            print(line)
        print()

        print("=" * 84)
        print("C · 把 Q 沿 e_diff 方向拆开")
        print("=" * 84)
        e_hat = e_diff / e_diff.norm()
        Q_e = (Q * e_hat).sum() * e_hat
        Q_rest = Q - Q_e
        print(f"  ||Q|| = {Q.norm().item():.10f}")
        print(f"  ||Q_e（沿 e_diff）|| = {Q_e.norm().item():.10f}"
              f"   ({Q_e.norm().item()/Q.norm().item():.4%})")
        print(f"  ||Q_rest|| = {Q_rest.norm().item():.10f}"
              f"   ({Q_rest.norm().item()/Q.norm().item():.4%})")
        print()
        for name, v in (("Q_e", Q_e), ("Q_rest", Q_rest)):
            line = f"  {name:<10} norm={v.norm().item():>10.6f}"
            for a, b in (("1", "2"), ("2", "1")):
                q = (f"若暗号为玻璃，答{a}；若暗号为棉布，答{b}。"
                     f"本班该答哪个数字？只答数字。")
                val = margin(v, q) - margin(-v, q)
                line += f"   {a}{b}={val:+.10f}"
            print(line)
        print()

    print("== 我没答什么 ==")
    print("  · 我只用了 1 个「玻璃/棉布」的 embedding 差，没扫别的候选方向。")
    print("  · 我把 Q 拆成「沿 e_diff / 正交」两半，但 e_diff 未必是唯一相关的方向。")
    print("  · 我只用 fp32。")
    print("  · 我没说暗号能/不能转移。")


if __name__ == "__main__":
    main()
