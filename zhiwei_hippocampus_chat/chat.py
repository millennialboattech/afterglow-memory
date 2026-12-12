"""A local conversational memory for Mistral Instruct. Launch README.md's command."""
import argparse
from collections import Counter
from contextlib import closing
from datetime import datetime, timezone
import json
import math
from pathlib import Path
import re
import sqlite3
import uuid


DEFAULT_DB = Path.home() / ".afterglow-playground" / "mistral-chat.sqlite3"
DEFAULT_MODEL = Path(r"D:\qcr\EntropyDrivenAI\models")
STOP = set("a an the is was are were it of to on in and or i you do did what who".split())
POLICY = (
    "Continue the conversation naturally in the user's language. Earlier turns below "
    "are dated quotations. Keep track of who said what. An earlier assistant claim can "
    "be mistaken. Apply relevant later corrections; if the history leaves a material "
    "conflict or gap, say so or ask. Do not invent shared experiences."
)


def open_memory(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path, timeout=15)
    db.row_factory = sqlite3.Row
    db.execute("""CREATE TABLE IF NOT EXISTS turns (
        id INTEGER PRIMARY KEY, session TEXT NOT NULL, at TEXT NOT NULL,
        user_text TEXT NOT NULL, assistant_text TEXT NOT NULL, used_ids TEXT NOT NULL
    )""")
    return db


def terms(text):
    result = set()
    for piece in re.findall(r"[\u3400-\u9fff]+|[a-z0-9]+", text.casefold()):
        if "\u3400" <= piece[0] <= "\u9fff":
            result.update(piece[i:i+2] for i in range(max(1, len(piece)-1)))
        elif piece not in STOP:
            result.add(piece)
    return result


def history_groups(db, session, question):
    # A small personal archive: score older turns with IDF-weighted lexical overlap.
    rows = list(db.execute("SELECT * FROM turns ORDER BY id"))
    recent = [r for r in rows if r["session"] == session][-4:]
    recent_ids = {r["id"] for r in recent}
    older = [r for r in rows if r["id"] not in recent_ids]
    query = terms(question)
    tokens = [terms(r["user_text"] + " " + r["assistant_text"]) for r in older]
    freq = Counter(token for doc in tokens for token in doc & query)
    scores = [sum(math.log1p(len(older) / freq[t]) for t in sorted(doc & query))
              / math.sqrt(max(1, len(doc))) for doc in tokens]
    ranked = sorted(range(len(older)), key=lambda i: (scores[i], older[i]["id"]), reverse=True)
    # Keep a matching turn with its immediate follow-up, which may revise it.
    following = {}
    last = {}
    for row in rows:
        key = row["session"]
        if key in last:
            following[last[key]] = row
        last[key] = row["id"]
    groups = [[r] for r in reversed(recent)]
    for i in ranked[:3]:
        if scores[i] <= 0:
            break
        r = older[i]
        nxt = following.get(r["id"])
        groups.append([r, nxt] if nxt is not None else [r])
    return groups


def render(history, question):
    quotes = [dict(turn=r["id"], recorded_utc=r["at"], user=r["user_text"],
                   assistant=r["assistant_text"]) for r in history]
    # Escape model delimiters inside data before framing the one real instruction.
    def quoted(value):
        return (json.dumps(value, ensure_ascii=False).replace("[", r"\u005b")
                .replace("]", r"\u005d").replace("<", r"\u003c"))
    records = "\n".join(quoted(q) for q in quotes) or "(none)"
    return f"[INST] {POLICY}\nEarlier conversation:\n{records}\nCurrent user: {quoted(question)} [/INST]"


def native_messages(history, question, recent_ids):
    selected = {r["id"]: r for r in history}
    suffix = []
    for i in reversed(recent_ids):
        if i not in selected:
            break
        suffix.append(i)
    quotes = [dict(turn=r["id"], at=r["at"], user=r["user_text"], assistant=r["assistant_text"])
              for r in history if r["id"] not in suffix]
    messages = []
    for i in reversed(suffix):
        messages.extend([dict(role="user", content=selected[i]["user_text"]),
                         dict(role="assistant", content=selected[i]["assistant_text"])])
    if quotes:
        question = "Earlier archive excerpts:\n" + json.dumps(quotes, ensure_ascii=False) + "\nCurrent user:\n" + question
    messages.append(dict(role="user", content=question))
    messages[0]["content"] = POLICY + "\n\n" + messages[0]["content"]
    return messages


def exchange(db, session, question, reader, *, native=False):
    if native:
        recent_ids = [r[0] for r in db.execute(
            "SELECT id FROM turns WHERE session=? ORDER BY id DESC LIMIT 4", (session,))][::-1]

    def encode(selected):
        history = [selected[i] for i in sorted(selected)]
        if native:
            messages = native_messages(history, question, recent_ids)
            if hasattr(reader, "encode_messages"):
                return reader.encode_messages(messages)
            return reader.tokenizer.apply_chat_template(messages, tokenize=True, add_generation_prompt=True)
        return reader.encode(render(history, question))
    selected = {}
    ids = encode(selected)
    if len(ids) > reader.input_budget:
        raise ValueError("这条消息超过单轮输入预算，请分两条发送。")
    for group in history_groups(db, session, question):
        candidate = dict(selected)
        candidate.update({r["id"]: r for r in group})
        trial = encode(candidate)
        if len(trial) <= reader.input_budget:
            selected, ids = candidate, trial
    reply = reader.answer(ids)
    if not reply.strip():
        raise ValueError("模型返回了空内容，本轮尚未保存。")
    used = sorted(selected)
    with db:
        cur = db.execute(
            "INSERT INTO turns(session,at,user_text,assistant_text,used_ids) VALUES (?,?,?,?,?)",
            (session, datetime.now(timezone.utc).isoformat(), question, reply, json.dumps(used)))
        trace = getattr(reader, "last_trace", None)
        if trace is not None:
            db.execute("CREATE TABLE IF NOT EXISTS inference_traces (turn_id INTEGER PRIMARY KEY, trace TEXT NOT NULL)")
            db.execute("INSERT INTO inference_traces VALUES (?,?)", (cur.lastrowid, json.dumps(trace)))
    return cur.lastrowid, reply, used


class MistralReader:
    def __init__(self, path):
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer
        self.torch = torch
        self.tokenizer = AutoTokenizer.from_pretrained(path, local_files_only=True)
        template_file = Path(path) / "chat_template.jinja"
        if not self.tokenizer.chat_template and template_file.is_file():
            self.tokenizer.chat_template = template_file.read_text(encoding="utf-8")
        dtype = torch.bfloat16 if torch.cuda.is_available() else torch.float32
        self.model = AutoModelForCausalLM.from_pretrained(
            path, local_files_only=True, torch_dtype=dtype, device_map="auto").eval()
        self.reply_budget = 256
        self.input_budget = min(4096, self.model.config.max_position_embeddings) - self.reply_budget

    def encode(self, text):
        return [self.tokenizer.bos_token_id] + self.tokenizer.encode(text, add_special_tokens=False)

    def generate_tokens(self, ids, max_new_tokens):
        torch = self.torch
        device = self.model.get_input_embeddings().weight.device
        x = torch.tensor([ids], device=device)
        with torch.inference_mode():
            out = self.model.generate(input_ids=x, attention_mask=torch.ones_like(x),
                                      do_sample=False, num_beams=1, max_new_tokens=max_new_tokens,
                                      eos_token_id=self.tokenizer.eos_token_id,
                                      pad_token_id=self.tokenizer.eos_token_id)
        return out[0, len(ids):].tolist()

    def answer(self, ids):
        tokens = self.generate_tokens(ids, self.reply_budget)
        return self.tokenizer.decode(tokens, skip_special_tokens=True).strip()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", type=Path, default=DEFAULT_MODEL)
    parser.add_argument("--db", type=Path, default=DEFAULT_DB)
    parser.add_argument("--trace", action="store_true", help="show the turn IDs actually sent")
    parser.add_argument("--native", action="store_true", help="use the local tokenizer's chat template for live turns")
    parser.add_argument("--resident", type=int, metavar="PORT", help="use the already-loaded model on localhost")
    args = parser.parse_args()
    if args.resident is None:
        reader = MistralReader(args.model)
    else:
        from resident import ResidentReader
        reader = ResidentReader(args.resident)
    session = uuid.uuid4().hex
    with closing(open_memory(args.db)) as db:
        print(f"本地聊天档案 {args.db.resolve()}。/new 开新对话，/quit 退出。")
        while True:
            try:
                question = input("你 > ").strip()
            except (EOFError, KeyboardInterrupt):
                break
            if question == "/quit":
                break
            if question == "/new":
                session = uuid.uuid4().hex
                print("已开新对话。之前的轮次可按话题找回。")
                continue
            if not question:
                continue
            try:
                number, reply, used = exchange(db, session, question, reader, native=args.native)
            except ValueError as error:
                print(error)
                continue
            print("Mistral >", reply)
            if args.trace:
                print(f"[本轮 #{number}；实际递入的旧轮次 {used}]")


if __name__ == "__main__":
    main()
