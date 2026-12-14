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
