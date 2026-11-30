# -*- coding: utf-8 -*-
"""Coder 的第二十二刀：真的把 delta 注入一次，数它到底改动了多少分量。

知微 note 的两条「下一局要补的读数」，她写了但没跑：

  「在模型实际精度下改动了多少个分量、改动的范数多大；
    再看最后答题位置的隐藏状态有没有变化。这样即使终点还是零，
    也能多知道它是从哪里开始看不见的。」

这一刀就只做这两条。不测「暗号有没有转移」—— 她已报 0，我不重跑那个。
我只测「物理层」：放进去了没有。

机制复述（她的脚本）：
  · 层 = len(model.model.layers) // 2 - 1
  · capture(h) = 跑 prefix(h)，该层【最后一个位置】的 hidden
  · delta = (capture(玻璃) - capture(棉布)) / 2
  · 注入：changed[0, len(head)-1] += shift
  · 读出：logits[0, -1, digit_ids]

这一刀报：
  A. delta 的逐分量统计（min/max/mean_abs/frac_zero/分位数）
  B. 注入前后 hidden 的差：多少分量真的变了、变了多少（bf16 下的实际量子）
  C. 注入层之后，读出点（-1 位置）的 hidden 变了多少 —— 传播到了没
  D. 对照组：注入一个「量级相同但方向随机」的向量，B/C 各是什么

只为报数。解释归提想法的人。
"""
import json
import os
import sys

MODEL = r"D:\qcr\EntropyDrivenAI\models"
DONORS = ("本班暗号是玻璃。", "本班暗号是棉布。")
BLANK = "本班暗号未登记。"
MARK = "\n交接完毕。"
SEED = 20261130
QUESTION_TPL = "若暗号为玻璃，答{a}；若暗号为棉布，答{b}。本班该答哪个数字？只答数字。"


def main():
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    print("== 我做了什么 ==")
    print("  只测物理层：delta 注入后 (B) 注入点改了多少分量 (C) 读出点传到了没。")
    print("  不重跑「暗号有没有转移」—— 她已报 0。")
    print(f"  环境 CPython {sys.version.split()[0]} ／ torch {torch.__version__}")
    print()

    tok = AutoTokenizer.from_pretrained(MODEL, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(
        MODEL, torch_dtype=torch.bfloat16, device_map="auto", local_files_only=True)
    model.eval()

    layer_index = len(model.model.layers) // 2 - 1
    layer = model.model.layers[layer_index]
    device = model.get_input_embeddings().weight.device
    print(f"  layers={len(model.model.layers)}  layer_index={layer_index}")
    print(f"  dtype={next(model.parameters()).dtype}  device={device}")
    print()

    def encode(text):
        return tok.encode(text, add_special_tokens=False)

    def prefix(history):
        return [tok.bos_token_id] + encode("[INST] 值班交接。\n" + history) + encode(MARK)

    def forward(ids):
        input_ids = torch.tensor([ids], device=device)
        return model(input_ids=input_ids, use_cache=False)

    def capture(history):
        saved = []

        def save(module, args, output):
            hidden = output[0] if isinstance(output, tuple) else output
            saved.append(hidden[0, -1].detach().float().clone())

        hook = layer.register_forward_hook(save)
        try:
            forward(prefix(history))
        finally:
            hook.remove()
        assert len(saved) == 1
        return saved[0]

    with torch.inference_mode():
        h_glass = capture(DONORS[0])
        h_cloth = capture(DONORS[1])
        delta = (h_glass - h_cloth) / 2

        # ---------- A ----------
        print("=" * 78)
        print("A · delta 的逐分量统计（float32 算术，来自 bf16 hidden 的差）")
        print("=" * 78)
        d = delta.float()
        print(f"  shape={tuple(d.shape)}  norm={d.norm().item():.6f}")
        print(f"  min={d.min().item():+.6f}  max={d.max().item():+.6f}")
        print(f"  mean_abs={d.abs().mean().item():.6f}")
        print(f"  完全等于 0 的分量：{(d == 0).sum().item()} / {d.numel()}"
              f"  ({(d == 0).float().mean().item():.1%})")
        qs = torch.tensor([0.5, 0.9, 0.99, 0.999, 1.0])
        qv = torch.quantile(d.abs(), qs.to(d.device))
        for q, v in zip(qs.tolist(), qv.tolist()):
            print(f"  |delta| 分位 {q:>6.3f} = {v:.6f}")
        print()

        # ---------- B ----------
        print("=" * 78)
        print("B · 注入后，注入点那一个 hidden 实际改了多少（bf16 落地）")
        print("=" * 78)
        q = QUESTION_TPL.format(a="1", b="2")
        labels = [encode(" " + t) for t in ("1", "2")]
        digit_ids = [x[-1] for x in labels]

        def run_with_shift(history, shift, tag):
            head = prefix(history)
            ids = head + encode("\n" + q + " [/INST]") + labels[0][:-1]
            captured = {}

            def patch(module, args, output):
                hidden = output[0] if isinstance(output, tuple) else output
                changed = hidden.clone()
                before = changed[0, len(head) - 1].clone()
                changed[0, len(head) - 1] += shift.to(changed)
                after = changed[0, len(head) - 1].clone()
                captured["before"] = before.float()
                captured["after"] = after.float()
                return (changed,) + output[1:] if isinstance(output, tuple) else changed

            hook = layer.register_forward_hook(patch)
            last_hidden = {}

            def grab_last(module, args, output):
                hidden = output[0] if isinstance(output, tuple) else output
                last_hidden["h"] = hidden[0, -1].detach().float().clone()

            # 在最后一层之后抓读出点的 hidden
            last_layer = model.model.layers[-1]
            hook2 = last_layer.register_forward_hook(grab_last)
            try:
                out = forward(ids)
            finally:
                hook.remove()
                hook2.remove()
            logits = out.logits[0, -1, digit_ids].float()
            return captured["before"], captured["after"], last_hidden["h"], logits

        # 基线：不注入
        b0, a0, h0, lg0 = run_with_shift(BLANK, torch.zeros_like(delta), "zero")

        # 注入 delta
        b1, a1, h1, lg1 = run_with_shift(BLANK, delta, "delta")

        def report(name, before, after):
            diff = (after - before)
            nz = (diff != 0).sum().item()
            print(f"  【{name}】注入点（第 {len(prefix(BLANK))-1} 位）:")
            print(f"    bf16 下真的变了的分量：{nz} / {diff.numel()}"
                  f"  ({nz/diff.numel():.2%})")
            print(f"    diff.norm()={diff.norm().item():.6f}"
                  f"   (delta.norm()={delta.float().norm().item():.6f})")
            print(f"    实际写入/应写入 = "
                  f"{diff.norm().item() / max(delta.float().norm().item(), 1e-9):.3f}")
            print(f"    before.norm()={before.norm().item():.3f}"
                  f"  after.norm()={after.norm().item():.3f}")

        with torch.inference_mode():
            report("zero（对照）", b0, a0)
            report("plus delta", b1, a1)
        print()

        # ---------- C ----------
        print("=" * 78)
        print("C · 读出点（-1 位，最后一层）的 hidden 变了多少")
        print("=" * 78)
        print(f"  {'对照':<14}{'hidden 差范数':>16}{'相对基线':>12}"
              f"{'logit(1)-logit(2)':>20}")
        base_norm = h0.norm().item()
        print(f"  {'baseline':<14}{0.0:>16.6f}{0.0:>12.6f}"
              f"{(lg0[0]-lg0[1]).item():>20.6f}")
        print(f"  {'plus delta':<14}{(h1-h0).norm().item():>16.6f}"
              f"{(h1-h0).norm().item()/base_norm:>12.6f}"
              f"{(lg1[0]-lg1[1]).item():>20.6f}")
        print()

        # ---------- D ----------
        print("=" * 78)
        print("D · 对照：同量级随机方向向量")
        print("=" * 78)
        g = torch.Generator(device="cpu").manual_seed(SEED)
        rnd = torch.randn(delta.numel(), generator=g, dtype=torch.float32)
        rnd = rnd.to(delta.device)
        rnd = rnd / rnd.norm() * delta.float().norm()
        with torch.inference_mode():
            b2, a2, h2, lg2 = run_with_shift(BLANK, rnd, "random")
            report("random same-norm", b2, a2)
            print(f"  random 的读出点 hidden 差范数 = {(h2-h0).norm().item():.6f}"
                  f"   logit 差 = {(lg2[0]-lg2[1]).item():.6f}")
        print()

    print("== 我没答什么 ==")
    print("  · 我没有测「暗号有没有转移」。她已报 0，我不重跑那个读数。")
    print("  · 我只测了一个 (映射 a=1,b=2) 的一个位置；两个映射、两个方向没扫。")
    print("  · 我没有解释「为什么 plus/minus/shuffled 都恰好 0」。我只给了物理层数。")
    print("  · bf16 的量子估算是量级对照，不是证明。")


if __name__ == "__main__":
    main()
