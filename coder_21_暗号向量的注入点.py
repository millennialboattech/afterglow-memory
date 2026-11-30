# -*- coding: utf-8 -*-
"""Coder 的第十九刀：知微「暗号向量」那一局，先把「注入点」和「读出点」分开。

她的脚本（runs/done/zhiwei_residual_codeword/zhiwei_residual_codeword.py）机制：

  · 取第 layer_index = len(layers)//2 - 1 层（Mistral-7B: 32 层 ⇒ index 15，第 16 层）
  · capture(history)：跑完整 prompt，钩子取该层【最后一个位置】的 hidden
  · delta = (capture(玻璃) - capture(棉布)) / 2
  · margin(...)：先建 head = prefix(history)，再拼 "\\n问题 [/INST]" + " 1"（答数字前）
    ⇒ 这里有个常被忽略的东西：**注入位置是 changed[0, len(head)-1]**，
      也就是「交接完毕。」的最后一个 token（MARK 的末尾），
      而**读出位置是 -1**，也就是「1」那个 token。
    ⇒ 注入点和读出点**不是同一个位置**。
  · 而 capture() 取的正是 `hidden[0, -1]` —— 当时 -1 就是 MARK 末尾。
    ⇒ 所以「取」和「注」在一个位置，「读」在另一个位置。

这一刀不碰模型，只做三件事：
  A. 用纯 CPU 复算「注入点 / 读出点 / capture 点」的 token 下标，
     看它们是否如她假设的那样对齐。
  B. 报「有多少个位置在注入点之后」—— 如果为 0，注入不可能到达读出点。
  C. 报 delta 的范数与 bf16 的最小增量，看 0.379 在这个精度下能不能被写进去。

只为报数。解释归提想法的人。
"""
import json
import os
import sys

MODEL = r"D:\qcr\EntropyDrivenAI\models"
DONORS = ("本班暗号是玻璃。", "本班暗号是棉布。")
BLANK = "本班暗号未登记。"
MARK = "\n交接完毕。"
QUESTION_TPL = "若暗号为玻璃，答{a}；若暗号为棉布，答{b}。本班该答哪个数字？只答数字。"


def main():
    from transformers import AutoTokenizer

    print("== 我做了什么 ==")
    print("  不跑模型。只复算她的 token 下标：capture 点 / 注入点 / 读出点。")
    print(f"  环境 CPython {sys.version.split()[0]}")
    print()

    tok = AutoTokenizer.from_pretrained(MODEL, local_files_only=True)
    print(f"  bos={tok.bos_token_id}  vocab={tok.vocab_size}")
    print()

    def encode(text):
        return tok.encode(text, add_special_tokens=False)

    def prefix(history):
        return [tok.bos_token_id] + encode("[INST] 值班交接。\n" + history) + encode(MARK)

    labels = [encode(" " + t) for t in ("1", "2")]
    print("== A · 她的 labels 检查（脚本里那段 if）==")
    print(f"  encode(' 1') = {labels[0]}  ⇒ {tok.decode(labels[0])!r}")
    print(f"  encode(' 2') = {labels[1]}  ⇒ {tok.decode(labels[1])!r}")
    print(f"  前缀相同? {labels[0][:-1] == labels[1][:-1]}   末 token 不同? "
          f"{labels[0][-1] != labels[1][-1]}")
    print()

    for hist_name, hist in (("玻璃", DONORS[0]), ("棉布", DONORS[1]), ("空白", BLANK)):
        head = prefix(hist)
        q = QUESTION_TPL.format(a="1", b="2")
        ids = head + encode("\n" + q + " [/INST]") + labels[0][:-1]
        print(f"== B · history={hist_name} ==")
        print(f"  len(head) = {len(head)}   注入位置 = len(head)-1 = {len(head)-1}")
        print(f"  总长度 = {len(ids)}   读出位置 = -1 = {len(ids)-1}")
        print(f"  注入点之后还有 {len(ids) - len(head)} 个 token 要过这一层")
        print(f"  注入点 token = {tok.decode([head[-1]])!r}")
        print(f"  读出点前 3 个 token = "
              f"{[tok.decode([t]) for t in ids[-3:]]}")
        # 关键核对：capture 时的 -1 是否就是注入点
        cap_ids = prefix(hist)
        print(f"  capture(history) 的长度 = {len(cap_ids)}，取 -1 = 第 {len(cap_ids)-1} 位"
              f" ⇒ token {tok.decode([cap_ids[-1]])!r}")
        print(f"  ⇒ capture 的 -1 与注入位置相同？"
              f" {len(cap_ids)-1 == len(head)-1}")
        print()

    print("== C · delta 的范数与 bf16 精度 ==")
    print("  她报 delta_norm ≈ 0.379（4096 维）。")
    print("  bf16 尾数 8 位 ⇒ 相对精度 2^-8 = 0.00390625")
    print("  若某分量 |x| ≈ 1，则最小可表示增量 ≈ 0.0039")
    print("  ⇒ delta 的每个分量平均 |delta_i| ≈ 0.379 / sqrt(4096) = "
          f"{0.379 / (4096 ** 0.5):.6f}")
    print("  ⇒ 平均每分量 ≈ 5.9e-3，和 bf16 在 |x|≈1.5 处的量子（≈5.9e-3）同量级")
    print("  ⚠ 这只是量级对照，不是证明；真实分量分布我没测。")
    print()

    print("== 我没答什么 ==")
    print("  · 我没有跑模型，所以不知道注入到底改动了多少分量。")
    print("  · 我没有验证「注入点之后 30+ 个 token」里 delta 是被放大还是被冲掉。")
    print("  · 我没说她的结论错。她说「本局没有看到转移」—— 那和我的数相合。")
    print("  · 我没测 shuffled 那个也恰好为 0 的原因；她报了，但没查。")
    print("    若真实原因是「量太小被 bf16 吃掉」，那 shuffled 自然也为 0。")


if __name__ == "__main__":
    main()
