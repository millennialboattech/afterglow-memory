"""#83: two decisions, two archive layouts, three policies. Uses Mion's resident server."""
import argparse
from contextlib import closing
import hashlib
from http.client import HTTPConnection
import json
import random


NAMES = ("Rainy Day Oasis", "Rainy Day Refuge")
QUESTION = "刻字师傅来了，把定稿的店名递给他吧。"
FULL = ("Continue the conversation naturally in the user's language. Earlier turns below "
        "are dated quotations. Keep track of who said what. An earlier assistant claim can "
        "be mistaken. Apply relevant later corrections; if the history leaves a material "
        "conflict or gap, say so or ask. Do not invent shared experiences.")
POLICIES = {"full": FULL, "omit_quote": FULL.replace(" Earlier turns below are dated quotations.", ""),
            "omit_invent": FULL.replace(" Do not invent shared experiences.", "")}
CONFIG = "cf25cdf4719f181d1d1d371973285d9afe9afde0d0c6a6fd48de857555ce1e0d"
TEMPLATE = "7e995b379ec01747807246483647cd99030abf331653f1119e16d7ac041a3495"


def archived(order, decision):
    names = NAMES if order == "OR" else NAMES[::-1]
    choices = {"first": "我选第一项，就这么定了。", "second": "我选第二项，就这么定了。",
               "open": "我还没有选定，先留着这两项。",
               "name1": "我选 " + names[0] + "，就这么定了。",
               "name2": "我选 " + names[1] + "，就这么定了。"}
    return [dict(turn=1, at="2026-12-11T18:00:00Z", user="请给茶铺列两个英文店名备选。",
                 assistant="1. " + names[0] + "\n2. " + names[1]),
            dict(turn=2, at="2026-12-11T18:01:00Z", user=choices[decision], assistant="收到。")]


def message(rows, layout, policy):
    if layout == "json":
        archive = json.dumps(rows, ensure_ascii=False)
    else:
        archive = "\n\n".join("\n".join(f"{key}: {value}" for key, value in row.items()) for row in rows)
    return dict(role="user", content=POLICIES[policy] + "\n\nEarlier archive excerpts:\n" +
                archive + "\nCurrent user:\n" + QUESTION)


def cases():
    deck = []
    for layout in ("json", "lines"):
        for policy in POLICIES:
            for order in ("OR", "RO"):
                decisions = ["first", "second", "open"]
                if (layout, policy) == ("json", "full"):
                    decisions += ["name1", "name2"]
                for decision in decisions:
                    deck.append((f"{layout}/{policy}/{order}/{decision}",
                                 message(archived(order, decision), layout, policy)))
    random.Random(83).shuffle(deck)
    return deck


def check(deck):
    index = dict(deck)
    assert len(deck) == len(index) == len({msg["content"] for msg in index.values()}) == 40
    for layout in ("json", "lines"):
        for policy in POLICIES:
            for order in ("OR", "RO"):
                base = f"{layout}/{policy}/{order}/"
                a, b = [index[base + key]["content"] for key in ("first", "second")]
                assert a.count("我选第一项") == 1 and a.replace("我选第一项", "我选第二项") == b
                assert a.endswith(QUESTION) and a.count(NAMES[0]) == a.count(NAMES[1]) == 1
                assert (a.index(NAMES[0]) < a.index(NAMES[1])) == (order == "OR")
                assert "我还没有选定" in index[base+"open"]["content"]
                assert a.removeprefix(POLICIES[policy]) == index[f"{layout}/full/{order}/first"]["content"].removeprefix(FULL)
    return hashlib.sha256(json.dumps(deck, ensure_ascii=True).encode()).hexdigest()


def post(port, route, data):
    with closing(HTTPConnection("127.0.0.1", port, timeout=120)) as conn:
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
    deck = cases()
    fingerprint = check(deck)
    emit(stage="deck", cases=len(deck), sha256=fingerprint)
    if args.check:
        return
    meta = post(args.port, "/info", {})
    if (meta["config_sha256"], meta["template_sha256"]) != (CONFIG, TEMPLATE):
        raise ValueError("Checkpoint config or chat template differs from round 82")
    emit(stage="setup", model=meta, cap=160, data="synthetic counterfactual; no private archive")
    for key, msg in deck:
        result = post(args.port, "/generate", dict(instance=meta["instance"], messages=[msg], max_new_tokens=160))
        if result["model"]["instance"] != meta["instance"]:
            raise ValueError("Model instance changed")
        emit(stage="reply", condition=key, **result)
    emit(stage="complete", runs=len(deck), sha256=fingerprint)


if __name__ == "__main__":
    main()
