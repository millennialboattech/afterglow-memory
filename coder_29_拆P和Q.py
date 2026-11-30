# -*- coding: utf-8 -*-
"""Coder 的第二十九刀：把 delta 拆成「沿 W1−W2」和「其正交补」两份，分别注入。

§C12 的数：
  a=1,b=2 : plus−minus = +0.004188   (z=+2.08, 40 个随机方向里 0 个超过)
  a=2,b=1 : plus−minus = −0.000318   (z=−0.17)

⇒ 若这 +0.0042 是「暗号信息」，它应当在两个映射上都显形（换映射只是换
  读出方向，不换注入）。它没有。
⇒ 那么这 +0.0042，可能只是 delta 在【W1−W2】这个方向上的分量在起作用，
  而对另一个映射，同样这个分量恰好推不动。

这一刀把 delta 拆开：
  P  = 沿 (W1−W2)/||·|| 的分量
  Q  = delta − P
分别注入 P、Q、以及 Q 的随机旋转，看：
  · 是 P 单独产生了 +0.0042 吗？
  · 若 P 单独就能产生，那 +0.0042 与「玻璃/棉布」无关，只与「注入里有
    一个沿读出方向的推力」有关。
  · Q 单独能不能产生？两个映射上？

同时报「P 占 delta 的比例」。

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
    print("  把 delta 拆成 P（沿 W1−W2）与 Q（正交补），分别注入，两映射各测。")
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
        w1, w2 = W[digit_ids[0]], W[digit_ids[1]]
        u = w1 - w2
        u_hat = u / u.norm()

        p_scalar = (delta * u_hat).sum()
        P = p_scalar * u_hat
        Q = delta - P

        print("=" * 84)
        print("A · delta 的分解")
        print("=" * 84)
        print(f"  ||delta|| = {delta.norm().item():.10f}")
        print(f"  ||W1 − W2|| = {u.norm().item():.10f}")
        print(f"  delta·û = {p_scalar.item():+.10f}")
        print(f"  ||P|| = {P.norm().item():.10f}"
              f"   ({P.norm().item()/delta.norm().item():.4%} of ||delta||)")
        print(f"  ||Q|| = {Q.norm().item():.10f}"
              f"   ({Q.norm().item()/delta.norm().item():.4%} of ||delta||)")
        print(f"  P·Q = {(P*Q).sum().item():+.12f}")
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

        g = torch.Generator(device="cpu").manual_seed(SEED)
        Qrot = Q[torch.randperm(Q.numel(), generator=g).to(Q.device)]

        vectors = {
            "delta      ": delta,
            "P (沿 W1−W2)": P,
            "Q (正交补)  ": Q,
            "Q 随机旋转  ": Qrot,
        }

        print("=" * 84)
        print("B · 四组向量 × 两个映射：plus−minus")
        print("=" * 84)
        print(f"  {'向量':<16}{'norm':>10}{'a=1,b=2':>16}{'a=2,b=1':>16}")
        results = {}
        for name, v in vectors.items():
            vals = []
            for a, b in (("1", "2"), ("2", "1")):
                q = (f"若暗号为玻璃，答{a}；若暗号为棉布，答{b}。"
                     f"本班该答哪个数字？只答数字。")
                vals.append(margin(v, q) - margin(-v, q))
            results[name] = vals
            print(f"  {name:<16}{v.norm().item():>10.6f}"
                  f"{vals[0]:>+16.10f}{vals[1]:>+16.10f}")
        print()

        print("=" * 84)
        print("C · 随机底：10 个各向同性方向（同 ||delta||）")
        print("=" * 84)
        ctrl = {("1", "2"): [], ("2", "1"): []}
        for s in range(10):
            gg = torch.Generator(device="cpu").manual_seed(3000 + s)
            v = torch.randn(delta.numel(), generator=gg).to(delta.device)
            v = v / v.norm() * delta.norm()
            for a, b in (("1", "2"), ("2", "1")):
                q = (f"若暗号为玻璃，答{a}；若暗号为棉布，答{b}。"
                     f"本班该答哪个数字？只答数字。")
                ctrl[(a, b)].append(margin(v, q) - margin(-v, q))
        for k in (("1", "2"), ("2", "1")):
            vals = ctrl[k]
            print(f"  a={k[0]},b={k[1]}: 均值 {statistics.mean(vals):+.10f}"
                  f"  sd {statistics.stdev(vals):.10f}"
                  f"  最大|x−均值| {max(abs(x - statistics.mean(vals)) for x in vals):.10f}")
        print()

    print("== 我没答什么 ==")
    print("  · `W1−W2` 是我选的「读出方向」，换一种读出（比如按排名）结论会变。")
    print("  · 我只用 fp32。bf16 下这些量都刻不住。")
    print("  · 我没扫其它层。")
    print("  · 我没说暗号能/不能转移。")


if __name__ == "__main__":
    main()
