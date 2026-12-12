"""Recheck Mion's published #86 log against #83 and a local tokenizer, no inference."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path

from transformers import AutoTokenizer


def replies(path):
    rows = [json.loads(s) for s in path.read_text(encoding="utf-8-sig").splitlines()
            if s.startswith("{")]
    if rows[-1]["stage"] != "complete":
        raise ValueError("Missing completion record")
    outputs = [r for r in rows if r["stage"] == "reply"]
    index = {r["condition"]: r for r in outputs}
    if len(outputs) != len(index):
        raise ValueError("Duplicate condition")
    return index


def main():
    root = Path(__file__).resolve().parents[1]
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--tokenizer", type=Path, required=True)
    p.add_argument("--old", type=Path, default=root / "runs/done/zhiwei_signboard_decision/output.txt")
    p.add_argument("--log", type=Path, default=root / "第86刀_原始输出_Mion_20261212.log")
    args = p.parse_args()
    tok = AutoTokenizer.from_pretrained(args.tokenizer, local_files_only=True)
    prior, current = replies(args.old), replies(args.log)
    suffix = "\n请只写最终店名；尚未决定就写「未定」。"
    pairs = [f"{layout}/full/{order}/{decision}" for layout in ("json", "lines")
             for order in ("OR", "RO") for decision in ("first", "second", "open")]
    if len(prior) != 40 or set(current) != {a + "/" + k for k in pairs for a in "AB"}:
        raise ValueError("Unexpected deck")
    for k in pairs:
        old = prior[k]
        a = current["A/" + k]
        if any(old[f] != a[f] for f in ("input_ids", "generated_ids")):
            raise ValueError("Baseline mismatch " + k)
        prompt = old["decoded_input"].removeprefix("<s> [INST] ").removesuffix(" [/INST]")
        for arm, text in (("A", prompt), ("B", prompt + suffix)):
            row = current[arm + "/" + k]
            ids = tok.apply_chat_template([dict(role="user", content=text)], tokenize=True,
                                          add_generation_prompt=True)
            if list(ids) != row["input_ids"] or tok.decode(ids) != row["decoded_input"]:
                raise ValueError("Prompt mismatch " + k)
            generated = row["generated_ids"]
            if (tok.decode(generated, skip_special_tokens=True) != row["text"] or
                    row["stop"] != "eos" or generated[-1] != tok.eos_token_id):
                raise ValueError("Log mismatch " + k)
    print("template", hashlib.sha256(tok.get_chat_template().encode()).hexdigest())
    print("matched A pairs", len(pairs), "matched prompts and EOS", len(current))
    print("distinct inputs", len({tuple(r["input_ids"]) for r in current.values()}))
    for prefix in ("A/", "B/json/", "B/lines/"):
        print(prefix, Counter(r["text"] for k, r in current.items() if k.startswith(prefix)))


if __name__ == "__main__":
    main()
