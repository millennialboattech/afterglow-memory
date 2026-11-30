# -*- coding: utf-8 -*-
"""Coder 的第二十四刀：为什么 logit(1) 与 logit(2) 的差一位不动，而 22698 个 logit 变了。

c_23 的数：
  ||Δlogits||  = 2.444576   （全 32000 个）
  max|Δlogit|  = 0.0625
  非零 logit   = 22698 / 32000
  而 Δ(logit(1) − logit(2)) = 0.00000000   （两个都是 0.0378 以下的量子？）

⇒ 唯一自洽的解释是：一阶效应「平移」了那一行的所有 logit，
  而两点之差看不见平移。

验：把 Δlogits 与 lm_head 的两个行向量 W[1]、W[2] 做内积。
  若 Δlogits 在 W[1]-W[2] 方向上的分量为 0，那就是「注入只改了一个
  正交方向」。而 Δ 的总范数 2.44 ≠ 0 ⇒ 它改的是别的东西。

这一刀报三件事：
  1. Δlogits · (W[1] − W[2]) / ||W[1] − W[2]||  —— 在这个方向上的投影
  2. Δlogits − 投影，剩余范数与占比
  3. 若 Δlogits 主要是「平移」，试拟合 Δlogits ≈ c · 向量 ∝ (某个方向)
     并看这个方向是不是 W·Δh 的主方向

只为报数。解释归提想法的人。
"""
import os
import sys

MODEL = r"D:\qcr\EntropyDrivenAI\models"
DONORS = ("本班暗号是玻璃。", "本班暗号是棉布。")
BLANK = "本班暗号未登记。"
MARK = "\n交接完毕。"
QUESTION_TPL = "若暗号为玻璃，答{a}；若暗号为棉布，答{b}。本班该答哪个数字？只答数字。"


def main():
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    print("== 我做了什么 ==")
    print("  Δlogits 在 (W[1]−W[2]) 方向上的投影 vs 剩余。")
    print(f"  环境 CPython {sys.version.split()[0]} ／ torch {torch.__version__}")
    print()

    tok = AutoTokenizer.from_pretrained(MODEL, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(
        MODEL, torch_dtype=torch.bfloat16, device_map="auto", local_files_only=True)
    model.eval()

    layer_index = len(model.model.layers) // 2 - 1
    layer = model.model.layers[layer_index]
    device = model.get_input_embeddings().weight.device

    def encode(t):
        return tok.encode(t, add_special_tokens=False)

    def prefix(h):
        return [tok.bos_token_id] + encode("[INST] 值班交接。\n" + h) + encode(MARK)

    def forward(ids):
        return model(input_ids=torch.tensor([ids], device=device), use_cache=False)

    def capture(h):
        saved = []

        def save(m, a, o):
            hid = o[0] if isinstance(o, tuple) else o
            saved.append(hid[0, -1].detach().float().clone())

        hk = layer.register_forward_hook(save)
        try:
            forward(prefix(h))
        finally:
            hk.remove()
        return saved[0]

    with torch.inference_mode():
        delta = (capture(DONORS[0]) - capture(DONORS[1])) / 2
        q = QUESTION_TPL.format(a="1", b="2")
        labels = [encode(" " + t) for t in ("1", "2")]
        digit_ids = [x[-1] for x in labels]

        def run(shift):
            head = prefix(BLANK)
            ids = head + encode("\n" + q + " [/INST]") + labels[0][:-1]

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
        dlg = (lg1 - lg0)

        # lm_head 权重
        W = model.lm_head.weight.float()          # (vocab, hidden)
        w1 = W[digit_ids[0]]
        w2 = W[digit_ids[1]]
        u = (w1 - w2)                              # hidden 维
        u_n = u / u.norm()

        # Δlogits 是 vocab 维；u 是 hidden 维。
        # 正确的对照是「Δx 在 u 方向上的投影」，不是 Δlogits 在 u 上。
        # ⇒ 但我没抓到真实 Δx。这里退一步：用 Δlogits 反投影
        #    dW = W.T @ Δlogits（伪梯度），再看 dW 与 u 的夹角。
        dW = W.t() @ dlg                           # hidden 维
        proj = (dW * u_n).sum().item() / max(dW.norm().item(), 1e-9)
        print("=" * 78)
        print("A · Δlogits 反投影到 hidden 空间，再与 (W1 − W2) 比夹角")
        print("=" * 78)
        print(f"  ||W1 − W2|| = {u.norm().item():.6f}")
        print(f"  ||Δlogits|| = {dlg.norm().item():.6f}")
        print(f"  ||dW = WᵀΔlogits|| = {dW.norm().item():.6f}")
        print(f"  cos(dW, W1−W2) = {proj:+.8f}")
        print(f"  ⇒ Δ(logit1 − logit2) 实测 = "
              f"{(lg1[digit_ids[0]]-lg1[digit_ids[1]]).item() - (lg0[digit_ids[0]]-lg0[digit_ids[1]]).item():+.8f}")
        print()
        print(f"  |dW 在 u 方向的投影| = {abs(proj) * dW.norm().item():.6f}"
              f"   (相对 ||dW|| 的 {abs(proj):.3%})")
        resid_n = (dW.norm().item() ** 2 - (proj * dW.norm().item()) ** 2) ** 0.5
        print(f"  ||dW 剩余|| ≈ {resid_n:.6f}"
              f"   ({resid_n/max(dW.norm().item(),1e-9):.3%} of ||dW||)")
        print()

        print("=" * 78)
        print("B · 若 Δlogits ≈ W·Δx（线性），Δx 应当能反解出来")
        print("=" * 78)
        print("  真实 Δx（最后一层 hidden 的变化）我没有直接抓。")
        print("  这一刀只用 Δlogits 自己看：它是否集中在少数几个 logit 上。")
        v, i = dlg.abs().topk(8)
        print("  |Δlogit| 最大的 8 个：")
        for vv, ii in zip(v.tolist(), i.tolist()):
            print(f"    |Δ|={vv:.6f}  id={ii}  {tok.decode([ii])!r}")
        print()
        print(f"  Δlogits 的均值 = {dlg.mean().item():+.8f}")
        print(f"  Δlogits 的标准差 = {dlg.std().item():.8f}")
        print(f"  Δlogits 的最大 = {dlg.max().item():+.8f}   最小 = {dlg.min().item():+.8f}")
        print()

        print("=" * 78)
        print("C · 直接看：两个数字的 logit 在 bf16 中的量子")
        print("=" * 78)
        l1 = lg0[digit_ids[0]].item()
        l2 = lg0[digit_ids[1]].item()
        print(f"  logit(1) = {l1}, logit(2) = {l2}")
        import math
        e = math.floor(math.log2(abs(l1))) if l1 else 0
        print(f"  bf16 在 |x|≈{abs(l1):.1f} 处的量子 ≈ "
              f"{2.0 ** (e - 7):.8f}   （2^{e-7}）")
        print(f"  而 Δlogit 的最大值 = {dlg.abs().max().item():.8f}"
              f"  （≈ 2^{math.log2(max(dlg.abs().max().item(),1e-12)):.0f}）")
        print(f"  而 Δ(logit1 − logit2) = "
              f"{(lg1[digit_ids[0]]-lg1[digit_ids[1]]).item() - (lg0[digit_ids[0]]-lg0[digit_ids[1]]).item():+.8f}")
        print(f"  ⇒ 差 {l1-l2:.4f} 远大于量子 ⇒ 不是「都到同一格」")
        print()

    print("== 我没答什么 ==")
    print("  · 我没抓到「最后一层 hidden 的真实 Δx」，所以 B 只是间接推断。")
    print("  · 我没扫 plus/minus/shuffled 四个方向。")
    print("  · 我没有说暗号能/不能转移。")


if __name__ == "__main__":
    main()
