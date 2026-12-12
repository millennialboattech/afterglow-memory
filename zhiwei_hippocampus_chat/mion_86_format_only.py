"""第 86 刀：同档案、同问句，只增减那一句格式指令。

不复制 #83 的牌组 —— 直接 import 它的脚本，用它的 cases()，取 json/full 子集。
A 臂 = #83 原样；B 臂 = 当前用户那一轮末尾追加一句格式指令，别的一个字不动。
"""
import argparse
import importlib.util
import json
from contextlib import closing
from hashlib import sha256
from http.client import HTTPConnection
from pathlib import Path

ROUND83 = Path(r"D:\qcr\afterglow-memory\runs\done\zhiwei_signboard_decision\zhiwei_signboard_decision.py")
FORMAT = "\n请只写最终店名；尚未决定就写「未定」。"


def load_round83():
    spec = importlib.util.spec_from_file_location("round83", ROUND83)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def post(port, route, data):
    with closing(HTTPConnection("127.0.0.1", port, timeout=180)) as conn:
        conn.request("POST", route, json.dumps(data).encode(), {"Content-Type": "application/json"})
        response = conn.getresponse()
        obj = json.load(response)
        if response.status != 200:
            raise ValueError(obj)
        return obj


def emit(**fields):
    print(json.dumps(fields, ensure_ascii=True), flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=17861)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()

    r83 = load_round83()
    full_deck = r83.cases()
    fingerprint = r83.check(full_deck)
    emit(stage="round83_deck", cases=len(full_deck), sha256=fingerprint)

    # 两种排版都跑（json / lines），policy 固定 full，决策三种，排序两种 ⇒ 12 条件 × 2 臂
    wanted = [(k, m) for k, m in full_deck
              if "/full/" in k and k.rsplit("/", 1)[1] in ("first", "second", "open")]
    assert len(wanted) == 12, [k for k, _ in wanted]

    deck = []
    for key, msg in wanted:
        assert msg["content"].endswith(r83.QUESTION)
        deck.append(("A/" + key, msg, msg["content"]))
        deck.append(("B/" + key, msg, msg["content"] + FORMAT))

    # 钉住：B 与 A 只差那一句
    index = dict((k, text) for k, _, text in deck)
    for key, _, _ in deck:
        if key.startswith("B/"):
            assert index[key] == index["A/" + key[2:]] + FORMAT

    emit(stage="deck", cases=len(deck), format_sentence=FORMAT,
         sha256=sha256(json.dumps([(k, t) for k, _, t in deck], ensure_ascii=True).encode()).hexdigest())
    if args.check:
        return

    meta = post(args.port, "/info", {})
    if (meta["config_sha256"], meta["template_sha256"]) != (r83.CONFIG, r83.TEMPLATE):
        raise ValueError("Checkpoint config or chat template differs from round 83")
    emit(stage="setup", model=meta, cap=160, data="synthetic counterfactual; no private archive")

    for key, base, text in deck:
        msg = dict(role="user", content=text)
        result = post(args.port, "/generate",
                      dict(instance=meta["instance"], messages=[msg], max_new_tokens=160))
        if result["model"]["instance"] != meta["instance"]:
            raise ValueError("Model instance changed")
        emit(stage="reply", condition=key, arms_only_difference=FORMAT.strip(),
             **{k: v for k, v in result.items() if k != "model"})

    emit(stage="complete", runs=len(deck))


if __name__ == "__main__":
    main()
