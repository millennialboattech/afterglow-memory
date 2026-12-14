"""Opt-in tea chat v0.2. One small, local notebook per conversation group."""
import argparse
from contextlib import closing
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import sys
import uuid

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import chat
from resident import PORT, ResidentReader

POLICY = chat.POLICY.replace("dated quotations", "quotations in time order")
MENU = re.compile(r"(?m)^\s*1[.、)]\s*\S[^\n]*\n\s*2[.、)]\s*\S")
TIME = re.compile(r"哪天|日期|几[点月号]|多久|何时|什么时候|时间|昨天|今天|上周|\b(when|date|yesterday|time)\b", re.I)
TAG = re.compile(r"^【([^】\n]{1,40})】")
GAP = " Earlier records incomplete. Do not infer a final decision from missing records; ask if needed."


def digest(ids):
    return hashlib.sha256(json.dumps(ids, separators=(",", ":")).encode()).hexdigest()


def safe(text):
    # Keep quoted data from introducing extra Mistral message delimiters.
    return (text.replace("[INST]", r"\u005bINST]").replace("[/INST]", r"\u005b/INST]")
            .replace("</s>", r"\u003c/s>").replace("<s>", r"\u003cs>"))


def label(line):
    match = TAG.match(line)
    if not match:
        return {}
    value = match.group(1)
    return {"material_label" if value.startswith("提示") else "self_report": value}


def span(numbers):
    if not numbers:
        return "-"
    if len(numbers) == 1:
        return str(numbers[0])
    if numbers[-1] - numbers[0] + 1 == len(numbers):
        return f"{numbers[0]}-{numbers[-1]}"
    return ",".join(map(str, numbers))


def build(reader, rows, recent, question, status, alerts, scanned, dates):
    """All included turns contain both voices. Native suffix follows the quoted past."""
    selected = rows + recent
    shown = [r["id"] for r in selected]
    policy = POLICY
    if scanned:
        # An over-budget ledger cannot swallow the question. Exact IDs stay in the trace.
        where = span(scanned)
        if len(where) > 60:
            where = f"{len(scanned)}_rows"
        note = f"scan={where} shown=both:{span(shown)} dates={'on' if dates else 'off'}"
        if status != "all_shown":
            note += " " + status + GAP
        if alerts:
            note += " Multiple lists found. Ask which list if unclear."
        policy += "\n" + note
    else:
        policy += "\nNo past turns in this notebook."
    history = []
    multi = len({r["session"] for r in selected}) > 1
    sessions = {}
    for r in selected:
        item = [r["id"]]
        if multi:
            item.append("session" + str(sessions.setdefault(r["session"], len(sessions) + 1)))
        if dates:
            item.append(r["at"])
        item.extend(["user", r["user_text"], "assistant", r["assistant_text"]])
        history.append(item)
    messages = []
    if rows:
        policy += "\n" + safe(json.dumps(history[:len(rows)], ensure_ascii=False, separators=(",", ":")))
    for r, item in zip(recent, history[len(rows):]):
        prefix = (" ".join(map(str, item[:-4])) + " ") if dates or multi else ""
        messages.extend([dict(role="user", content=prefix + safe(r["user_text"])),
                         dict(role="assistant", content=safe(r["assistant_text"]))])
    messages.append(dict(role="user", content=("Current user:\n" if rows else "") + safe(question)))
    messages[0]["content"] = policy + "\n\n" + messages[0]["content"]
    ids = list(reader.encode_messages(messages))
    return ids, shown


def recall(db, session, question, reader):
    """A lexical first pass, then one chronological reread, never a guessed answer."""
    rows = list(db.execute("SELECT * FROM turns ORDER BY id"))
    scanned = [r["id"] for r in rows]
    live = []
    # A resumed session must not reorder intervening sessions.
    for r in rows[-4:][::-1]:
        if r["session"] != session:
            break
        live.insert(0, r)
    past = rows[:len(rows)-len(live)]
    archived = {r["id"] for r in past}
    # history_groups starts with up to four active-session turns, then lexical hits.
    active = min(4, sum(r["session"] == session for r in rows))
    hits = chat.history_groups(db, session, question)[active:]
    first = sorted({r["id"] for group in hits for r in group if r["id"] in archived})
    dates = bool(TIME.search(question))
    # Expand even on indirect reference. Never require a special verb for "changed my mind".
    leads = first or not past or active or bool(
        re.search(r"刚才|上[回次]|之前|那句|还记得|刚刚|刚说|聊过|你说过|我们说", question))
    quotes = past if leads else []
    status = "empty" if not rows else ("all_shown" if leads else "no_match")
    alerts = [r["id"] for r in rows if MENU.search(r["assistant_text"])]

    def encode():
        visible_lists = sum(r["id"] in alerts for r in quotes + live)
        return build(reader, quotes, live, question, status, visible_lists > 1, scanned, dates)

    ids, shown = encode()
    initial = len(ids)
    if initial > reader.input_budget and rows:
        # Never return a stale prefix. Try only suffixes ending at the latest turn.
        # No claim of global optimality: BPE length need not be monotone.
        candidates = quotes + live
        native_count = len(live)
        status = "budget_gap"
        lo, hi = 0, len(candidates)
        quotes, live = [], []
        ids, shown = encode()
        while lo + 1 < hi:
            count = (lo + hi) // 2
            recent = min(native_count, count)
            tail = candidates[-count:]
            quotes, live = tail[:count-recent], tail[count-recent:]
            trial, visible = encode()
            if len(trial) <= reader.input_budget:
                ids, shown, lo = trial, visible, count
            else:
                hi = count
    if len(ids) > reader.input_budget:
        raise ValueError("输入和必要的缺档说明超出预算。本轮未发送，请缩短问题。")
    available = set(shown)
    return ids, dict(version="0.2", scope="this_db", scan=scanned, first_archive=first,
                     reread=bool(past and leads), status=status, lists=alerts,
                     shown_both=shown, native=[i for i in shown if i not in archived], dates=dates,
                     omitted=[i for i in scanned if i not in available], budget=reader.input_budget,
                     candidate_tokens=initial, tokens=len(ids), input_sha256=digest(ids))


def exchange(db, session, question, reader):
    if not question.strip():
        raise ValueError("空消息未发送。")
    ids, audit = recall(db, session, question, reader)
    reply = reader.answer(ids)
    trace = getattr(reader, "last_trace", None)
    if trace is not None and (trace["input_ids"] != ids or trace["text"].strip() != reply):
        raise ValueError("推理回执与请求或回答不符，未写入。")
    if not reply.strip():
        raise ValueError("模型没有返回正文，未写入。")
    audit["speaker_hint"] = label(question)
    with db:
        turn = db.execute("INSERT INTO turns(session,at,user_text,assistant_text,used_ids) VALUES(?,?,?,?,?)",
                          (session, datetime.now(timezone.utc).isoformat(), question, reply,
                           json.dumps(audit["shown_both"]))).lastrowid
        db.execute("CREATE TABLE IF NOT EXISTS recall_v02 (turn_id INTEGER PRIMARY KEY, audit TEXT NOT NULL)")
        db.execute("INSERT INTO recall_v02 VALUES(?,?)", (turn, json.dumps(audit)))
        if trace is not None:
            db.execute("CREATE TABLE IF NOT EXISTS inference_traces (turn_id INTEGER PRIMARY KEY, trace TEXT NOT NULL)")
            db.execute("INSERT INTO inference_traces VALUES(?,?)", (turn, json.dumps(trace)))
    return turn, reply, audit


def open_notebook(path):
    # Explicit opt-in only. Never open the real tea database for a trial.
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        path.touch(exist_ok=False)
    except FileExistsError:
        import sqlite3
        with closing(sqlite3.connect(path.resolve().as_uri()+"?mode=ro", uri=True)) as check:
            if not check.execute("SELECT 1 FROM sqlite_master WHERE name='tea_trial_v02' AND type='table'").fetchone():
                raise ValueError("请选择新文件或 v0.2 试聊库，原茶铺库不动。")
    db = chat.open_memory(path)
    db.execute("CREATE TABLE IF NOT EXISTS tea_trial_v02 (version TEXT)")
    return db


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("line", nargs="?", help="单句，省略时进入交互聊天")
    parser.add_argument("--session", help="同一窗口复用同一个名字，隔窗请换名")
    parser.add_argument("--db", type=Path, required=True, help="新的本地试聊库，保留在本机")
    parser.add_argument("--resident", type=int, default=PORT)
    parser.add_argument("--budget", type=int)
    args = parser.parse_args()
    if args.line is not None and not args.session:
        parser.error("单句方式需要 --session，以免无意间每轮换窗")
    reader = ResidentReader(args.resident)
    if args.budget is not None:
        if not 0 < args.budget <= reader.input_budget:
            parser.error("预算应在模型输入上限之内")
        reader.input_budget = args.budget
    session = args.session or uuid.uuid4().hex
    with closing(open_notebook(args.db)) as db:
        while True:
            if args.line is None:
                try:
                    line = input("你（/new 换窗，/quit 退出）> ").strip()
                except (KeyboardInterrupt, EOFError):
                    return
                if line == "/quit":
                    return
                if line == "/new":
                    session = uuid.uuid4().hex
                    continue
                if not line:
                    continue
            else:
                line = args.line
            turn, reply, audit = exchange(db, session, line, reader)
            print(json.dumps(dict(session=session, turn_id=turn, mistral=reply, recall=audit,
                                  stop=reader.last_trace["stop"]), ensure_ascii=False, indent=2))
            if args.line is not None:
                return


if __name__ == "__main__":
    main()
