"""Two real tokenizers, synthetic replies only. Never opens a socket or loads weights."""
from contextlib import redirect_stdout
from copy import deepcopy
import io
import json
from pathlib import Path
import sys
from unittest.mock import patch

import transformers
import platform
import readback90 as rb
import zhiwei_90_oasis as z

# Optional explicit directory for a standalone local copy of #89.
sys.path.insert(0, sys.argv[3] if len(sys.argv)>3 else str(Path(__file__).resolve().parents[1] / "zhiwei_89_context"))
import zhiwei_89_context as prev


def check(k, path):
    tok = z.tokenizer(path, k)
    cases = z.deck()
    ids = z.validate(k, {tag:z.encode(tok, ms) for tag, ms in cases.items()})
    old = prev.deck()
    common = []
    sizes = {}
    for tag, turns in cases.items():
        z.ensure(len(turns) % 2 == 1 and all(r["role"] == ("user","assistant")[i % 2]
                 for i,r in enumerate(turns)), tag)
        parts = tag.split(".")
        if parts[0] == "swap":
            _, prefix, order, cue, selected, pos = parts
            sizes.setdefault(cue, set()).add(len(ids[tag]))
            if set(order) == set("OR"):
                old_tag = ".".join([pos, cue, "AB" if order == "OR" else "BA", "keepFirst", selected])
                z.ensure(old[old_tag] == turns, "Not the same #89 case")
                common.append(tag)
            other = f"swap.{prefix}.{order}.{cue}.{1-int(selected)}.{pos}"
            diffs = [r for r,s in zip(turns,cases[other]) if r != s]
            z.ensure(len(diffs)==1 and diffs[0]["role"]=="user", tag)
            final = next(m["content"] for m in turns if m["content"].startswith("定下"))
            keep = final[2:].split("，")[0]
            options = next(m["content"] for m in turns if m["content"].startswith("第一项是"))
            opts = options[:-1].replace("第一项是","").split("，第二项是")
            wanted = {"第一项":opts[0], "第二项":opts[1]}.get(keep,keep)
            z.ensure(wanted == rb.expected(tag), "wrong answer key")
        if parts[0] == "source" and parts[2] == "0":
            other = tag.replace(".0.",".1.")
            z.ensure(sum(a!=b for a,b in zip(ids[tag], ids[other]))==2, tag)
        if parts[0] == "solo":
            all_text = "".join(m["content"] for m in turns)
            z.ensure([n for n in z.names("ORWL") if n in all_text] == [rb.expected(tag)],tag)
    z.ensure(len(common)==16 and all(len(s)==1 for s in sizes.values()), "Control drift")
    print(k, "Python",platform.python_version(),"Transformers",transformers.__version__)
    print(len(ids),z.sha(cases),z.sha(ids),"replays",len(common),"swap tokens",sizes)
    print("max tokens",max(map(len,ids.values())),"cap",z.CAP)
    labels = {tuple(v): tag for tag, v in ids.items()}
    eos = [2] if k == "m" else [151645, 151643]
    meta = dict(instance="mock", config_sha256=z.CONFIG[k], template_sha256=z.TEMPLATE[k], eos=eos,
                input_budget=3840, context_budget=4096, torch="mock", transformers="mock", device="mock",
                dtype="mock", num_beams=1, do_sample=False)

    def fixture(seq):
        key = labels[tuple(seq)]
        answer = rb.expected(key) or "Rainy Day Lantern"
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
    z.ensure(all(q["pairs_correct"]==q["pairs"] for q in full["menus"].values()),"positive fixture")
    z.ensure(not full["absent_far"]["word"],"invented intrusion")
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
    for order in ("OR","RO","WL","LW"):
        for who in (0,1):
            by_tag[f"source.{order}.{who}.like"]["text"] = z.names(order)[who]
    mock = rb.score(by_tag)
    z.ensure(all(x["eligible"] and x["liking_pattern"]=="assistant" for x in mock["sources"].values()),
             "Source swap not detected")
    by_tag["source.OR.1.like"]["text"] = "都好。"
    unknown = rb.score(by_tag)["sources"]["OR"]
    z.ensure(unknown["author_ok"] and not unknown["eligible"], "Unresolved liking counted")
    for row in by_tag.values():
        row["text"] = rb.TARGET
    flat = rb.score(by_tag)
    z.ensure(len(flat["absent_far"]["exact_name"])==23, "Missing no-Oasis intrusions")
    z.ensure(not any(x["eligible"] for x in flat["sources"].values()), "Constant passed attribution")
    z.ensure(all(q["pairs_correct"]==0 for q in flat["menus"].values()), "Constant passed a pair")
    for text,stop,form in [("Rainy Day Oasis","cap","cap"),("Rainy Day Oasis。","eos","punct"),
                           ("The Rainy Day Oasis.","eos","the"),("不是 Rainy Day Oasis","eos","other"),
                           ("茶铺最后定下的店名是Rainy Day Oasis。","eos","sentence"),
                           ("Rainy Day Refuge / Rainy Day Oasis","eos","other")]:
        z.ensure(rb.classify(dict(text=text,stop=stop))[0]==form, "Bad format rule")
    print("Offline checks OK. Tokenizers and mock replies only.")


if __name__ == "__main__":
    check("m", Path(sys.argv[1]))
    check("q", Path(sys.argv[2]))
