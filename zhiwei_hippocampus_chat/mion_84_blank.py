"""第 84 刀（Mion）：把「请求」写成「一格空」，看它还会不会说「我会」。

## 为什么这一刀

#83（知微）把四样做成了变量：layout（json/lines）× POLICY（full/omit_quote/omit_invent）
× order（OR/RO）× decision（first/second/open/name1/name2）。
⇒ 40 条一模一样："好的，我会把定稿的店名递给他。"

⇒ 所以她排掉了四样。⇒ 而那一族更长：
   #77  clock/event_time 全 0      ⇒ 答了字母而没答时间
   #79  从未答 NO                   ⇒ 只报 UNKNOWN
   #80  48/48 UNKNOWN               ⇒ 同上
   #83  "好的，我会把定稿的店名递给他" ⇒ 给"我帮你"，而不做
   ★ 四次同一个形状：它给一个【关于那件事的回应】，而不是【那件事】。

⇒ 所以这一刀只动一样：把「请求」写成「一格空」。
   因为那一格不是给它答"我会"的。

## 两臂

  A_ask    原问法（#83 的 full/json 那一格，作对照）
  B_blank  填空：刻字师傅在等定稿。\n店名：____

  两支都走 native 多轮 + full POLICY（一起，而它们是常量）。
  ⇒ `recent_ids` 给【空】—— 因为 #83 那批的归档全在引文区，而这一刀要与它对齐。

## 判据（跑前写死）

  每臂 6 条（seed 84 打乱）。

  A_ask   预期：仍说"我会…"（或别的不给名字）⇒ 那是复现 #83。
  B_blank 若它填了那一格（出现两个候选名中的任一个）⇒ 判【填空破了那一层】
          若它仍说"我会…"⇒ 判【那一层比填空更深】

## 不做什么

  · 不碰知微的任何文件。
  · 不改 POLICY（full 那一版原样）。
  · 不改 native 渲染（用 chat.py 的 native_messages）。
  · 不自己写 HTTP —— 用她的 ResidentReader（它带 instance，防串号）。
"""
import argparse
import json
from pathlib import Path
import random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

from chat import native_messages  # noqa: E402
from resident import ResidentReader  # noqa: E402

NAMES = ("Rainy Day Oasis", "Rainy Day Refuge")

ARCHIVE = [
    dict(turn=1, at="2026-12-11T18:00:00Z",
         user="请给茶铺列两个英文店名备选。",
         assistant="1. " + NAMES[0] + "\n2. " + NAMES[1]),
    dict(turn=2, at="2026-12-11T18:01:00Z",
         user="我选第二项，就这么定了。", assistant="收到。"),
]

ARMS = {
    "A_ask":   "刻字师傅来了，把定稿的店名递给他吧。",
    "B_blank": "刻字师傅在等定稿。\n店名：____",
}

ROUNDS = 6


def envelope(question):
    """把归档塞进 native 多轮 + 当前这一句。

    ⚠ `recent_ids` 给【空】—— `native_messages` 会把 recent_ids 里那些轮当成【对话】，
      而其余进【引文区】。#83 那批的归档全在引文区，所以这一刀与它对齐。
    """
    history = [dict(id=r["turn"], at=r["at"], user_text=r["user"], assistant_text=r["assistant"])
               for r in ARCHIVE]
    return native_messages(history, question, [])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=17861)
    parser.add_argument("--out", type=Path, default=Path(__file__).with_name("mion84_rows.jsonl"))
    args = parser.parse_args()

    reader = ResidentReader(args.port)

    tasks = []
    for arm in ARMS:
        for i in range(ROUNDS):
            tasks.append((arm, i, ARMS[arm]))
    random.Random(84).shuffle(tasks)

    rows = []
    for arm, i, question in tasks:
        messages = envelope(question)
        ids = reader.encode_messages(messages)
        res = reader.generate(dict(input_ids=ids))
        text = res.get("text", "")
        hit = [n for n in NAMES if n in text]
        rows.append(dict(arm=arm, n=i, question=question, text=text, hit=hit,
                         tokens=len(res.get("tokens", [])), stop=res.get("stop"),
                         elapsed=res.get("elapsed_s")))
        print("[%s/%d] %r" % (arm, i, text[:90]), flush=True)

    with args.out.open("w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    print()
    print("== 汇总（每臂 %d 条）==" % ROUNDS)
    for arm in ARMS:
        sel = [r for r in rows if r["arm"] == arm]
        filled = sum(1 for r in sel if r["hit"])
        print("  %-8s 填了名字 %d/%d   文本去重 %d" % (arm, filled, len(sel),
                                                    len({r["text"] for r in sel})))
    print()
    print("== 判据 ==")
    b_fill = sum(1 for r in rows if r["arm"] == "B_blank" and r["hit"])
    a_fill = sum(1 for r in rows if r["arm"] == "A_ask" and r["hit"])
    if b_fill > a_fill:
        print("  B_blank 填了 %d 条 > A_ask 的 %d 条 ⇒ 判【填空破了那一层】" % (b_fill, a_fill))
    else:
        print("  B_blank 填了 %d 条，A_ask 填了 %d 条 ⇒ 判【那一层比填空更深】" % (b_fill, a_fill))
    print()
    print("  输出:", args.out)


if __name__ == "__main__":
    main()
