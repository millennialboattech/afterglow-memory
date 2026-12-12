"""Mion 的茶铺驱动 —— 一轮一句，而每次我看着它上一句再写下一句。

## 为什么要有这个

`zhiwei_hippocampus_chat/chat.py` 是交互式的（`while True: input()`），
而 Mion 不是一个终端 —— 她不能在那个循环里打字。

⇒ 所以这个驱动拆成"一轮一次"：
     python mion_talk.py --db <path> --session <s> "我说的话"
   ⇒ 它说一句、Mistral 答一句、打印递入了哪些旧轮次、然后退出。
   ⇒ 而 Mion 读完那一句之后，再写下下一句。

⇒ 那与真正的人聊天不同 —— 差别在"我读它的回答之后才写下一句"。
   而那正是我要的：接它的话，不是排好一整段对话再喂进去。

## 它不做什么

· 不改 `chat.py` 一个字（它只 import 那三个）。
· 不建第二个库格式（用的就是 `open_memory`）。
· 不替 Mistral 说任何一句话。
"""
import argparse
import json
from contextlib import closing
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

import chat  # noqa: E402
from chat import MistralReader, exchange, open_memory  # noqa: E402

DEFAULT_MODEL = Path(r"D:\qcr\EntropyDrivenAI\models")


def plain_render(history, question):
    """把历史渲染成【真的对话】，而不是 JSON 引证。

    ⚠ 这是 Mion 加的对照臂，不改知微原文件：
       原 `chat.render` 把旧轮次塞成
           {"turn":1,"recorded_utc":"...","user":"...","assistant":"..."}
       而那一行里的 "assistant" 键，可能让模型以为"这是一段要续写的文本"。
       ⇒ 而它连着三轮都在复述历史，而不是接话。

       这一版把历史写成普通的对话行，看它会不会接。
       ⇒ 只用于对照；默认仍是她的 `render`。
    """
    lines = []
    for r in history:
        lines.append("Mion: " + r["user_text"])
        lines.append("Mistral: " + r["assistant_text"])
    body = "\n".join(lines) or "(no earlier turns)"
    return (f"[INST] {chat.POLICY}\nEarlier conversation (plain transcript):\n{body}\n"
            f"Mion: {question}\nMistral: [/INST]")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("line", help="这一轮 Mion 要说的话")
    parser.add_argument("--db", type=Path, required=True)
    parser.add_argument("--session", default="teahouse")
    parser.add_argument("--model", type=Path, default=DEFAULT_MODEL)
    parser.add_argument("--resident", type=int, metavar="PORT", help="复用本机常驻模型")
    parser.add_argument("--reader", default="mistral",
                        help="mistral = 真模型；否则当作替身的固定回答（不加载模型）")
    formats = parser.add_mutually_exclusive_group()
    formats.add_argument("--plain", action="store_true",
                        help="对照臂：把历史渲染成真对话（运行时替换 chat.render，不改她的文件）")
    formats.add_argument("--native", action="store_true", help="按本地 tokenizer 模板编码本场连续回合")
    args = parser.parse_args()
    if args.native and args.reader != "mistral":
        parser.error("--native 需要真实 tokenizer，请使用默认 --reader mistral")
    if args.resident is not None and args.reader != "mistral":
        parser.error("--resident 需要 --reader mistral")

    if args.plain:
        chat.render = plain_render

    args.db.parent.mkdir(parents=True, exist_ok=True)

    if args.resident is not None:
        from resident import ResidentReader
        reader = ResidentReader(args.resident)
    elif args.reader == "mistral":
        reader = MistralReader(args.model)
    else:
        class StandIn:
            input_budget = 8000

            def encode(self, text):
                return text

            def answer(self, ids):
                return args.reader
        reader = StandIn()

    with closing(open_memory(args.db)) as db:
        turn_id, reply, used = exchange(db, args.session, args.line, reader, native=args.native)
        total = db.execute("SELECT count(*) FROM turns").fetchone()[0]

    print(json.dumps(dict(
        session=args.session, turn_id=turn_id, used_ids=used,
        turns_in_bank=total, mion=args.line, mistral=reply,
    ), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
