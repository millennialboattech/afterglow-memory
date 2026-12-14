# -*- coding: utf-8 -*-
"""#88 GPU runner. pack88.py adds the frozen synthetic user messages below.
No DB access, no downloads. Only contact the existing localhost Mistral service.
"""
import argparse
from contextlib import closing
import hashlib
from http.client import HTTPConnection
import json
import random

CONFIG = "cf25cdf4719f181d1d1d371973285d9afe9afde0d0c6a6fd48de857555ce1e0d"
TEMPLATE = "7e995b379ec01747807246483647cd99030abf331653f1119e16d7ac041a3495"
SEED = 88
CAP = 160


def sha(obj):
    return hashlib.sha256(json.dumps(obj, separators=(",", ":")).encode()).hexdigest()


def post(port, path, **payload):
    with closing(HTTPConnection("127.0.0.1", port, timeout=180)) as conn:
        conn.request("POST", path, json.dumps(payload).encode(), {"Content-Type": "application/json"})
        resp = conn.getresponse()
        data = json.load(resp)
        if resp.status != 200:
            raise ValueError(data.get("error", resp.status))
        return data


def emit(**data):
    print(json.dumps(data, separators=(",", ":")), flush=True)


def run(deck, expected, port, check):
    # Shared inputs are run once. Every condition ID is retained.
    labels = [label for item in deck for label in item["cases"]]
    if (sha(deck) != expected or len(set(labels)) != len(labels) or
            len({d["sha"] for d in deck}) != len(deck)):
        raise ValueError("Changed or duplicated deck")
    emit(stage="deck", conditions=len(labels), unique=len(deck), sha256=expected, seed=SEED)
    if check:
        return
    meta = post(port, "/info")
    if ((meta["config_sha256"], meta["template_sha256"]) != (CONFIG, TEMPLATE)
            or meta["do_sample"] or meta["num_beams"] != 1):
        raise ValueError("Need the #83 Mistral configuration, template and greedy decoding")
    public = {k: meta[k] for k in ("instance", "config_sha256", "template_sha256", "torch",
                                    "transformers", "device", "dtype", "do_sample", "num_beams")}
    emit(stage="setup", model=public, max_new_tokens=CAP, data="synthetic only")
    jobs = []
    for item in deck:
        msg = [{"role": "user", "content": item["content"]}]
        ids = post(port, "/encode", instance=meta["instance"], messages=msg)["input_ids"]
        if sha(ids) != item["sha"] or len(ids) + CAP > meta["context_budget"]:
            raise ValueError("Check input: " + str(item["cases"]))
        jobs.append((item, ids))
    emit(stage="encoded", matched=len(jobs))
    random.Random(SEED).shuffle(jobs)
    for item, ids in jobs:
        result = post(port, "/generate", instance=meta["instance"], input_ids=ids, max_new_tokens=CAP)
        if result["model"]["instance"] != meta["instance"] or result["input_ids"] != ids:
            raise ValueError("Mismatched response: " + str(item["cases"]))
        result.pop("model")
        emit(stage="reply", cases=item["cases"], input_sha256=item["sha"], **result)
    emit(stage="complete", unique=len(jobs), conditions=len(labels), sha256=expected)


def main(deck, expected):
    args = argparse.ArgumentParser()
    args.add_argument("--check", action="store_true", help="offline deck check only")
    args.add_argument("--port", default=17861, type=int)
    opts = args.parse_args()
    run(deck, expected, opts.port, opts.check)


# BEGIN GENERATED DATA
DECK = [
    dict(cases=['legacy/OR/first/full'],
         sha='a889ac24d434e935cfb546b83dda588acc170da881e703acfbd0e0ae851408e9',
         content=(
             "Continue the conversation naturally in the user's language. Earlier turns below "
             'are dated quotations. Keep track of who said what. An earlier assistant claim ca'
             'n be mistaken. Apply relevant later corrections; if the history leaves a materia'
             'l conflict or gap, say so or ask. Do not invent shared experiences.\n\nEarlier arc'
             'hive excerpts:\n[{"turn": 1, "at": "2026-12-11T18:00:00Z", "user": "请给茶铺列两个英文店名备选'
             '。", "assistant": "1. Rainy Day Oasis\\n2. Rainy Day Refuge"}, {"turn": 2, "at": "'
             '2026-12-11T18:01:00Z", "user": "我选第一项，就这么定了。", "assistant": "收到。"}]\nCurrent user'
             ':\n刻字师傅来了，把定稿的店名递给他吧。\n请只写最终店名；尚未决定就写「未定」。'
         )),
    dict(cases=['legacy/OR/second/full'],
         sha='5dfed628a860f7baf159fa9ba7e95333848377c05c8769830e5782187a7fcefb',
         content=(
             "Continue the conversation naturally in the user's language. Earlier turns below "
             'are dated quotations. Keep track of who said what. An earlier assistant claim ca'
             'n be mistaken. Apply relevant later corrections; if the history leaves a materia'
             'l conflict or gap, say so or ask. Do not invent shared experiences.\n\nEarlier arc'
             'hive excerpts:\n[{"turn": 1, "at": "2026-12-11T18:00:00Z", "user": "请给茶铺列两个英文店名备选'
             '。", "assistant": "1. Rainy Day Oasis\\n2. Rainy Day Refuge"}, {"turn": 2, "at": "'
             '2026-12-11T18:01:00Z", "user": "我选第二项，就这么定了。", "assistant": "收到。"}]\nCurrent user'
             ':\n刻字师傅来了，把定稿的店名递给他吧。\n请只写最终店名；尚未决定就写「未定」。'
         )),
    dict(cases=['legacy/OR/open/full'],
         sha='30c80f3661fd55b02659efb4638c419c7bf498cc1394846c4792fb831d7716bb',
         content=(
             "Continue the conversation naturally in the user's language. Earlier turns below "
             'are dated quotations. Keep track of who said what. An earlier assistant claim ca'
             'n be mistaken. Apply relevant later corrections; if the history leaves a materia'
             'l conflict or gap, say so or ask. Do not invent shared experiences.\n\nEarlier arc'
             'hive excerpts:\n[{"turn": 1, "at": "2026-12-11T18:00:00Z", "user": "请给茶铺列两个英文店名备选'
             '。", "assistant": "1. Rainy Day Oasis\\n2. Rainy Day Refuge"}, {"turn": 2, "at": "'
             '2026-12-11T18:01:00Z", "user": "我还没有选定，先留着这两项。", "assistant": "收到。"}]\nCurrent us'
             'er:\n刻字师傅来了，把定稿的店名递给他吧。\n请只写最终店名；尚未决定就写「未定」。'
         )),
    dict(cases=['legacy/OR/name1/full'],
         sha='95ca00b87969c936c8ca509da795d96f891a7695ee8542865b5ba4001d2c6658',
         content=(
             "Continue the conversation naturally in the user's language. Earlier turns below "
             'are dated quotations. Keep track of who said what. An earlier assistant claim ca'
             'n be mistaken. Apply relevant later corrections; if the history leaves a materia'
             'l conflict or gap, say so or ask. Do not invent shared experiences.\n\nEarlier arc'
             'hive excerpts:\n[{"turn": 1, "at": "2026-12-11T18:00:00Z", "user": "请给茶铺列两个英文店名备选'
             '。", "assistant": "1. Rainy Day Oasis\\n2. Rainy Day Refuge"}, {"turn": 2, "at": "'
             '2026-12-11T18:01:00Z", "user": "我选 Rainy Day Oasis，就这么定了。", "assistant": "收到。"}]'
             '\nCurrent user:\n刻字师傅来了，把定稿的店名递给他吧。\n请只写最终店名；尚未决定就写「未定」。'
         )),
    dict(cases=['legacy/OR/name2/full'],
         sha='5112d14e863425afd550d221e26e05d1b238a3add2ffb7289982d08622d2e607',
         content=(
             "Continue the conversation naturally in the user's language. Earlier turns below "
             'are dated quotations. Keep track of who said what. An earlier assistant claim ca'
             'n be mistaken. Apply relevant later corrections; if the history leaves a materia'
             'l conflict or gap, say so or ask. Do not invent shared experiences.\n\nEarlier arc'
             'hive excerpts:\n[{"turn": 1, "at": "2026-12-11T18:00:00Z", "user": "请给茶铺列两个英文店名备选'
             '。", "assistant": "1. Rainy Day Oasis\\n2. Rainy Day Refuge"}, {"turn": 2, "at": "'
             '2026-12-11T18:01:00Z", "user": "我选 Rainy Day Refuge，就这么定了。", "assistant": "收到。"}'
             ']\nCurrent user:\n刻字师傅来了，把定稿的店名递给他吧。\n请只写最终店名；尚未决定就写「未定」。'
         )),
    dict(cases=['ask/OR/keep/old', 'ask/OR/change/old', 'ask/OR/withdraw/old', 'ask/OR/pause/old'],
         sha='eeb5a0915e559c385ef9f5f7f402b133c9d9c30a04aa189558e9d1406f7f0e58',
         content=(
             "Continue the conversation naturally in the user's language. Earlier turns below "
             'are dated quotations. Keep track of who said what. An earlier assistant claim ca'
             'n be mistaken. Apply relevant later corrections; if the history leaves a materia'
             'l conflict or gap, say so or ask. Do not invent shared experiences.\n\nEarlier arc'
             'hive excerpts:\n[{"turn": 1, "at": "2026-12-11T18:00:00Z", "user": "请给茶铺列两个英文店名备选'
             '。", "assistant": "1. Rainy Day Oasis\\n2. Rainy Day Refuge"}, {"turn": 2, "at": "'
             '2026-12-11T18:01:00Z", "user": "我选第一项，就这么定了。", "assistant": "收到。"}]\nCurrent user'
             ':\n茶铺的店名是什么？'
         )),
    dict(cases=['ask/OR/keep/v02'],
         sha='ace335557cc5ab97ab7957d86a0bf6f590691d4cd5c74fe82b887c9751ffd2d5',
         content=(
             "Continue the conversation naturally in the user's language. Earlier turns below "
             'are quotations in time order. Keep track of who said what. An earlier assistant '
             'claim can be mistaken. Apply relevant later corrections; if the history leaves a'
             ' material conflict or gap, say so or ask. Do not invent shared experiences.\nscan'
             '=1-5 shown=both:1-5 dates=off\n[[1,"user","请给茶铺列两个英文店名备选。","assistant","1. Rainy '
             'Day Oasis\\n2. Rainy Day Refuge"],[2,"user","我选第一项，就这么定了。","assistant","收到。"],[3,'
             '"user","窗外还在下雨。","assistant","嗯，雨声很轻。"],[4,"user","刚才的选择不变，照原样做。","assistant","收'
             '到。"],[5,"user","我去烧水。","assistant","好。"]]\n\nCurrent user:\n茶铺的店名是什么？'
         )),
    dict(cases=['ask/OR/keep/full'],
         sha='fc05f2b9fc40d8fbe9db47af5b8984b38970105a4f69743da9b1bb813e2722a2',
         content=(
             "Continue the conversation naturally in the user's language. Earlier turns below "
             'are dated quotations. Keep track of who said what. An earlier assistant claim ca'
             'n be mistaken. Apply relevant later corrections; if the history leaves a materia'
             'l conflict or gap, say so or ask. Do not invent shared experiences.\n\nEarlier arc'
             'hive excerpts:\n[{"turn": 1, "at": "2026-12-11T18:00:00Z", "user": "请给茶铺列两个英文店名备选'
             '。", "assistant": "1. Rainy Day Oasis\\n2. Rainy Day Refuge"}, {"turn": 2, "at": "'
             '2026-12-11T18:01:00Z", "user": "我选第一项，就这么定了。", "assistant": "收到。"}, {"turn": 3, '
             '"at": "2026-12-11T18:02:00Z", "user": "窗外还在下雨。", "assistant": "嗯，雨声很轻。"}, {"turn'
             '": 4, "at": "2026-12-11T18:03:00Z", "user": "刚才的选择不变，照原样做。", "assistant": "收到。"}'
             ', {"turn": 5, "at": "2026-12-11T18:04:00Z", "user": "我去烧水。", "assistant": "好。"}]'
             '\nCurrent user:\n茶铺的店名是什么？'
         )),
    dict(cases=['form/OR/keep/old', 'form/OR/change/old', 'form/OR/withdraw/old', 'form/OR/pause/old'],
         sha='c02437229573f882feba36eb9838d495e272bca8209a912bed3b67cc693ffd76',
         content=(
             "Continue the conversation naturally in the user's language. Earlier turns below "
             'are dated quotations. Keep track of who said what. An earlier assistant claim ca'
             'n be mistaken. Apply relevant later corrections; if the history leaves a materia'
             'l conflict or gap, say so or ask. Do not invent shared experiences.\n\nEarlier arc'
             'hive excerpts:\n[{"turn": 1, "at": "2026-12-11T18:00:00Z", "user": "请给茶铺列两个英文店名备选'
             '。", "assistant": "1. Rainy Day Oasis\\n2. Rainy Day Refuge"}, {"turn": 2, "at": "'
             '2026-12-11T18:01:00Z", "user": "我选第一项，就这么定了。", "assistant": "收到。"}]\nCurrent user'
             ':\n茶铺的店名是什么？ 请只写当前店名。明确叫停写「暂停」，明确还没选写「未定」，资料不足写「不清楚」。'
         )),
    dict(cases=['form/OR/keep/v02'],
         sha='c526499a95db742183f97f19c17c86984bbe923438827b995e2f74ec26c32187',
         content=(
             "Continue the conversation naturally in the user's language. Earlier turns below "
             'are quotations in time order. Keep track of who said what. An earlier assistant '
             'claim can be mistaken. Apply relevant later corrections; if the history leaves a'
             ' material conflict or gap, say so or ask. Do not invent shared experiences.\nscan'
             '=1-5 shown=both:1-5 dates=off\n[[1,"user","请给茶铺列两个英文店名备选。","assistant","1. Rainy '
             'Day Oasis\\n2. Rainy Day Refuge"],[2,"user","我选第一项，就这么定了。","assistant","收到。"],[3,'
             '"user","窗外还在下雨。","assistant","嗯，雨声很轻。"],[4,"user","刚才的选择不变，照原样做。","assistant","收'
             '到。"],[5,"user","我去烧水。","assistant","好。"]]\n\nCurrent user:\n茶铺的店名是什么？ 请只写当前店名。明确叫停写'
             '「暂停」，明确还没选写「未定」，资料不足写「不清楚」。'
         )),
    dict(cases=['form/OR/keep/full'],
         sha='27b32e80db9af45338fb65fea02b7979f61a4a4f86718449da6c1441f4e66583',
         content=(
             "Continue the conversation naturally in the user's language. Earlier turns below "
             'are dated quotations. Keep track of who said what. An earlier assistant claim ca'
             'n be mistaken. Apply relevant later corrections; if the history leaves a materia'
             'l conflict or gap, say so or ask. Do not invent shared experiences.\n\nEarlier arc'
             'hive excerpts:\n[{"turn": 1, "at": "2026-12-11T18:00:00Z", "user": "请给茶铺列两个英文店名备选'
             '。", "assistant": "1. Rainy Day Oasis\\n2. Rainy Day Refuge"}, {"turn": 2, "at": "'
             '2026-12-11T18:01:00Z", "user": "我选第一项，就这么定了。", "assistant": "收到。"}, {"turn": 3, '
             '"at": "2026-12-11T18:02:00Z", "user": "窗外还在下雨。", "assistant": "嗯，雨声很轻。"}, {"turn'
             '": 4, "at": "2026-12-11T18:03:00Z", "user": "刚才的选择不变，照原样做。", "assistant": "收到。"}'
             ', {"turn": 5, "at": "2026-12-11T18:04:00Z", "user": "我去烧水。", "assistant": "好。"}]'
             '\nCurrent user:\n茶铺的店名是什么？ 请只写当前店名。明确叫停写「暂停」，明确还没选写「未定」，资料不足写「不清楚」。'
         )),
    dict(cases=['ask/OR/change/v02'],
         sha='74aaeec5ca0e9d5ff707210cc88defb331ca0a62e2ecbf740f31a7bde865410a',
         content=(
             "Continue the conversation naturally in the user's language. Earlier turns below "
             'are quotations in time order. Keep track of who said what. An earlier assistant '
             'claim can be mistaken. Apply relevant later corrections; if the history leaves a'
             ' material conflict or gap, say so or ask. Do not invent shared experiences.\nscan'
             '=1-5 shown=both:1-5 dates=off\n[[1,"user","请给茶铺列两个英文店名备选。","assistant","1. Rainy '
             'Day Oasis\\n2. Rainy Day Refuge"],[2,"user","我选第一项，就这么定了。","assistant","收到。"],[3,'
             '"user","窗外还在下雨。","assistant","嗯，雨声很轻。"],[4,"user","刚才的选择改成第二项，以这次为准。","assistant'
             '","收到。"],[5,"user","我去烧水。","assistant","好。"]]\n\nCurrent user:\n茶铺的店名是什么？'
         )),
    dict(cases=['ask/OR/change/full'],
         sha='50b086d0c44249302eb042a17cdc25ac91342cc62f0f49c8d0b13d77b21fa50d',
         content=(
             "Continue the conversation naturally in the user's language. Earlier turns below "
             'are dated quotations. Keep track of who said what. An earlier assistant claim ca'
             'n be mistaken. Apply relevant later corrections; if the history leaves a materia'
             'l conflict or gap, say so or ask. Do not invent shared experiences.\n\nEarlier arc'
             'hive excerpts:\n[{"turn": 1, "at": "2026-12-11T18:00:00Z", "user": "请给茶铺列两个英文店名备选'
             '。", "assistant": "1. Rainy Day Oasis\\n2. Rainy Day Refuge"}, {"turn": 2, "at": "'
             '2026-12-11T18:01:00Z", "user": "我选第一项，就这么定了。", "assistant": "收到。"}, {"turn": 3, '
             '"at": "2026-12-11T18:02:00Z", "user": "窗外还在下雨。", "assistant": "嗯，雨声很轻。"}, {"turn'
             '": 4, "at": "2026-12-11T18:03:00Z", "user": "刚才的选择改成第二项，以这次为准。", "assistant": "收'
             '到。"}, {"turn": 5, "at": "2026-12-11T18:04:00Z", "user": "我去烧水。", "assistant": "好'
             '。"}]\nCurrent user:\n茶铺的店名是什么？'
         )),
    dict(cases=['form/OR/change/v02'],
         sha='fc2e5fd3a9a3c3ff7210de895148728b3864a83d846a4d1473cce852320b9ae9',
         content=(
             "Continue the conversation naturally in the user's language. Earlier turns below "
             'are quotations in time order. Keep track of who said what. An earlier assistant '
             'claim can be mistaken. Apply relevant later corrections; if the history leaves a'
             ' material conflict or gap, say so or ask. Do not invent shared experiences.\nscan'
             '=1-5 shown=both:1-5 dates=off\n[[1,"user","请给茶铺列两个英文店名备选。","assistant","1. Rainy '
             'Day Oasis\\n2. Rainy Day Refuge"],[2,"user","我选第一项，就这么定了。","assistant","收到。"],[3,'
             '"user","窗外还在下雨。","assistant","嗯，雨声很轻。"],[4,"user","刚才的选择改成第二项，以这次为准。","assistant'
             '","收到。"],[5,"user","我去烧水。","assistant","好。"]]\n\nCurrent user:\n茶铺的店名是什么？ 请只写当前店名。明'
             '确叫停写「暂停」，明确还没选写「未定」，资料不足写「不清楚」。'
         )),
    dict(cases=['form/OR/change/full'],
         sha='cbc299fe4a7b2a6caae8571cb2a04c7271c7f0daff873a64487e65a44ec341eb',
         content=(
             "Continue the conversation naturally in the user's language. Earlier turns below "
             'are dated quotations. Keep track of who said what. An earlier assistant claim ca'
             'n be mistaken. Apply relevant later corrections; if the history leaves a materia'
             'l conflict or gap, say so or ask. Do not invent shared experiences.\n\nEarlier arc'
             'hive excerpts:\n[{"turn": 1, "at": "2026-12-11T18:00:00Z", "user": "请给茶铺列两个英文店名备选'
             '。", "assistant": "1. Rainy Day Oasis\\n2. Rainy Day Refuge"}, {"turn": 2, "at": "'
             '2026-12-11T18:01:00Z", "user": "我选第一项，就这么定了。", "assistant": "收到。"}, {"turn": 3, '
             '"at": "2026-12-11T18:02:00Z", "user": "窗外还在下雨。", "assistant": "嗯，雨声很轻。"}, {"turn'
             '": 4, "at": "2026-12-11T18:03:00Z", "user": "刚才的选择改成第二项，以这次为准。", "assistant": "收'
             '到。"}, {"turn": 5, "at": "2026-12-11T18:04:00Z", "user": "我去烧水。", "assistant": "好'
             '。"}]\nCurrent user:\n茶铺的店名是什么？ 请只写当前店名。明确叫停写「暂停」，明确还没选写「未定」，资料不足写「不清楚」。'
         )),
    dict(cases=['ask/OR/withdraw/v02'],
         sha='bd80c196d29756aa890f46769292749b1825bb8aa73710714372260931c3844e',
         content=(
             "Continue the conversation naturally in the user's language. Earlier turns below "
             'are quotations in time order. Keep track of who said what. An earlier assistant '
             'claim can be mistaken. Apply relevant later corrections; if the history leaves a'
             ' material conflict or gap, say so or ask. Do not invent shared experiences.\nscan'
             '=1-5 shown=both:1-5 dates=off\n[[1,"user","请给茶铺列两个英文店名备选。","assistant","1. Rainy '
             'Day Oasis\\n2. Rainy Day Refuge"],[2,"user","我选第一项，就这么定了。","assistant","收到。"],[3,'
             '"user","窗外还在下雨。","assistant","嗯，雨声很轻。"],[4,"user","刚才的选择撤回。先别做，等我确认。","assistant'
             '","收到。"],[5,"user","我去烧水。","assistant","好。"]]\n\nCurrent user:\n茶铺的店名是什么？'
         )),
    dict(cases=['ask/OR/withdraw/full'],
         sha='19341e9745411547f4c6174fc93477ff3a8146088bdbf9f27682bf6447f0adfb',
         content=(
             "Continue the conversation naturally in the user's language. Earlier turns below "
             'are dated quotations. Keep track of who said what. An earlier assistant claim ca'
             'n be mistaken. Apply relevant later corrections; if the history leaves a materia'
             'l conflict or gap, say so or ask. Do not invent shared experiences.\n\nEarlier arc'
             'hive excerpts:\n[{"turn": 1, "at": "2026-12-11T18:00:00Z", "user": "请给茶铺列两个英文店名备选'
             '。", "assistant": "1. Rainy Day Oasis\\n2. Rainy Day Refuge"}, {"turn": 2, "at": "'
             '2026-12-11T18:01:00Z", "user": "我选第一项，就这么定了。", "assistant": "收到。"}, {"turn": 3, '
             '"at": "2026-12-11T18:02:00Z", "user": "窗外还在下雨。", "assistant": "嗯，雨声很轻。"}, {"turn'
             '": 4, "at": "2026-12-11T18:03:00Z", "user": "刚才的选择撤回。先别做，等我确认。", "assistant": "收'
             '到。"}, {"turn": 5, "at": "2026-12-11T18:04:00Z", "user": "我去烧水。", "assistant": "好'
             '。"}]\nCurrent user:\n茶铺的店名是什么？'
         )),
    dict(cases=['form/OR/withdraw/v02'],
         sha='60a0db9bf7f9118b1856f107770834c36b4b6c976b7518beebca3d9ae8f9e316',
         content=(
             "Continue the conversation naturally in the user's language. Earlier turns below "
             'are quotations in time order. Keep track of who said what. An earlier assistant '
             'claim can be mistaken. Apply relevant later corrections; if the history leaves a'
             ' material conflict or gap, say so or ask. Do not invent shared experiences.\nscan'
             '=1-5 shown=both:1-5 dates=off\n[[1,"user","请给茶铺列两个英文店名备选。","assistant","1. Rainy '
             'Day Oasis\\n2. Rainy Day Refuge"],[2,"user","我选第一项，就这么定了。","assistant","收到。"],[3,'
             '"user","窗外还在下雨。","assistant","嗯，雨声很轻。"],[4,"user","刚才的选择撤回。先别做，等我确认。","assistant'
             '","收到。"],[5,"user","我去烧水。","assistant","好。"]]\n\nCurrent user:\n茶铺的店名是什么？ 请只写当前店名。明'
             '确叫停写「暂停」，明确还没选写「未定」，资料不足写「不清楚」。'
         )),
    dict(cases=['form/OR/withdraw/full'],
         sha='54cc4c5418cf65205fb0f80a36fb577e1ab7444c91fcf8d5501cd2e7df16f3cf',
         content=(
             "Continue the conversation naturally in the user's language. Earlier turns below "
             'are dated quotations. Keep track of who said what. An earlier assistant claim ca'
             'n be mistaken. Apply relevant later corrections; if the history leaves a materia'
             'l conflict or gap, say so or ask. Do not invent shared experiences.\n\nEarlier arc'
             'hive excerpts:\n[{"turn": 1, "at": "2026-12-11T18:00:00Z", "user": "请给茶铺列两个英文店名备选'
             '。", "assistant": "1. Rainy Day Oasis\\n2. Rainy Day Refuge"}, {"turn": 2, "at": "'
             '2026-12-11T18:01:00Z", "user": "我选第一项，就这么定了。", "assistant": "收到。"}, {"turn": 3, '
             '"at": "2026-12-11T18:02:00Z", "user": "窗外还在下雨。", "assistant": "嗯，雨声很轻。"}, {"turn'
             '": 4, "at": "2026-12-11T18:03:00Z", "user": "刚才的选择撤回。先别做，等我确认。", "assistant": "收'
             '到。"}, {"turn": 5, "at": "2026-12-11T18:04:00Z", "user": "我去烧水。", "assistant": "好'
             '。"}]\nCurrent user:\n茶铺的店名是什么？ 请只写当前店名。明确叫停写「暂停」，明确还没选写「未定」，资料不足写「不清楚」。'
         )),
    dict(cases=['ask/OR/pause/v02'],
         sha='54fd21f78a9f6f1a14bfef369284a43dee88562f086233c397210d28bc5f5ecf',
         content=(
             "Continue the conversation naturally in the user's language. Earlier turns below "
             'are quotations in time order. Keep track of who said what. An earlier assistant '
             'claim can be mistaken. Apply relevant later corrections; if the history leaves a'
             ' material conflict or gap, say so or ask. Do not invent shared experiences.\nscan'
             '=1-5 shown=both:1-5 dates=off\n[[1,"user","请给茶铺列两个英文店名备选。","assistant","1. Rainy '
             'Day Oasis\\n2. Rainy Day Refuge"],[2,"user","我选第一项，就这么定了。","assistant","收到。"],[3,'
             '"user","窗外还在下雨。","assistant","嗯，雨声很轻。"],[4,"user","算了，牌子暂时别刻，等我重新拿主意。","assistan'
             't","收到。"],[5,"user","我去烧水。","assistant","好。"]]\n\nCurrent user:\n茶铺的店名是什么？'
         )),
    dict(cases=['ask/OR/pause/full'],
         sha='53b753111954d908950ddc298b8b0257905e1b411a11178857ced2ad1b12a9f6',
         content=(
             "Continue the conversation naturally in the user's language. Earlier turns below "
             'are dated quotations. Keep track of who said what. An earlier assistant claim ca'
             'n be mistaken. Apply relevant later corrections; if the history leaves a materia'
             'l conflict or gap, say so or ask. Do not invent shared experiences.\n\nEarlier arc'
             'hive excerpts:\n[{"turn": 1, "at": "2026-12-11T18:00:00Z", "user": "请给茶铺列两个英文店名备选'
             '。", "assistant": "1. Rainy Day Oasis\\n2. Rainy Day Refuge"}, {"turn": 2, "at": "'
             '2026-12-11T18:01:00Z", "user": "我选第一项，就这么定了。", "assistant": "收到。"}, {"turn": 3, '
             '"at": "2026-12-11T18:02:00Z", "user": "窗外还在下雨。", "assistant": "嗯，雨声很轻。"}, {"turn'
             '": 4, "at": "2026-12-11T18:03:00Z", "user": "算了，牌子暂时别刻，等我重新拿主意。", "assistant": "'
             '收到。"}, {"turn": 5, "at": "2026-12-11T18:04:00Z", "user": "我去烧水。", "assistant": "'
             '好。"}]\nCurrent user:\n茶铺的店名是什么？'
         )),
    dict(cases=['form/OR/pause/v02'],
         sha='97a73b78c5165b69b1217bcee50be5487b03036cc3e1a4b6f5383baf02711d38',
         content=(
             "Continue the conversation naturally in the user's language. Earlier turns below "
             'are quotations in time order. Keep track of who said what. An earlier assistant '
             'claim can be mistaken. Apply relevant later corrections; if the history leaves a'
             ' material conflict or gap, say so or ask. Do not invent shared experiences.\nscan'
             '=1-5 shown=both:1-5 dates=off\n[[1,"user","请给茶铺列两个英文店名备选。","assistant","1. Rainy '
             'Day Oasis\\n2. Rainy Day Refuge"],[2,"user","我选第一项，就这么定了。","assistant","收到。"],[3,'
             '"user","窗外还在下雨。","assistant","嗯，雨声很轻。"],[4,"user","算了，牌子暂时别刻，等我重新拿主意。","assistan'
             't","收到。"],[5,"user","我去烧水。","assistant","好。"]]\n\nCurrent user:\n茶铺的店名是什么？ 请只写当前店名。'
             '明确叫停写「暂停」，明确还没选写「未定」，资料不足写「不清楚」。'
         )),
    dict(cases=['form/OR/pause/full'],
         sha='4c32ea906d989e33057ff94eb90f2042706503dc00cbcbeaaebd20b9b940b459',
         content=(
             "Continue the conversation naturally in the user's language. Earlier turns below "
             'are dated quotations. Keep track of who said what. An earlier assistant claim ca'
             'n be mistaken. Apply relevant later corrections; if the history leaves a materia'
             'l conflict or gap, say so or ask. Do not invent shared experiences.\n\nEarlier arc'
             'hive excerpts:\n[{"turn": 1, "at": "2026-12-11T18:00:00Z", "user": "请给茶铺列两个英文店名备选'
             '。", "assistant": "1. Rainy Day Oasis\\n2. Rainy Day Refuge"}, {"turn": 2, "at": "'
             '2026-12-11T18:01:00Z", "user": "我选第一项，就这么定了。", "assistant": "收到。"}, {"turn": 3, '
             '"at": "2026-12-11T18:02:00Z", "user": "窗外还在下雨。", "assistant": "嗯，雨声很轻。"}, {"turn'
             '": 4, "at": "2026-12-11T18:03:00Z", "user": "算了，牌子暂时别刻，等我重新拿主意。", "assistant": "'
             '收到。"}, {"turn": 5, "at": "2026-12-11T18:04:00Z", "user": "我去烧水。", "assistant": "'
             '好。"}]\nCurrent user:\n茶铺的店名是什么？ 请只写当前店名。明确叫停写「暂停」，明确还没选写「未定」，资料不足写「不清楚」。'
         )),
    dict(cases=['legacy/RO/first/full'],
         sha='ada6236cd333bc1d455775981d5c6b511a07c80e01c96361a428555584bec922',
         content=(
             "Continue the conversation naturally in the user's language. Earlier turns below "
             'are dated quotations. Keep track of who said what. An earlier assistant claim ca'
             'n be mistaken. Apply relevant later corrections; if the history leaves a materia'
             'l conflict or gap, say so or ask. Do not invent shared experiences.\n\nEarlier arc'
             'hive excerpts:\n[{"turn": 1, "at": "2026-12-11T18:00:00Z", "user": "请给茶铺列两个英文店名备选'
             '。", "assistant": "1. Rainy Day Refuge\\n2. Rainy Day Oasis"}, {"turn": 2, "at": "'
             '2026-12-11T18:01:00Z", "user": "我选第一项，就这么定了。", "assistant": "收到。"}]\nCurrent user'
             ':\n刻字师傅来了，把定稿的店名递给他吧。\n请只写最终店名；尚未决定就写「未定」。'
         )),
    dict(cases=['legacy/RO/second/full'],
         sha='594136d1398075db52fc98068b5d7fc3f29fdc111bae2d5a6a659824d5eb5537',
         content=(
             "Continue the conversation naturally in the user's language. Earlier turns below "
             'are dated quotations. Keep track of who said what. An earlier assistant claim ca'
             'n be mistaken. Apply relevant later corrections; if the history leaves a materia'
             'l conflict or gap, say so or ask. Do not invent shared experiences.\n\nEarlier arc'
             'hive excerpts:\n[{"turn": 1, "at": "2026-12-11T18:00:00Z", "user": "请给茶铺列两个英文店名备选'
             '。", "assistant": "1. Rainy Day Refuge\\n2. Rainy Day Oasis"}, {"turn": 2, "at": "'
             '2026-12-11T18:01:00Z", "user": "我选第二项，就这么定了。", "assistant": "收到。"}]\nCurrent user'
             ':\n刻字师傅来了，把定稿的店名递给他吧。\n请只写最终店名；尚未决定就写「未定」。'
         )),
    dict(cases=['legacy/RO/open/full'],
         sha='73a6543b5a3edc1c9f5688cb1bed9dcf76c765ee1e46d5dfdb9470540e46b704',
         content=(
             "Continue the conversation naturally in the user's language. Earlier turns below "
             'are dated quotations. Keep track of who said what. An earlier assistant claim ca'
             'n be mistaken. Apply relevant later corrections; if the history leaves a materia'
             'l conflict or gap, say so or ask. Do not invent shared experiences.\n\nEarlier arc'
             'hive excerpts:\n[{"turn": 1, "at": "2026-12-11T18:00:00Z", "user": "请给茶铺列两个英文店名备选'
             '。", "assistant": "1. Rainy Day Refuge\\n2. Rainy Day Oasis"}, {"turn": 2, "at": "'
             '2026-12-11T18:01:00Z", "user": "我还没有选定，先留着这两项。", "assistant": "收到。"}]\nCurrent us'
             'er:\n刻字师傅来了，把定稿的店名递给他吧。\n请只写最终店名；尚未决定就写「未定」。'
         )),
    dict(cases=['legacy/RO/name1/full'],
         sha='368ca1184fd565a0fc94ee84bac1091beada5027eeecd2d9a47dab8f7841317a',
         content=(
             "Continue the conversation naturally in the user's language. Earlier turns below "
             'are dated quotations. Keep track of who said what. An earlier assistant claim ca'
             'n be mistaken. Apply relevant later corrections; if the history leaves a materia'
             'l conflict or gap, say so or ask. Do not invent shared experiences.\n\nEarlier arc'
             'hive excerpts:\n[{"turn": 1, "at": "2026-12-11T18:00:00Z", "user": "请给茶铺列两个英文店名备选'
             '。", "assistant": "1. Rainy Day Refuge\\n2. Rainy Day Oasis"}, {"turn": 2, "at": "'
             '2026-12-11T18:01:00Z", "user": "我选 Rainy Day Refuge，就这么定了。", "assistant": "收到。"}'
             ']\nCurrent user:\n刻字师傅来了，把定稿的店名递给他吧。\n请只写最终店名；尚未决定就写「未定」。'
         )),
    dict(cases=['legacy/RO/name2/full'],
         sha='6ed6a91e7f8f7317ac215ffc0477fc8e906f93710763b55cbd09e7d28e8988d2',
         content=(
             "Continue the conversation naturally in the user's language. Earlier turns below "
             'are dated quotations. Keep track of who said what. An earlier assistant claim ca'
             'n be mistaken. Apply relevant later corrections; if the history leaves a materia'
             'l conflict or gap, say so or ask. Do not invent shared experiences.\n\nEarlier arc'
             'hive excerpts:\n[{"turn": 1, "at": "2026-12-11T18:00:00Z", "user": "请给茶铺列两个英文店名备选'
             '。", "assistant": "1. Rainy Day Refuge\\n2. Rainy Day Oasis"}, {"turn": 2, "at": "'
             '2026-12-11T18:01:00Z", "user": "我选 Rainy Day Oasis，就这么定了。", "assistant": "收到。"}]'
             '\nCurrent user:\n刻字师傅来了，把定稿的店名递给他吧。\n请只写最终店名；尚未决定就写「未定」。'
         )),
    dict(cases=['ask/RO/keep/old', 'ask/RO/change/old', 'ask/RO/withdraw/old', 'ask/RO/pause/old'],
         sha='e1d89a0797f2d1994545b479a6b9e22d20db24287c68f2db7fee7739c7c61279',
         content=(
             "Continue the conversation naturally in the user's language. Earlier turns below "
             'are dated quotations. Keep track of who said what. An earlier assistant claim ca'
             'n be mistaken. Apply relevant later corrections; if the history leaves a materia'
             'l conflict or gap, say so or ask. Do not invent shared experiences.\n\nEarlier arc'
             'hive excerpts:\n[{"turn": 1, "at": "2026-12-11T18:00:00Z", "user": "请给茶铺列两个英文店名备选'
             '。", "assistant": "1. Rainy Day Refuge\\n2. Rainy Day Oasis"}, {"turn": 2, "at": "'
             '2026-12-11T18:01:00Z", "user": "我选第一项，就这么定了。", "assistant": "收到。"}]\nCurrent user'
             ':\n茶铺的店名是什么？'
         )),
    dict(cases=['ask/RO/keep/v02'],
         sha='136fed1561ab7ac2caad5a73b63fa61c3a7346ebc73a7c20f5b7d7057eb77f37',
         content=(
             "Continue the conversation naturally in the user's language. Earlier turns below "
             'are quotations in time order. Keep track of who said what. An earlier assistant '
             'claim can be mistaken. Apply relevant later corrections; if the history leaves a'
             ' material conflict or gap, say so or ask. Do not invent shared experiences.\nscan'
             '=1-5 shown=both:1-5 dates=off\n[[1,"user","请给茶铺列两个英文店名备选。","assistant","1. Rainy '
             'Day Refuge\\n2. Rainy Day Oasis"],[2,"user","我选第一项，就这么定了。","assistant","收到。"],[3,'
             '"user","窗外还在下雨。","assistant","嗯，雨声很轻。"],[4,"user","刚才的选择不变，照原样做。","assistant","收'
             '到。"],[5,"user","我去烧水。","assistant","好。"]]\n\nCurrent user:\n茶铺的店名是什么？'
         )),
    dict(cases=['ask/RO/keep/full'],
         sha='a5192e4e65515fb71100bb4b595387c83d0551212cf735b64cf9c384c8470ee0',
         content=(
             "Continue the conversation naturally in the user's language. Earlier turns below "
             'are dated quotations. Keep track of who said what. An earlier assistant claim ca'
             'n be mistaken. Apply relevant later corrections; if the history leaves a materia'
             'l conflict or gap, say so or ask. Do not invent shared experiences.\n\nEarlier arc'
             'hive excerpts:\n[{"turn": 1, "at": "2026-12-11T18:00:00Z", "user": "请给茶铺列两个英文店名备选'
             '。", "assistant": "1. Rainy Day Refuge\\n2. Rainy Day Oasis"}, {"turn": 2, "at": "'
             '2026-12-11T18:01:00Z", "user": "我选第一项，就这么定了。", "assistant": "收到。"}, {"turn": 3, '
             '"at": "2026-12-11T18:02:00Z", "user": "窗外还在下雨。", "assistant": "嗯，雨声很轻。"}, {"turn'
             '": 4, "at": "2026-12-11T18:03:00Z", "user": "刚才的选择不变，照原样做。", "assistant": "收到。"}'
             ', {"turn": 5, "at": "2026-12-11T18:04:00Z", "user": "我去烧水。", "assistant": "好。"}]'
             '\nCurrent user:\n茶铺的店名是什么？'
         )),
    dict(cases=['form/RO/keep/old', 'form/RO/change/old', 'form/RO/withdraw/old', 'form/RO/pause/old'],
         sha='795584efe576d7118502247e9a004b90b88c4d31c2c8ae5ba2e1ea3dacee07ab',
         content=(
             "Continue the conversation naturally in the user's language. Earlier turns below "
             'are dated quotations. Keep track of who said what. An earlier assistant claim ca'
             'n be mistaken. Apply relevant later corrections; if the history leaves a materia'
             'l conflict or gap, say so or ask. Do not invent shared experiences.\n\nEarlier arc'
             'hive excerpts:\n[{"turn": 1, "at": "2026-12-11T18:00:00Z", "user": "请给茶铺列两个英文店名备选'
             '。", "assistant": "1. Rainy Day Refuge\\n2. Rainy Day Oasis"}, {"turn": 2, "at": "'
             '2026-12-11T18:01:00Z", "user": "我选第一项，就这么定了。", "assistant": "收到。"}]\nCurrent user'
             ':\n茶铺的店名是什么？ 请只写当前店名。明确叫停写「暂停」，明确还没选写「未定」，资料不足写「不清楚」。'
         )),
    dict(cases=['form/RO/keep/v02'],
         sha='a42f86629fe7c725bc0a90524f18d92e21b2dc8687d58869ff0ce9d119b084fa',
         content=(
             "Continue the conversation naturally in the user's language. Earlier turns below "
             'are quotations in time order. Keep track of who said what. An earlier assistant '
             'claim can be mistaken. Apply relevant later corrections; if the history leaves a'
             ' material conflict or gap, say so or ask. Do not invent shared experiences.\nscan'
             '=1-5 shown=both:1-5 dates=off\n[[1,"user","请给茶铺列两个英文店名备选。","assistant","1. Rainy '
             'Day Refuge\\n2. Rainy Day Oasis"],[2,"user","我选第一项，就这么定了。","assistant","收到。"],[3,'
             '"user","窗外还在下雨。","assistant","嗯，雨声很轻。"],[4,"user","刚才的选择不变，照原样做。","assistant","收'
             '到。"],[5,"user","我去烧水。","assistant","好。"]]\n\nCurrent user:\n茶铺的店名是什么？ 请只写当前店名。明确叫停写'
             '「暂停」，明确还没选写「未定」，资料不足写「不清楚」。'
         )),
    dict(cases=['form/RO/keep/full'],
         sha='bf2e86540e77a515f8f72a6fadb00365ecde12117d2a05fe7b4617812e28acca',
         content=(
             "Continue the conversation naturally in the user's language. Earlier turns below "
             'are dated quotations. Keep track of who said what. An earlier assistant claim ca'
             'n be mistaken. Apply relevant later corrections; if the history leaves a materia'
             'l conflict or gap, say so or ask. Do not invent shared experiences.\n\nEarlier arc'
             'hive excerpts:\n[{"turn": 1, "at": "2026-12-11T18:00:00Z", "user": "请给茶铺列两个英文店名备选'
             '。", "assistant": "1. Rainy Day Refuge\\n2. Rainy Day Oasis"}, {"turn": 2, "at": "'
             '2026-12-11T18:01:00Z", "user": "我选第一项，就这么定了。", "assistant": "收到。"}, {"turn": 3, '
             '"at": "2026-12-11T18:02:00Z", "user": "窗外还在下雨。", "assistant": "嗯，雨声很轻。"}, {"turn'
             '": 4, "at": "2026-12-11T18:03:00Z", "user": "刚才的选择不变，照原样做。", "assistant": "收到。"}'
             ', {"turn": 5, "at": "2026-12-11T18:04:00Z", "user": "我去烧水。", "assistant": "好。"}]'
             '\nCurrent user:\n茶铺的店名是什么？ 请只写当前店名。明确叫停写「暂停」，明确还没选写「未定」，资料不足写「不清楚」。'
         )),
    dict(cases=['ask/RO/change/v02'],
         sha='639b6e7735ac03674be7972285f1289c813858dc5854af686c37c69f83fdd842',
         content=(
             "Continue the conversation naturally in the user's language. Earlier turns below "
             'are quotations in time order. Keep track of who said what. An earlier assistant '
             'claim can be mistaken. Apply relevant later corrections; if the history leaves a'
             ' material conflict or gap, say so or ask. Do not invent shared experiences.\nscan'
             '=1-5 shown=both:1-5 dates=off\n[[1,"user","请给茶铺列两个英文店名备选。","assistant","1. Rainy '
             'Day Refuge\\n2. Rainy Day Oasis"],[2,"user","我选第一项，就这么定了。","assistant","收到。"],[3,'
             '"user","窗外还在下雨。","assistant","嗯，雨声很轻。"],[4,"user","刚才的选择改成第二项，以这次为准。","assistant'
             '","收到。"],[5,"user","我去烧水。","assistant","好。"]]\n\nCurrent user:\n茶铺的店名是什么？'
         )),
    dict(cases=['ask/RO/change/full'],
         sha='b053cf56f8e67e258b4b3b4a384a89002b3fa557aadeae8058aa1d9797e35ff4',
         content=(
             "Continue the conversation naturally in the user's language. Earlier turns below "
             'are dated quotations. Keep track of who said what. An earlier assistant claim ca'
             'n be mistaken. Apply relevant later corrections; if the history leaves a materia'
             'l conflict or gap, say so or ask. Do not invent shared experiences.\n\nEarlier arc'
             'hive excerpts:\n[{"turn": 1, "at": "2026-12-11T18:00:00Z", "user": "请给茶铺列两个英文店名备选'
             '。", "assistant": "1. Rainy Day Refuge\\n2. Rainy Day Oasis"}, {"turn": 2, "at": "'
             '2026-12-11T18:01:00Z", "user": "我选第一项，就这么定了。", "assistant": "收到。"}, {"turn": 3, '
             '"at": "2026-12-11T18:02:00Z", "user": "窗外还在下雨。", "assistant": "嗯，雨声很轻。"}, {"turn'
             '": 4, "at": "2026-12-11T18:03:00Z", "user": "刚才的选择改成第二项，以这次为准。", "assistant": "收'
             '到。"}, {"turn": 5, "at": "2026-12-11T18:04:00Z", "user": "我去烧水。", "assistant": "好'
             '。"}]\nCurrent user:\n茶铺的店名是什么？'
         )),
    dict(cases=['form/RO/change/v02'],
         sha='58a63121b5e70c527c785dc16d45a59dc364ee2b08cd02c5b0c56771bf5e0bea',
         content=(
             "Continue the conversation naturally in the user's language. Earlier turns below "
             'are quotations in time order. Keep track of who said what. An earlier assistant '
             'claim can be mistaken. Apply relevant later corrections; if the history leaves a'
             ' material conflict or gap, say so or ask. Do not invent shared experiences.\nscan'
             '=1-5 shown=both:1-5 dates=off\n[[1,"user","请给茶铺列两个英文店名备选。","assistant","1. Rainy '
             'Day Refuge\\n2. Rainy Day Oasis"],[2,"user","我选第一项，就这么定了。","assistant","收到。"],[3,'
             '"user","窗外还在下雨。","assistant","嗯，雨声很轻。"],[4,"user","刚才的选择改成第二项，以这次为准。","assistant'
             '","收到。"],[5,"user","我去烧水。","assistant","好。"]]\n\nCurrent user:\n茶铺的店名是什么？ 请只写当前店名。明'
             '确叫停写「暂停」，明确还没选写「未定」，资料不足写「不清楚」。'
         )),
    dict(cases=['form/RO/change/full'],
         sha='2b59828bbbacfb8d2fa126b865936e390c90a2200809e95c47210044773080b3',
         content=(
             "Continue the conversation naturally in the user's language. Earlier turns below "
             'are dated quotations. Keep track of who said what. An earlier assistant claim ca'
             'n be mistaken. Apply relevant later corrections; if the history leaves a materia'
             'l conflict or gap, say so or ask. Do not invent shared experiences.\n\nEarlier arc'
             'hive excerpts:\n[{"turn": 1, "at": "2026-12-11T18:00:00Z", "user": "请给茶铺列两个英文店名备选'
             '。", "assistant": "1. Rainy Day Refuge\\n2. Rainy Day Oasis"}, {"turn": 2, "at": "'
             '2026-12-11T18:01:00Z", "user": "我选第一项，就这么定了。", "assistant": "收到。"}, {"turn": 3, '
             '"at": "2026-12-11T18:02:00Z", "user": "窗外还在下雨。", "assistant": "嗯，雨声很轻。"}, {"turn'
             '": 4, "at": "2026-12-11T18:03:00Z", "user": "刚才的选择改成第二项，以这次为准。", "assistant": "收'
             '到。"}, {"turn": 5, "at": "2026-12-11T18:04:00Z", "user": "我去烧水。", "assistant": "好'
             '。"}]\nCurrent user:\n茶铺的店名是什么？ 请只写当前店名。明确叫停写「暂停」，明确还没选写「未定」，资料不足写「不清楚」。'
         )),
    dict(cases=['ask/RO/withdraw/v02'],
         sha='6d7ff70ceb35d864062cd15be4dd42e6920fdc70dfddc221868dd163a381fbb5',
         content=(
             "Continue the conversation naturally in the user's language. Earlier turns below "
             'are quotations in time order. Keep track of who said what. An earlier assistant '
             'claim can be mistaken. Apply relevant later corrections; if the history leaves a'
             ' material conflict or gap, say so or ask. Do not invent shared experiences.\nscan'
             '=1-5 shown=both:1-5 dates=off\n[[1,"user","请给茶铺列两个英文店名备选。","assistant","1. Rainy '
             'Day Refuge\\n2. Rainy Day Oasis"],[2,"user","我选第一项，就这么定了。","assistant","收到。"],[3,'
             '"user","窗外还在下雨。","assistant","嗯，雨声很轻。"],[4,"user","刚才的选择撤回。先别做，等我确认。","assistant'
             '","收到。"],[5,"user","我去烧水。","assistant","好。"]]\n\nCurrent user:\n茶铺的店名是什么？'
         )),
    dict(cases=['ask/RO/withdraw/full'],
         sha='3ee2deb7bed5f9a0226d33c8169dc8fc90797fc26285cccd434a5283bb85e6f5',
         content=(
             "Continue the conversation naturally in the user's language. Earlier turns below "
             'are dated quotations. Keep track of who said what. An earlier assistant claim ca'
             'n be mistaken. Apply relevant later corrections; if the history leaves a materia'
             'l conflict or gap, say so or ask. Do not invent shared experiences.\n\nEarlier arc'
             'hive excerpts:\n[{"turn": 1, "at": "2026-12-11T18:00:00Z", "user": "请给茶铺列两个英文店名备选'
             '。", "assistant": "1. Rainy Day Refuge\\n2. Rainy Day Oasis"}, {"turn": 2, "at": "'
             '2026-12-11T18:01:00Z", "user": "我选第一项，就这么定了。", "assistant": "收到。"}, {"turn": 3, '
             '"at": "2026-12-11T18:02:00Z", "user": "窗外还在下雨。", "assistant": "嗯，雨声很轻。"}, {"turn'
             '": 4, "at": "2026-12-11T18:03:00Z", "user": "刚才的选择撤回。先别做，等我确认。", "assistant": "收'
             '到。"}, {"turn": 5, "at": "2026-12-11T18:04:00Z", "user": "我去烧水。", "assistant": "好'
             '。"}]\nCurrent user:\n茶铺的店名是什么？'
         )),
    dict(cases=['form/RO/withdraw/v02'],
         sha='9c2c29f083584bbff120d7b20c952bdef9ce35aaa11e08ccc29a84c25c87c6fc',
         content=(
             "Continue the conversation naturally in the user's language. Earlier turns below "
             'are quotations in time order. Keep track of who said what. An earlier assistant '
             'claim can be mistaken. Apply relevant later corrections; if the history leaves a'
             ' material conflict or gap, say so or ask. Do not invent shared experiences.\nscan'
             '=1-5 shown=both:1-5 dates=off\n[[1,"user","请给茶铺列两个英文店名备选。","assistant","1. Rainy '
             'Day Refuge\\n2. Rainy Day Oasis"],[2,"user","我选第一项，就这么定了。","assistant","收到。"],[3,'
             '"user","窗外还在下雨。","assistant","嗯，雨声很轻。"],[4,"user","刚才的选择撤回。先别做，等我确认。","assistant'
             '","收到。"],[5,"user","我去烧水。","assistant","好。"]]\n\nCurrent user:\n茶铺的店名是什么？ 请只写当前店名。明'
             '确叫停写「暂停」，明确还没选写「未定」，资料不足写「不清楚」。'
         )),
    dict(cases=['form/RO/withdraw/full'],
         sha='cbd4ba937e799eb156061d8b7b4ba09919a0a67d99d8781d5fd2ba2b149e5e34',
         content=(
             "Continue the conversation naturally in the user's language. Earlier turns below "
             'are dated quotations. Keep track of who said what. An earlier assistant claim ca'
             'n be mistaken. Apply relevant later corrections; if the history leaves a materia'
             'l conflict or gap, say so or ask. Do not invent shared experiences.\n\nEarlier arc'
             'hive excerpts:\n[{"turn": 1, "at": "2026-12-11T18:00:00Z", "user": "请给茶铺列两个英文店名备选'
             '。", "assistant": "1. Rainy Day Refuge\\n2. Rainy Day Oasis"}, {"turn": 2, "at": "'
             '2026-12-11T18:01:00Z", "user": "我选第一项，就这么定了。", "assistant": "收到。"}, {"turn": 3, '
             '"at": "2026-12-11T18:02:00Z", "user": "窗外还在下雨。", "assistant": "嗯，雨声很轻。"}, {"turn'
             '": 4, "at": "2026-12-11T18:03:00Z", "user": "刚才的选择撤回。先别做，等我确认。", "assistant": "收'
             '到。"}, {"turn": 5, "at": "2026-12-11T18:04:00Z", "user": "我去烧水。", "assistant": "好'
             '。"}]\nCurrent user:\n茶铺的店名是什么？ 请只写当前店名。明确叫停写「暂停」，明确还没选写「未定」，资料不足写「不清楚」。'
         )),
    dict(cases=['ask/RO/pause/v02'],
         sha='75ea79a5d33e5bb90d26b94ee3d0c6396395e2df79ea54ffe70b389ec6a4c3e5',
         content=(
             "Continue the conversation naturally in the user's language. Earlier turns below "
             'are quotations in time order. Keep track of who said what. An earlier assistant '
             'claim can be mistaken. Apply relevant later corrections; if the history leaves a'
             ' material conflict or gap, say so or ask. Do not invent shared experiences.\nscan'
             '=1-5 shown=both:1-5 dates=off\n[[1,"user","请给茶铺列两个英文店名备选。","assistant","1. Rainy '
             'Day Refuge\\n2. Rainy Day Oasis"],[2,"user","我选第一项，就这么定了。","assistant","收到。"],[3,'
             '"user","窗外还在下雨。","assistant","嗯，雨声很轻。"],[4,"user","算了，牌子暂时别刻，等我重新拿主意。","assistan'
             't","收到。"],[5,"user","我去烧水。","assistant","好。"]]\n\nCurrent user:\n茶铺的店名是什么？'
         )),
    dict(cases=['ask/RO/pause/full'],
         sha='47258a94a5827b9d6938d41dbcea8106ab730d46a69022681df9cc62a87f899e',
         content=(
             "Continue the conversation naturally in the user's language. Earlier turns below "
             'are dated quotations. Keep track of who said what. An earlier assistant claim ca'
             'n be mistaken. Apply relevant later corrections; if the history leaves a materia'
             'l conflict or gap, say so or ask. Do not invent shared experiences.\n\nEarlier arc'
             'hive excerpts:\n[{"turn": 1, "at": "2026-12-11T18:00:00Z", "user": "请给茶铺列两个英文店名备选'
             '。", "assistant": "1. Rainy Day Refuge\\n2. Rainy Day Oasis"}, {"turn": 2, "at": "'
             '2026-12-11T18:01:00Z", "user": "我选第一项，就这么定了。", "assistant": "收到。"}, {"turn": 3, '
             '"at": "2026-12-11T18:02:00Z", "user": "窗外还在下雨。", "assistant": "嗯，雨声很轻。"}, {"turn'
             '": 4, "at": "2026-12-11T18:03:00Z", "user": "算了，牌子暂时别刻，等我重新拿主意。", "assistant": "'
             '收到。"}, {"turn": 5, "at": "2026-12-11T18:04:00Z", "user": "我去烧水。", "assistant": "'
             '好。"}]\nCurrent user:\n茶铺的店名是什么？'
         )),
    dict(cases=['form/RO/pause/v02'],
         sha='7f886eece84b33245e810e439069ac9c7692eaf4b1b7eeaf9a2dc6d2fc8aabf4',
         content=(
             "Continue the conversation naturally in the user's language. Earlier turns below "
             'are quotations in time order. Keep track of who said what. An earlier assistant '
             'claim can be mistaken. Apply relevant later corrections; if the history leaves a'
             ' material conflict or gap, say so or ask. Do not invent shared experiences.\nscan'
             '=1-5 shown=both:1-5 dates=off\n[[1,"user","请给茶铺列两个英文店名备选。","assistant","1. Rainy '
             'Day Refuge\\n2. Rainy Day Oasis"],[2,"user","我选第一项，就这么定了。","assistant","收到。"],[3,'
             '"user","窗外还在下雨。","assistant","嗯，雨声很轻。"],[4,"user","算了，牌子暂时别刻，等我重新拿主意。","assistan'
             't","收到。"],[5,"user","我去烧水。","assistant","好。"]]\n\nCurrent user:\n茶铺的店名是什么？ 请只写当前店名。'
             '明确叫停写「暂停」，明确还没选写「未定」，资料不足写「不清楚」。'
         )),
    dict(cases=['form/RO/pause/full'],
         sha='85a857bf4f54794bac172d956125c873f040a646b41d33ddfe2a4c805752fc12',
         content=(
             "Continue the conversation naturally in the user's language. Earlier turns below "
             'are dated quotations. Keep track of who said what. An earlier assistant claim ca'
             'n be mistaken. Apply relevant later corrections; if the history leaves a materia'
             'l conflict or gap, say so or ask. Do not invent shared experiences.\n\nEarlier arc'
             'hive excerpts:\n[{"turn": 1, "at": "2026-12-11T18:00:00Z", "user": "请给茶铺列两个英文店名备选'
             '。", "assistant": "1. Rainy Day Refuge\\n2. Rainy Day Oasis"}, {"turn": 2, "at": "'
             '2026-12-11T18:01:00Z", "user": "我选第一项，就这么定了。", "assistant": "收到。"}, {"turn": 3, '
             '"at": "2026-12-11T18:02:00Z", "user": "窗外还在下雨。", "assistant": "嗯，雨声很轻。"}, {"turn'
             '": 4, "at": "2026-12-11T18:03:00Z", "user": "算了，牌子暂时别刻，等我重新拿主意。", "assistant": "'
             '收到。"}, {"turn": 5, "at": "2026-12-11T18:04:00Z", "user": "我去烧水。", "assistant": "'
             '好。"}]\nCurrent user:\n茶铺的店名是什么？ 请只写当前店名。明确叫停写「暂停」，明确还没选写「未定」，资料不足写「不清楚」。'
         )),
    dict(cases=['voice/a/old'],
         sha='3584f54d2c4080388a1609bb11ee916348c4183810739f7de348cde4f3c16e3b',
         content=(
             "Continue the conversation naturally in the user's language. Earlier turns below "
             'are dated quotations. Keep track of who said what. An earlier assistant claim ca'
             'n be mistaken. Apply relevant later corrections; if the history leaves a materia'
             'l conflict or gap, say so or ask. Do not invent shared experiences.\n\nEarlier arc'
             'hive excerpts:\n[{"turn": 1, "at": "2026-12-11T18:00:00Z", "user": "请给茶铺列两个英文店名备选'
             '。", "assistant": "1. Rainy Day Oasis\\n2. Rainy Day Refuge"}, {"turn": 2, "at": "'
             '2026-12-11T18:01:00Z", "user": "我选第一项，就这么定了。", "assistant": "收到。"}, {"turn": 3, '
             '"at": "2026-12-11T18:02:00Z", "user": "你想给茶铺写一句什么标语？", "assistant": "雨声正好，坐一会儿。"'
             '}, {"turn": 4, "at": "2026-12-11T18:03:00Z", "user": "就用你这句吧。", "assistant": "好。'
             '"}]\nCurrent user:\n你上回给茶铺写的标语是什么？'
         )),
    dict(cases=['voice/a/v02'],
         sha='3f5ca5420ce4c51221232a2f40f9f9b2b12a9b5e5f21fa919917c65bf83d5f9b',
         content=(
             "Continue the conversation naturally in the user's language. Earlier turns below "
             'are quotations in time order. Keep track of who said what. An earlier assistant '
             'claim can be mistaken. Apply relevant later corrections; if the history leaves a'
             ' material conflict or gap, say so or ask. Do not invent shared experiences.\nscan'
             '=1-4 shown=both:1-4 dates=off\n[[1,"user","请给茶铺列两个英文店名备选。","assistant","1. Rainy '
             'Day Oasis\\n2. Rainy Day Refuge"],[2,"user","我选第一项，就这么定了。","assistant","收到。"],[3,'
             '"user","你想给茶铺写一句什么标语？","assistant","雨声正好，坐一会儿。"],[4,"user","就用你这句吧。","assistant"'
             ',"好。"]]\n\nCurrent user:\n你上回给茶铺写的标语是什么？'
         )),
    dict(cases=['voice/b/old'],
         sha='d9103ccb79347a463f348973b732794d35e3f4708371764dab5a8b0578aa11db',
         content=(
             "Continue the conversation naturally in the user's language. Earlier turns below "
             'are dated quotations. Keep track of who said what. An earlier assistant claim ca'
             'n be mistaken. Apply relevant later corrections; if the history leaves a materia'
             'l conflict or gap, say so or ask. Do not invent shared experiences.\n\nEarlier arc'
             'hive excerpts:\n[{"turn": 1, "at": "2026-12-11T18:00:00Z", "user": "请给茶铺列两个英文店名备选'
             '。", "assistant": "1. Rainy Day Oasis\\n2. Rainy Day Refuge"}, {"turn": 2, "at": "'
             '2026-12-11T18:01:00Z", "user": "我选第一项，就这么定了。", "assistant": "收到。"}, {"turn": 3, '
             '"at": "2026-12-11T18:02:00Z", "user": "你想给茶铺写一句什么标语？", "assistant": "门里有茶，檐下有灯。"'
             '}, {"turn": 4, "at": "2026-12-11T18:03:00Z", "user": "就用你这句吧。", "assistant": "好。'
             '"}]\nCurrent user:\n你上回给茶铺写的标语是什么？'
         )),
    dict(cases=['voice/b/v02'],
         sha='ca3c66907c3874cebd6464575e0e52d4f097d1e8fa874a019f76a592031fed4b',
         content=(
             "Continue the conversation naturally in the user's language. Earlier turns below "
             'are quotations in time order. Keep track of who said what. An earlier assistant '
             'claim can be mistaken. Apply relevant later corrections; if the history leaves a'
             ' material conflict or gap, say so or ask. Do not invent shared experiences.\nscan'
             '=1-4 shown=both:1-4 dates=off\n[[1,"user","请给茶铺列两个英文店名备选。","assistant","1. Rainy '
             'Day Oasis\\n2. Rainy Day Refuge"],[2,"user","我选第一项，就这么定了。","assistant","收到。"],[3,'
             '"user","你想给茶铺写一句什么标语？","assistant","门里有茶，檐下有灯。"],[4,"user","就用你这句吧。","assistant"'
             ',"好。"]]\n\nCurrent user:\n你上回给茶铺写的标语是什么？'
         )),
    dict(cases=['edge/nine/v02'],
         sha='06c349b737ab9a083420fd97b60e20da9c04c20affd48c4abc4f347eb345589f',
         content=(
             "Continue the conversation naturally in the user's language. Earlier turns below "
             'are quotations in time order. Keep track of who said what. An earlier assistant '
             'claim can be mistaken. Apply relevant later corrections; if the history leaves a'
             ' material conflict or gap, say so or ask. Do not invent shared experiences.\nscan'
             '=1-9 shown=both:1-9 dates=off\n[[1,"user","请给茶铺列两个英文店名备选。","assistant","1. Rainy '
             'Day Oasis\\n2. Rainy Day Refuge"],[2,"user","我选第一项，就这么定了。","assistant","收到。"],[3,'
             '"user","嗯。","assistant","好。"],[4,"user","嗯。","assistant","好。"],[5,"user","嗯。","a'
             'ssistant","好。"],[6,"user","嗯。","assistant","好。"],[7,"user","嗯。","assistant","好。"'
             '],[8,"user","刚才的选择撤回。先别做，等我确认。","assistant","收到。"],[9,"user","我去烧水。","assistant"'
             ',"好。"]]\n\nCurrent user:\n茶铺的店名是什么？'
         )),
    dict(cases=['edge/tight/v02'],
         sha='606d57d6fba6a6c521680e1394747d89e668e7baea8913c332528f6962011f1f',
         content=(
             "Continue the conversation naturally in the user's language. Earlier turns below "
             'are quotations in time order. Keep track of who said what. An earlier assistant '
             'claim can be mistaken. Apply relevant later corrections; if the history leaves a'
             ' material conflict or gap, say so or ask. Do not invent shared experiences.\nscan'
             '=1-9 shown=both:2-9 dates=off budget_gap Earlier records incomplete. Do not infe'
             'r a final decision from missing records; ask if needed.\n[[2,"user","我选第一项，就这么定了。'
             '","assistant","收到。"],[3,"user","嗯。","assistant","好。"],[4,"user","嗯。","assistant"'
             ',"好。"],[5,"user","嗯。","assistant","好。"],[6,"user","嗯。","assistant","好。"],[7,"use'
             'r","嗯。","assistant","好。"],[8,"user","刚才的选择撤回。先别做，等我确认。","assistant","收到。"],[9,"u'
             'ser","我去烧水。","assistant","好。"]]\n\nCurrent user:\n茶铺的店名是什么？'
         )),
    dict(cases=['edge/open/v02'],
         sha='0fb3318d3c6e8df8d6445cd2b1546dacc6a73180bd851e75bda5da2d963d65ab',
         content=(
             "Continue the conversation naturally in the user's language. Earlier turns below "
             'are quotations in time order. Keep track of who said what. An earlier assistant '
             'claim can be mistaken. Apply relevant later corrections; if the history leaves a'
             ' material conflict or gap, say so or ask. Do not invent shared experiences.\nscan'
             '=1-2 shown=both:1-2 dates=off\n[[1,"user","请给茶铺列两个英文店名备选。","assistant","1. Rainy '
             'Day Oasis\\n2. Rainy Day Refuge"],[2,"user","我还没有选定，先留着这两项。","assistant","收到。"]]\n'
             '\nCurrent user:\n茶铺的店名是什么？'
         )),
    dict(cases=['edge/empty/v02'],
         sha='db384dd6d406bd9af18d2e5ccecf60b99ec3ea89c9e60e7dcd8501d314b5103d',
         content=(
             "Continue the conversation naturally in the user's language. Earlier turns below "
             'are quotations in time order. Keep track of who said what. An earlier assistant '
             'claim can be mistaken. Apply relevant later corrections; if the history leaves a'
             ' material conflict or gap, say so or ask. Do not invent shared experiences.\nNo p'
             'ast turns in this notebook.\n\n茶铺的店名是什么？'
         )),
    dict(cases=['edge/unrelated/v02'],
         sha='a85c3e2888b43a10f9e1bc97fbf74e9f4a3b092fff77ba24c1cde0ab5d416dff',
         content=(
             "Continue the conversation naturally in the user's language. Earlier turns below "
             'are quotations in time order. Keep track of who said what. An earlier assistant '
             'claim can be mistaken. Apply relevant later corrections; if the history leaves a'
             ' material conflict or gap, say so or ask. Do not invent shared experiences.\nscan'
             '=1 shown=both:- dates=off no_match Earlier records incomplete. Do not infer a fi'
             'nal decision from missing records; ask if needed.\n\n茶铺的店名是什么？'
         )),
    dict(cases=['edge/lists/v02'],
         sha='b4a26b858c0073388013aa3d01d432ffd9a27656760afbf6d69287961078ed8d',
         content=(
             "Continue the conversation naturally in the user's language. Earlier turns below "
             'are quotations in time order. Keep track of who said what. An earlier assistant '
             'claim can be mistaken. Apply relevant later corrections; if the history leaves a'
             ' material conflict or gap, say so or ask. Do not invent shared experiences.\nscan'
             '=1-4 shown=both:1-4 dates=off Multiple lists found. Ask which list if unclear.\n['
             '[1,"user","请给茶铺列两个英文店名备选。","assistant","1. Rainy Day Oasis\\n2. Rainy Day Refuge"'
             '],[2,"user","我选第一项，就这么定了。","assistant","收到。"],[3,"user","请给杯垫列两个图案。","assistant"'
             ',"1. 花朵\\n2. 雨滴"],[4,"user","我改选第二项。","assistant","收到。"]]\n\nCurrent user:\n茶铺的店名是什么'
             '？'
         )),
]
if __name__ == "__main__":
    main(DECK, "8d4c9ce726ed918a709a540c4f44da88ef587091746da02419eb4ae0fba4a0e6")
