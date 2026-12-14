"""Two real tokenizers, synthetic replies only. Never opens a socket or loads weights."""
from contextlib import redirect_stdout
from copy import deepcopy
import io
import json
from pathlib import Path
import sys
from unittest.mock import patch

import readback as rb
import zhiwei_89_context as z


def check(k, path):
    tok = z.tokenizer(path, k)
    cases = z.deck()
    ids, profile = rb.offline(k, tok)
    print(json.dumps(profile, ensure_ascii=False))
    labels = {tuple(v): tag for tag, v in ids.items()}
    eos = [2] if k == "m" else [151645, 151643]
    meta = dict(instance="mock", config_sha256=z.CONFIG[k], template_sha256=z.TEMPLATE[k], eos=eos,
                input_budget=3840, context_budget=4096, torch="mock", transformers="mock", device="mock",
                dtype="mock", num_beams=1, do_sample=False)

    def fixture(seq):
        key = labels[tuple(seq)]
        answer = z.PAPER[1] if key.startswith("paper.") else rb.expected(key)
        output = tok.encode(answer, add_special_tokens=False) + [eos[0]]
        return output, tok.decode(output, skip_special_tokens=True)

    def stub(route, **payload):
        if route == "/info":
            return meta
        z.ensure(payload["instance"] == "mock", "session")
        if route == "/encode":
            return dict(input_ids=z.encode(tok, payload["messages"]))
        z.ensure(route == "/generate" and payload["max_new_tokens"] == z.CAP, "unknown route")
        seq = payload["input_ids"]
        tokens, answer = fixture(seq)
        return dict(input_ids=seq, generated_ids=tokens, text=answer, stop="eos",
                    max_new_tokens=z.CAP, model=meta)

    buf, backup = io.StringIO(), io.StringIO()
    with patch.object(z, "post", stub), redirect_stdout(buf):
        backend = z.resident(cases) if k == "m" else (meta, ids, fixture)
        z.run(k, cases, backend, backup)
    z.ensure(buf.getvalue() == backup.getvalue(), "Backup differs")
    log = [json.loads(s) for s in buf.getvalue().splitlines()]
    by_tag = rb.verify(k, tok, ids, log)
    full = rb.score(by_tag)
    z.ensure(all(q["exact_pairs"] == 8 for q in full["store"].values()), "positive fixture")
    z.ensure(all(q["exact_echo"] for q in full["paper"].values()), "paper fixture")
    for field, bad in [("tag", log[2]["tag"]), ("input_sha256", "broken"),
                       ("text", "wrong"), ("stop", "cap")]:
        corrupt = deepcopy(log)
        corrupt[1][field] = bad
        try:
            rb.verify(k, tok, ids, corrupt)
        except ValueError:
            continue
        raise ValueError("Missed " + field)
    try:
        rb.verify(k, tok, ids, log[:-1])
    except ValueError:
        pass
    else:
        raise ValueError("Missed absent footer")
    for key in full["single"]:
        by_tag[key]["text"] = z.NAMES[0]
    flat = rb.score(by_tag)
    z.ensure(all(q["exact_pairs"] == 0 and q["single"]["exact"] == 8 for q in flat["store"].values()),
             "one name must not pass a pair")
    tag = "late.index.AB.keepFirst.0"
    for text, stop, want in [(z.NAMES[0], "cap", "capped"), ("不是 " + z.NAMES[0], "eos", "target_mentioned_only"),
                             (" / ".join(z.NAMES), "eos", "both"), ("", "eos", "neither")]:
        z.ensure(rb.classify(tag, dict(text=text, stop=stop)) == want, want)
    by_tag[tag]["stop"] = "cap"
    z.ensure(rb.score(by_tag)["contrasts"]["late-early"]["delta"] is None, "cap is not a miss")
    print(k, "offline inputs, mock replies and rejection checks OK")


if __name__ == "__main__":
    check("m", Path(sys.argv[1]))
    check("q", Path(sys.argv[2]))
