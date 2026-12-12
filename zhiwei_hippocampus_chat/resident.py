"""One local inference process for chat.py, mion_talk.py and JSONL experiments."""
import argparse
from contextlib import closing
from datetime import datetime, timezone
import hashlib
from http.client import HTTPConnection
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import os
from pathlib import Path
import sqlite3
import time
import uuid

from chat import DEFAULT_MODEL, MistralReader


PORT = 17861
HOST = "127.0.0.1"


def now():
    return datetime.now(timezone.utc).isoformat()


def encode(reader, request):
    fields = [name for name in ("messages", "prompt", "input_ids") if name in request]
    if len(fields) != 1:
        raise ValueError("Supply exactly one of messages, prompt or input_ids.")
    field = fields[0]
    value = request[field]
    if field == "messages":
        ids = reader.tokenizer.apply_chat_template(value, tokenize=True, add_generation_prompt=True)
    elif field == "prompt" and isinstance(value, str):
        ids = reader.encode(value)
    elif field == "input_ids":
        ids = value
    else:
        raise ValueError("prompt must be a string")
    vocab = reader.model.get_input_embeddings().num_embeddings
    if not isinstance(ids, list) or not ids or any(type(i) is not int or not 0 <= i < vocab for i in ids):
        raise ValueError("Invalid or empty token sequence")
    return ids


def observe(reader, ids, spec):
    """Optional separate prefill forward on precisely the generation input."""
    if not isinstance(spec, dict) or set(spec) - {"layers", "top_k"}:
        raise ValueError("observe accepts layers and top_k")
    layers = spec.get("layers", [])
    count = reader.model.config.num_hidden_layers
    if not isinstance(layers, list) or any(type(i) is not int or not 0 <= i <= count for i in layers):
        raise ValueError(f"hidden_states indices must be integers in 0..{count}")
    k = spec.get("top_k", 0)
    if type(k) is not int or not 0 <= k <= min(100, reader.model.config.vocab_size):
        raise ValueError("invalid top_k")
    if not layers and not k:
        raise ValueError("request at least one observation")
    torch = reader.torch
    x = torch.tensor([ids], device=reader.model.get_input_embeddings().weight.device)
    with torch.inference_mode():
        out = reader.model(input_ids=x, attention_mask=torch.ones_like(x), use_cache=False,
                           output_hidden_states=bool(layers), return_dict=True)
        result = dict(position=len(ids)-1, input_token_id=ids[-1])
        if layers:
            result["hidden_states"] = {str(i): out.hidden_states[i][0, -1].float().tolist() for i in layers}
        if k:
            values, indices = out.logits[0, -1].float().topk(k)
            result["next_token_top_k"] = list(zip(indices.tolist(), values.tolist()))
    return result


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass

    def send_json(self, status, obj):
        data = json.dumps(obj, ensure_ascii=True, allow_nan=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        if (self.headers.get("Host") != f"{HOST}:{self.server.server_port}"
                or self.headers.get("Origin") or self.headers.get_content_type() != "application/json"):
            self.send_json(403, {"error": "Use the local JSON client."})
            return
        try:
            length = int(self.headers.get("Content-Length", 0))
            if not 0 < length <= 2_000_000:
                raise ValueError("Invalid request size")
            request = json.loads(self.rfile.read(length))
            meta = self.server.meta
            if self.path == "/info":
                self.send_json(200, meta)
                return
            if self.path not in ("/encode", "/generate"):
                self.send_json(404, {"error": "Unknown endpoint"})
                return
            if request["instance"] != meta["instance"]:
                raise ValueError("Model process changed; reopen the client.")
            reader = self.server.reader
            ids = encode(reader, request)
            if self.path == "/encode":
                self.send_json(200, {"input_ids": ids})
                return
            cap = request.get("max_new_tokens", reader.reply_budget)
            if type(cap) is not int or not 1 <= cap or len(ids) + cap > meta["context_budget"]:
                raise ValueError("Input plus requested output exceeds the model service budget.")
            start = time.monotonic()
            observation = observe(reader, ids, request["observe"]) if "observe" in request else None
            tokens = reader.generate_tokens(ids, cap)
            tok = reader.tokenizer
            trace = dict(model=meta, at=now(), input_ids=ids, decoded_input=tok.decode(ids, skip_special_tokens=False),
                         generated_ids=tokens, text=tok.decode(tokens, skip_special_tokens=True),
                         max_new_tokens=cap, stop="eos" if tokens[-1] == tok.eos_token_id else "cap",
                         elapsed_s=round(time.monotonic() - start, 3))
            if observation is not None:
                trace["observation"] = observation
            self.send_json(200, trace)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            return
        except (ValueError, TypeError, KeyError, IndexError) as exc:
            self.send_json(400, {"error": str(exc)})
        except Exception as exc:
            self.send_json(500, {"error": f"{type(exc).__name__}: {exc}"})


def serve(path, port):
    import transformers
    with HTTPServer((HOST, port), Handler) as server:
        reader = MistralReader(path)
        config_sha = hashlib.sha256((path / "config.json").read_bytes()).hexdigest()
        server.reader = reader
        try:
            template = reader.tokenizer.get_chat_template()
        except ValueError:
            template = None
        server.meta = dict(instance=uuid.uuid4().hex, pid=os.getpid(), started=now(), model_path=str(path.resolve()),
                           config_sha256=config_sha, template_sha256=hashlib.sha256(template.encode()).hexdigest()
                           if template else None, torch=reader.torch.__version__, transformers=transformers.__version__,
                           device=str(reader.model.get_input_embeddings().weight.device), dtype=str(reader.model.dtype),
                           input_budget=reader.input_budget, context_budget=reader.input_budget + reader.reply_budget,
                           do_sample=False, num_beams=1)
        print(json.dumps(dict(ready=True, port=server.server_port, **server.meta)), flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


class ResidentReader:
    def __init__(self, port):
        self.port = port
        self.meta = self.post("/info", {})
        self.input_budget = self.meta["input_budget"]
        self.last_trace = None

    def post(self, route, data):
        with closing(HTTPConnection(HOST, self.port, timeout=1800)) as conn:
            conn.request("POST", route, json.dumps(data).encode(), {"Content-Type": "application/json"})
            response = conn.getresponse()
            body = json.load(response)
            if response.status != 200:
                raise ValueError(body["error"])
            return body

    def encode(self, text):
        return self.post("/encode", dict(instance=self.meta["instance"], prompt=text))["input_ids"]

    def encode_messages(self, messages):
        return self.post("/encode", dict(instance=self.meta["instance"], messages=messages))["input_ids"]

    def generate(self, request):
        return self.post("/generate", dict(request, instance=self.meta["instance"]))

    def answer(self, ids):
        self.last_trace = self.generate(dict(input_ids=ids))
        return self.last_trace["text"].strip()


def run_batch(port, source, target):
    reader = ResidentReader(port)
    with source.open(encoding="utf-8-sig") as inputs, target.open("x", encoding="utf-8") as outputs:
        for number, line in enumerate(inputs, 1):
            if not line.strip():
                continue
            try:
                item = json.loads(line)
                item_id = item["id"]
                result = reader.generate(item)
                print(json.dumps(dict(id=item_id, line=number, **result)), file=outputs, flush=True)
            except Exception as exc:
                print(json.dumps(dict(line=number, error=str(exc))), file=outputs, flush=True)
                raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="action", required=True)
    server = subs.add_parser("serve")
    server.add_argument("--model", type=Path, default=DEFAULT_MODEL)
    info = subs.add_parser("info")
    batch = subs.add_parser("batch")
    batch.add_argument("input", type=Path)
    batch.add_argument("output", type=Path)
    for sub in (server, info, batch):
        sub.add_argument("--port", type=int, default=PORT)
    show = subs.add_parser("show")
    show.add_argument("--db", type=Path, required=True)
    show.add_argument("--turn", type=int, required=True)
    args = parser.parse_args()
    if args.action == "serve":
        serve(args.model, args.port)
    elif args.action == "info":
        print(json.dumps(ResidentReader(args.port).meta, indent=2))
    elif args.action == "batch":
        run_batch(args.port, args.input, args.output)
    else:
        uri = args.db.resolve().as_uri() + "?mode=ro"
        with closing(sqlite3.connect(uri, uri=True)) as db:
            exists = db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='inference_traces'").fetchone()
            row = exists and db.execute("""SELECT t.used_ids, i.trace FROM turns t JOIN inference_traces i
                                          ON i.turn_id=t.id WHERE t.id=?""", (args.turn,)).fetchone()
        if not row:
            parser.exit(1, "No resident inference trace for that turn.\n")
        print(json.dumps(dict(turn=args.turn, used_ids=json.loads(row[0]), **json.loads(row[1])),
                         ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
