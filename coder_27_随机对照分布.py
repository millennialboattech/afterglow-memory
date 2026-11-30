# -*- coding: utf-8 -*-
"""Coder 的第二十七刀：a=1,b=2 那个 +0.0042 是不是只有这一个映射有？

c_26 的数（fp32）：

  映射 a=1,b=2 :  plus−minus = +0.00418758   ← 大
  映射 a=2,b=1 :  plus−minus = −0.00031757   ← 和 random 同量级

⇒ 若暗号真的可转移，它至少应当在「两个映射」上都显形。
  但只有一个显形，另一个和随机噪声一样。
  ⇒ 要么「另一个映射的对齐刚好正交」，要么「+0.0042 是这一格的一次运气」。

这一刀用 10 个不同 seed 重抽 shuffled/random 对照，用它们做分布，
看 +0.0042 是不是落在随机分布之外。

同时对第二个映射也做同样的事。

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
N_CTRL = 10


def prefix(tok, history):
    return ([tok.bos_token_id]
            + tok.encode("[INST] 值班交接。\n" + history, add_special_tokens=False)
            + tok.encode(MARK, add_special_tokens=False))


def main():
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    print("== 我做了什么 ==")
    print("  fp32 下，用 10 个不同 seed 抽 shuffled 方向，量 plus−minus 的分布。")
    print("  同时两个映射都测，看 +0.0042 是不是显著高于随机底。")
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

        for a, b in (("1", "2"), ("2", "1")):
            q = (f"若暗号为玻璃，答{a}；若暗号为棉布，答{b}。"
                 f"本班该答哪个数字？只答数字。")
            base = margin(torch.zeros_like(delta), q)
            real = margin(delta, q) - margin(-delta, q)   # plus − minus

            ctrl = []
            for s in range(N_CTRL):
                g = torch.Generator(device="cpu").manual_seed(1000 + s)
                v = torch.randn(delta.numel(), generator=g).to(delta.device)
                v = v / v.norm() * norm
                ctrl.append(margin(v, q) - margin(-v, q))

            print("=" * 88)
            print(f"映射 a={a}, b={b}   基线 margin = {base:+.8f}")
            print("=" * 88)
            print(f"  真实 delta:  plus−minus = {real:+.10f}")
            print(f"  10 个随机方向 plus−minus：")
            for s, v in enumerate(ctrl):
                print(f"    seed {1000+s}: {v:+.10f}")
            mu = statistics.mean(ctrl)
            sd = statistics.stdev(ctrl)
            print(f"  随机均值 = {mu:+.10f}   标准差 = {sd:.10f}")
            if sd > 0:
                z = (real - mu) / sd
                print(f"  真实值的 z 分数 = {z:+.2f}")
            print()

    print("== 我没答什么 ==")
    print("  · 10 个随机方向是「同范数、各向同性」的对照；它不代表所有可能的对照。")
    print("  · 我没测 bf16。fp32 不是模型原生精度。")
    print("  · 我没解释为什么 a=2,b=1 的 real 和 random 同量级。")
    print("  · 我没说暗号能/不能转移。")


if __name__ == "__main__":
    main()
