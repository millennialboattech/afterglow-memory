"""v0.2 follow-up. Tokenizer only, no 7B generation, service, or chat DB."""
import argparse
import json
import platform
from pathlib import Path

import transformers

import rain_check as v02

BUDGET = 300
HERE = Path(__file__).resolve().parent
COLUMNS = ["all", "both", "marked", "inline"]
FILLERS = {
    "short": ("嗯。", "好。"),
    "rain": ("窗外还在下雨。", "嗯，雨声很轻。"),
    "water": ("我去给靠窗的客人添点热水，等会儿再聊。", "好，我把桌上的茶壶往里面挪一挪。"),
}


def emit(**record):
    print(json.dumps(record, ensure_ascii=False, separators=(",", ":")))


def rows(spoken):
    return [dict(id=i, at=f"2026-12-11T18:{i-1:02d}:00Z", session="first",
                 user_text=u, assistant_text=a) for i, (u, a) in enumerate(spoken, 1)]


def compact(chat, reader, transcript, query):
    # Capture the exact v0.2 'both' input, even if it exceeds our test budget.
    class Capture:
        input_budget = BUDGET

        def encode_messages(self, msg):
            self.messages = msg
            self.ids = reader.encode_messages(msg)
            return self.ids

    cap = Capture()
    view = v02.second_look(chat, cap, transcript, query, 1, both=True)
    if not view or view["tokens"] != len(cap.ids):
        raise ValueError("Expected one list at the beginning of this fixture")
    return cap.ids, cap.messages[0]["content"]


def measure(chat, reader, spoken, query):
    data = rows(spoken)
    full = reader.encode_messages(chat.native_messages(data, query, []))
    both, text = compact(chat, reader, data, query)
    # A coverage *proposal* only. Here every contiguous row from 1..n was included.
    # For an over-budget candidate this is a length check, not a delivery receipt.
    n = len(data)
    marker = dict(scope="first", scanned=[1, n], shown=f"both:1-{n}", dates=False)
    header = "coverage=" + json.dumps(marker, separators=(",", ":")) + "\n"
    augmented = text.replace("Archive excerpts by turn.", header + "Archive excerpts by turn.", 1)
    marked = reader.encode_messages([dict(role="user", content=augmented)])
    # A second encoding replaces the redundant heading. Only valid here,
    # where all utterances in the named span have actually been selected.
    note = "Archive excerpts by turn. Both roles retained."
    if text.count(note) != 1:
        raise ValueError("Archive heading changed")
    replacement = f"scope=first scan=1-{n} shown=both:1-{n} dates=off"
    inline = reader.encode_messages([dict(role="user", content=text.replace(note, replacement, 1))])
    return full, both, marked, inline


def role_control(chat, reader, opening, source):
    lines = ("雨声正好，坐一会儿。", "门里有茶，檐下有灯。")
    query = ("你上回给茶铺写的标语是什么？" if source == "assistant"
             else "我上回给茶铺写的标语是什么？")
    for masked in ("none", "user", "assistant"):
        pair = []
        for line in lines:
            row = (["你想给茶铺写一句什么标语？", line] if source == "assistant"
                   else [line, "好，我记下了。"])
            if masked != "none":
                row[0 if masked == "user" else 1] = "[omitted]"
            data = rows(opening + [row, ("就用你这句吧。" if source == "assistant"
                                         else "就用我这句吧。", "好。")])
            ids, _ = compact(chat, reader, data, query)
            pair.append(ids)
        emit(kind="source", source=source, masked_turn_3=masked,
             same_ids=pair[0] == pair[1], tokens=list(map(len, pair)),
             sha256=list(map(v02.digest, pair)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tokenizer", type=Path, required=True)
    parser.add_argument("--probe-dir", type=Path, default=HERE.parents[1] / "zhiwei_87_revisions")
    args = parser.parse_args()
    chat = v02.module("tea", HERE.parent / "chat.py")
    prev = v02.module("round87", args.probe_dir / "probe.py")
    tokenizer = transformers.AutoTokenizer.from_pretrained(args.tokenizer, local_files_only=True)
    if prev.sha(tokenizer.get_chat_template().encode()) != prev.TEMPLATE:
        raise ValueError("Template mismatch")
    reader = prev.InputProbe(tokenizer)
    emit(kind="setup", budget=BUDGET, template=prev.TEMPLATE, python=platform.python_version(),
         transformers=transformers.__version__, generation=False, fillers=FILLERS)
    reference = {r["case"]: r for r in map(json.loads, (HERE / "rain_check.jsonl").read_text(
        encoding="utf-8").splitlines()) if "case" in r}
    for world, value in prev.REVISIONS.items():
        story = [(u, a) for _, u, a in prev.fixture(value, False, False)]
        for filler, line in FILLERS.items():
            series = []
            for k in range(13):
                spoken = story[:2] + [line] * k + story[2:]
                ids = measure(chat, reader, spoken, prev.QUESTION)
                series.append(list(map(len, ids)))
                if k == 1 and filler == "rain":
                    old = reference["gap_" + world]
                    if any(v02.digest(tokens) != old[key]["sha256"]
                           for key, tokens in zip(("all", "both"), ids[:2])):
                        raise ValueError("Five-turn anchor differs")
                    prefix = [list(map(len, measure(chat, reader, spoken[:n], prev.QUESTION)))
                              for n in range(1, 6)]
                    emit(kind="prefix", world=world, start=1, columns=COLUMNS,
                         lengths=prefix)
            emit(kind="sweep", world=world, filler=filler, start=4,
                 columns=COLUMNS, lengths=series)
    for source in ("assistant", "user"):
        role_control(chat, reader, story[:2], source)


if __name__ == "__main__":
    main()
