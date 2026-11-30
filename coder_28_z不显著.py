"""Coder 第二十八刀：那条 +0.0042 在 10 个随机方向里 z=1.64 —— 它不显著。

c_26：fp32 下 a=1,b=2 的 plus−minus = +0.0041875839
c_27：10 个同范数随机方向的 plus−minus 分布
       均值 −0.0002360344  标准差 0.0026893851
       ⇒ 真实值 z = +1.64

同一批方向，a=2,b=1 的 z = −0.30。

这一刀只报两件事：
  1. 把 z=1.64 放进「10 次抽样」的框架里看：10 次抽样最大 z 大约是什么量级
  2. 再抽 40 个随机方向，把分布拉厚，重算 z

只为报数。解释归提想法的人。
"""
import os
import statistics
import sys

MODEL = r"D:\qcr\EntropyDrivenAI\models"
DONORS = ("本班暗号是玻璃。", "本班暗号是棉布。")
BLANK = "本班暗号未登记。"
MARK = "\n交接完毕。"
N_CTRL = 40


def prefix(tok, history):
    return ([tok.bos_token_id]
            + tok.encode("[INST] 值班交接。\n" + history, add_special_tokens=False)
            + tok.encode(MARK, add_special_tokens=False))


def main():
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    print("== 我做了什么 ==")
    print(f"  fp32，抽 {N_CTRL} 个随机同范数方向，重算 plus−minus 的分布与 z。")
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
            real = margin(delta, q) - margin(-delta, q)
            ctrl = []
            for s in range(N_CTRL):
                g = torch.Generator(device="cpu").manual_seed(2000 + s)
                v = torch.randn(delta.numel(), generator=g).to(delta.device)
                v = v / v.norm() * norm
                ctrl.append(margin(v, q) - margin(-v, q))

            mu = statistics.mean(ctrl)
            sd = statistics.stdev(ctrl)
            z = (real - mu) / sd if sd > 0 else float("nan")
            mx = max(abs(x) for x in ctrl)
            over = sum(1 for x in ctrl if abs(x - mu) >= abs(real - mu))

            print("=" * 88)
            print(f"映射 a={a}, b={b}")
            print("=" * 88)
            print(f"  真实 delta  plus−minus = {real:+.10f}")
            print(f"  {N_CTRL} 个随机方向：均值 {mu:+.10f}  标准差 {sd:.10f}")
            print(f"  随机里 |x−均值| 最大的 = {mx:.10f}")
            print(f"  真实值的 z = {z:+.2f}")
            print(f"  随机里 |x−均值| ≥ 真实值的个数 = {over} / {N_CTRL}"
                  f"   （p ≈ {over / N_CTRL:.2f}）")
            bar = int(round(abs(real) / (max(mx, 1e-12)) * 40))
            print(f"  真实值相对随机最大值：{'#' * bar}{'·' * (40 - bar)}"
                  f"  {abs(real)/max(mx,1e-12):.1%}")
            print()

    print("== 我没答什么 ==")
    print("  · 40 个随机方向是各向同性对照，不代表所有对照。")
    print("  · 我没有对两个映射做多重比较校正；只报原始 p。")
    print("  · 我没说暗号能/不能转移。")


if __name__ == "__main__":
    main()
