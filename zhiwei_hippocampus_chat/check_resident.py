"""Local CPU integration check with a deterministic miniature Mistral, no downloads."""
from contextlib import closing
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile

os.environ.update(USE_TF="0", OMP_NUM_THREADS="1", CUDA_VISIBLE_DEVICES="", PYTHONIOENCODING="utf-8")

from resident import ResidentReader


def make_checkpoint(folder):
    import torch
    from transformers import MistralConfig, MistralForCausalLM, PreTrainedTokenizerFast
    from tokenizers import Tokenizer, models, pre_tokenizers
    raw = Tokenizer(models.WordLevel({"<unk>": 0, "<s>": 1, "</s>": 2, "tea": 3}, unk_token="<unk>"))
    raw.pre_tokenizer = pre_tokenizers.Whitespace()
    tok = PreTrainedTokenizerFast(tokenizer_object=raw, unk_token="<unk>", bos_token="<s>", eos_token="</s>")
    tok.chat_template = "{{ bos_token }}{% for m in messages %}{{ m.role + ' ' + m.content + ' ' }}{% endfor %}"
    tok.save_pretrained(folder)
    cfg = MistralConfig(vocab_size=4, hidden_size=16, intermediate_size=32, num_attention_heads=2,
                        num_hidden_layers=1, num_key_value_heads=1, max_position_embeddings=2048,
                        bos_token_id=1, eos_token_id=2, tie_word_embeddings=False)
    model = MistralForCausalLM(cfg)
    with torch.no_grad():
        for param in model.parameters():
            param.zero_()
        model.model.embed_tokens.weight[:, 0] = 1
        model.model.norm.weight.fill_(1)
        model.lm_head.weight[3, 0] = 1
    model.save_pretrained(folder)


def cli(file, *args, stdin=None):
    return subprocess.run([sys.executable, str(Path(__file__).with_name(file)), *map(str, args)],
                          input=stdin, text=True, encoding="utf-8", capture_output=True, check=True, timeout=90).stdout


def main():
    with tempfile.TemporaryDirectory() as temp:
        folder = Path(temp)
        make_checkpoint(folder)
        server = subprocess.Popen([sys.executable, str(Path(__file__).with_name("resident.py")), "serve",
                                   "--port", "0", "--model", temp], stdout=subprocess.PIPE, text=True)
        try:
            ready = json.loads(server.stdout.readline())
            port = ready["port"]
            instance = ready["instance"]
            db = folder / "chat.sqlite3"
            for msg in ("tea one", "tea two"):
                reply = json.loads(cli("mion_talk.py", "--resident", port, "--native", "--db", db, msg))
            assert reply["used_ids"] == [1]
            trace = json.loads(cli("resident.py", "show", "--db", db, "--turn", 2))
            assert trace["model"]["instance"] == instance and trace["generated_ids"] == [3] * 256
            assert trace["used_ids"] == [1] and "tea one" not in trace["text"]
            client = ResidentReader(port)
            req = {"id": "A", "input_ids": [1, 3], "max_new_tokens": 2, "observe": {"layers": [1], "top_k": 2}}
            ins, outs = folder / "in.jsonl", folder / "out.jsonl"
            ins.write_text(json.dumps(req) + "\n", encoding="utf-8")
            cli("resident.py", "batch", "--port", port, ins, outs)
            batch = json.loads(outs.read_text(encoding="utf-8"))
            assert batch["observation"]["next_token_top_k"][0][0] == 3
            assert len(batch["observation"]["hidden_states"]["1"]) == 16
            assert batch["input_ids"] == [1, 3] and batch["generated_ids"] == [3, 3]
            cli("chat.py", "--resident", port, "--db", db, stdin="tea again\n/quit\n")
            try:
                client.generate({"input_ids": [-1]})
            except ValueError:
                pass
            else:
                raise AssertionError("invalid token accepted")
            again = client.generate(req)
            assert again["generated_ids"] == batch["generated_ids"] and again["model"]["instance"] == instance
            with closing(sqlite3.connect(db)) as conn:
                assert conn.execute("SELECT count(*) FROM inference_traces").fetchone()[0] == 3
            print("PASS: one CPU model instance, both chat clients, saved turn traces, independent batch, "
                  "next-token logits and hidden state, repeat request after error.")
        finally:
            server.terminate()
            server.wait(timeout=30)
            server.stdout.close()


if __name__ == "__main__":
    main()
