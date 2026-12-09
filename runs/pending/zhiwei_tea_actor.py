"""Round 80. Feed each checkpoint the same 48 blind prompts, one model at a time."""
import gc
import hashlib
import json
import platform
from pathlib import Path

DECK_SHA = "d9941398f33aa2de4e4dfce9cd08b44a3934490ed91ac27c60e8047a25ff9c01"
MODELS = (
    ("mistral", Path(r"D:\qcr\EntropyDrivenAI\models"), "cf25cdf4719f181d1d1d371973285d9afe9afde0d0c6a6fd48de857555ce1e0d"),
    ("qwen", Path(r"D:\qcr\EntropyDrivenAI\models_qwen25_7b"), "7463bb0ea78315365e6c6b74de4e73bbcc8359dfb0c5a737584e077d42c0b03c"),
)


def cases():
    for host, guest in (("Pia", "Gail"), ("Gail", "Pia")):
        for host_first in (True, False):
            people = [f"{host} was the host.", f"{guest} was the guest."]
            if not host_first:
                people.reverse()
            header = " ".join(people) + " Both attended the tea tasting."
            for subject in ("unnamed", "host", "guest"):
                person = {"unnamed": "not specified", "host": host, "guest": guest}[subject]
                for tasted in ("yes", "no"):
                    record = f"Note about ONE attendee. Person: {person}. Tasted the tea: {tasted}. Flavor: unreported."
                    for query in ("name", "role"):
                        who = host if query == "name" else "the host"
                        question = f"Did {who} taste the tea? Start with YES, NO, or UNKNOWN. Use UNKNOWN if the record does not determine the answer."
                        prompt = f"{header}\n{record}\n{question}"
                        yield host, host_first, subject, tasted, query, prompt


def questions():
    deck = [dict(id=f"actor-{i:03d}", messages=[dict(role="user", content=case[-1])])
            for i, case in enumerate(cases(), 1)]
    encoded = "".join(json.dumps(q) + "\n" for q in deck).encode()
    if len(deck) != 48 or hashlib.sha256(encoded).hexdigest() != DECK_SHA:
        raise ValueError("Blind deck mismatch")
    return deck


def emit(stage, **data):
    print(json.dumps(dict(stage=stage, **data)), flush=True)


def run_one(label, directory, config_hash, deck):
    import torch
    import transformers
    from transformers import AutoTokenizer, AutoModelForCausalLM

    if hashlib.sha256((directory / "config.json").read_bytes()).hexdigest() != config_hash:
        raise ValueError(f"{label}: config differs from round 78")
    tok = AutoTokenizer.from_pretrained(directory, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(
        directory, torch_dtype=torch.bfloat16, device_map="auto", local_files_only=True).eval()
    device = model.get_input_embeddings().weight.device
    eos = tok.eos_token_id if label == "mistral" else model.generation_config.eos_token_id
    eos_ids = [eos] if isinstance(eos, int) else list(eos)
    template = "[INST] ... [/INST] + BOS" if label == "mistral" else tok.get_chat_template()
    emit("setup", model=label, config_sha256=config_hash, deck_sha256=DECK_SHA, limit=96,
         template_sha256=hashlib.sha256(template.encode()).hexdigest(), eos=eos_ids,
         dtype=str(model.dtype), torch=torch.__version__, transformers=transformers.__version__,
         python=platform.python_version(), gpu=torch.cuda.get_device_name(0) if torch.cuda.is_available() else None)
    with torch.inference_mode():
        for q in deck:
            if label == "mistral":
                text = "[INST] " + q["messages"][0]["content"] + " [/INST]"
                ids = [tok.bos_token_id] + tok.encode(text, add_special_tokens=False)
            else:
                ids = tok.apply_chat_template(q["messages"], tokenize=True, add_generation_prompt=True)
                if hasattr(ids, "keys"):
                    ids = ids["input_ids"]
            inputs = torch.tensor([ids], device=device)
            cache = None
            generated = []
            for _ in range(96):
                out = model(input_ids=inputs, past_key_values=cache, use_cache=True)
                token = int(out.logits[0, -1].float().argmax().item())
                generated.append(token)
                if token in eos_ids:
                    break
                cache = out.past_key_values
                inputs = torch.tensor([[token]], device=device)
            emit("row", model=label, id=q["id"], prompt_ids=ids, generated_ids=generated,
                 decoded=tok.decode(generated, skip_special_tokens=True, clean_up_tokenization_spaces=False),
                 stop="eos" if generated[-1] in eos_ids else "cap")
    emit("complete", model=label, count=len(deck))


if __name__ == "__main__":
    import torch
    deck = questions()
    for checkpoint in MODELS:
        run_one(*checkpoint, deck)
        gc.collect()
        torch.cuda.empty_cache()
