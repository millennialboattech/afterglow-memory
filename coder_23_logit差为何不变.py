# -*- coding: utf-8 -*-
"""Coder 的第二十三刀：读出点 logit 差「恰好」等于基线 —— 这不是没传到。

c_22 的三个数：

  B  注入点：3928/4096 分量真的变了，写入/应写入 = 1.001（一点没丢）
  C  读出点（最后一层，-1 位）：hidden 差范数 0.384 / 相对基线 0.8389%
     ⇒ **而 logit(1)-logit(2) = 2.062500，和基线一模一样**
  D  随机同范数向量：读出点差 0.409，**logit 差也是 2.062500**

⇒ 「hidden 变了，logit 没变」这件事，说明后面还有一步把 0.4 的扰动吃掉了。
  最可能是 final layer norm（RMSNorm）后接 lm_head，而 logit 的差是

      lg = W[1]·x̂ − W[2]·x̂，  x̂ = RMSNorm(x) ⊙ g

  若 x 的变化主要是「整体尺度」方向，RMSNorm 一除就没了。
  ⇒ 那么 plus/minus/shuffled 都为 0.0000，不是「暗号没传过去」，
    是「tie」—— 两位数字分数相等。

这一刀验这一件事：
  1. logit(1) 与 logit(2) 的绝对值到底是多少（若完全相等，就是 tie）
  2. RMSNorm 前后，注入扰动各剩多少（相对）
  3. 把所有 32000 个 logit 都看：注入是否改变了 top-1？

只为报数。解释归提想法的人。
"""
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
    print("  logit 差「恰好等于基线」是不是 tie？注入后被 RMSNorm 吃掉多少？")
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
            store = {}

            def patch(m, a, o):
                hid = o[0] if isinstance(o, tuple) else o
                ch = hid.clone()
                ch[0, len(head) - 1] += shift.to(ch)
                return (ch,) + o[1:] if isinstance(o, tuple) else ch

            def pre_norm(m, a, o):
                hid = o[0] if isinstance(o, tuple) else o
                store["pre_norm"] = hid[0, -1].detach().float().clone()

            def post_norm(m, a, o):
                hid = o[0] if isinstance(o, tuple) else o
                store["post_norm"] = hid[0, -1].detach().float().clone()

            hk1 = layer.register_forward_hook(patch)
            hk2 = model.model.norm.register_forward_hook(pre_norm)
            # 最后一层后拿 pre-norm。norm 之后拿 post-norm：用 norm 的输出钩子
            def after_norm(m, a, o):
                hid = o[0] if isinstance(o, tuple) else o
                store["after_norm"] = hid[0, -1].detach().float().clone()
            hk3 = model.model.norm.register_forward_hook(after_norm)
            try:
                out = forward(ids)
            finally:
                hk1.remove()
                hk2.remove()
                hk3.remove()
            logits = out.logits[0, -1].float()
            return store, logits

        s0, lg0 = run(torch.zeros_like(delta))
        s1, lg1 = run(delta)

        print("=" * 78)
        print("A · 两个数字的 logit 绝对值（是 tie 还是一个占优）")
        print("=" * 78)
        print(f"  baseline: logit(1)={lg0[digit_ids[0]].item():.6f}  "
              f"logit(2)={lg0[digit_ids[1]].item():.6f}  "
              f"差={lg0[digit_ids[0]].item()-lg0[digit_ids[1]].item():.6f}")
        print(f"  +delta  : logit(1)={lg1[digit_ids[0]].item():.6f}  "
              f"logit(2)={lg1[digit_ids[1]].item():.6f}  "
              f"差={lg1[digit_ids[0]].item()-lg1[digit_ids[1]].item():.6f}")
        print(f"  ⇒ logit(1) 差 = {(lg1[digit_ids[0]]-lg0[digit_ids[0]]).item():+.8f}")
        print(f"  ⇒ logit(2) 差 = {(lg1[digit_ids[1]]-lg0[digit_ids[1]]).item():+.8f}")
        print()

        print("=" * 78)
        print("B · 全 32000 个 logit：注入改变了什么")
        print("=" * 78)
        dl = (lg1 - lg0)
        print(f"  ||Δlogits|| = {dl.norm().item():.6f}")
        print(f"  max|Δlogit| = {dl.abs().max().item():.6f}")
        print(f"  非零的 logit 数 = {(dl != 0).sum().item()} / {dl.numel()}")
        top0 = int(lg0.argmax())
        top1 = int(lg1.argmax())
        print(f"  baseline top-1 = {top0} ({tok.decode([top0])!r})")
        print(f"  +delta   top-1 = {top1} ({tok.decode([top1])!r})")
        print(f"  同一个? {top0 == top1}")
        print()
        print("  前 5 名（baseline）：")
        v, i = lg0.topk(5)
        for vv, ii in zip(v.tolist(), i.tolist()):
            print(f"    {vv:>10.4f}  id={ii}  {tok.decode([ii])!r}")
        print("  前 5 名（+delta）：")
        v, i = lg1.topk(5)
        for vv, ii in zip(v.tolist(), i.tolist()):
            print(f"    {vv:>10.4f}  id={ii}  {tok.decode([ii])!r}")
        print()

        print("=" * 78)
        print("C · 最后一层的 pre-norm / post-norm：扰动被吃掉多少")
        print("=" * 78)
        for key in ("pre_norm", "after_norm"):
            a, b = s0[key], s1[key]
            print(f"  {key}: ||Δ|| = {(b-a).norm().item():.6f}"
                  f"   相对 ||x|| = {(b-a).norm().item()/a.norm().item():.6f}")
        print()

    print("== 我没答什么 ==")
    print("  · 我只测了一个 prompt（空白 + a=1,b=2）。plus/minus/shuffled 四个方向没扫全。")
    print("  · 我没有解释「为什么 2.0625 这个差在注入后一位不动」——我只摆出")
    print("    ||Δlogits|| 与 Δ(logit1−logit2) 两个数，让它们自己说话。")
    print("  · 我没有说暗号能/不能转移。这一刀只问：物理层有没有东西到读出点。")


if __name__ == "__main__":
    main()
