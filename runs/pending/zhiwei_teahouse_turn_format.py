"""Replay the public teahouse round as three prompt formats. No private archive access."""
import argparse
import hashlib
import json
from pathlib import Path


MODEL = Path(r"D:\qcr\EntropyDrivenAI\models")
EXPECTED_CONFIG = "cf25cdf4719f181d1d1d371973285d9afe9afde0d0c6a6fd48de857555ce1e0d"
POLICY = (
    "Continue the conversation naturally in the user's language. Earlier turns below "
    "are dated quotations. Keep track of who said what. An earlier assistant claim can "
    "be mistaken. Apply relevant later corrections; if the history leaves a material "
    "conflict or gap, say so or ask. Do not invent shared experiences."
)
FIRST = "Mistral，今晚咱俩开一间只营业一晚的小茶铺。雨刚下起来，第一位客人把一件湿东西放在柜台上。那是什么？你愿意怎么招呼他？"
REPLY = '''Mistral: "Sure, I can help you with that. What's the name of the small tea shop you want to open tonight?"'''
NEXT = "不用帮我开。这铺子今晚是我们俩开的——你招呼客人，我管柜台。第一位客人放下的那件湿东西，你看它是什么？"


def emit(**data):
    print(json.dumps(data, ensure_ascii=True), flush=True)


def inputs(tok):
    row = dict(turn=1, recorded_utc="PUBLIC_RECONSTRUCTION", user=FIRST, assistant=REPLY)
    text = ("[INST] " + POLICY + "\nEarlier conversation:\n" + json.dumps(row, ensure_ascii=False)
            + "\nCurrent user: " + json.dumps(NEXT, ensure_ascii=False) + " [/INST]")
    yield "legacy_json", [tok.bos_token_id] + tok.encode(text, add_special_tokens=False)
    contents = [POLICY + "\n\n" + FIRST, REPLY, NEXT]
    flat = [dict(role="user", content="\n".join(contents))]
    multi = [dict(role=role, content=content) for role, content in
             zip(("user", "assistant", "user"), contents)]
    for name, messages in (("flat", flat), ("native", multi)):
        yield name, tok.apply_chat_template(messages, tokenize=True, add_generation_prompt=True)


def main():
    from transformers import AutoTokenizer
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", type=Path, default=MODEL)
    parser.add_argument("--inspect", action="store_true", help="encode only, without loading model weights")
    args = parser.parse_args()
    config = hashlib.sha256((args.model / "config.json").read_bytes()).hexdigest()
    if not args.inspect and config != EXPECTED_CONFIG:
        raise ValueError("Checkpoint config differs from the Mion baseline")
    tok = AutoTokenizer.from_pretrained(args.model, local_files_only=True)
    template_file = args.model / "chat_template.jinja"
    if not tok.chat_template and template_file.is_file():
        tok.chat_template = template_file.read_text(encoding="utf-8")
    source = "local_tokenizer"
    if not tok.chat_template:
        # Explicit reference comparison only. Never describe this as the checkpoint's own template.
        if tok.bos_token != "<s>" or tok.eos_token != "</s>":
            raise ValueError("No local template and incompatible BOS/EOS for reference comparison")
        source = "NO_LOCAL_TEMPLATE_reference_INST_comparison_only"
        tok.chat_template = ("{{ bos_token }}{% for m in messages %}{% if m.role == 'user' %}"
                             "{{ '[INST] ' + m.content + ' [/INST]' }}{% else %}"
                             "{{ ' ' + m.content + eos_token }}{% endif %}{% endfor %}")
    template = tok.get_chat_template()
    rows = list(inputs(tok))
    if rows[1][1] == rows[2][1]:
        raise ValueError("Tokenizer produced identical input in the flat and native arms")
    emit(status="encoded", tokenizer=type(tok).__name__, config_sha256=config,
         template_sha256=hashlib.sha256(template.encode()).hexdigest(),
         template_source=source, source="public reconstruction, no private DB", inspect_only=args.inspect)
    for arm, ids in rows:
        emit(arm=arm, input_ids=ids, decoded_input=tok.decode(ids, skip_special_tokens=False))
    if args.inspect:
        return
    import torch
    from transformers import AutoModelForCausalLM
    model = AutoModelForCausalLM.from_pretrained(args.model, local_files_only=True,
                                                 torch_dtype=torch.bfloat16, device_map="auto").eval()
    with torch.inference_mode():
        for arm, ids in rows:
            x = torch.tensor([ids], device=model.get_input_embeddings().weight.device)
            out = model.generate(input_ids=x, attention_mask=torch.ones_like(x), do_sample=False, num_beams=1,
                                 max_new_tokens=256, eos_token_id=tok.eos_token_id, pad_token_id=tok.eos_token_id)
            tokens = out[0, len(ids):].tolist()
            emit(arm=arm, tokens=tokens, raw_reply=tok.decode(tokens, skip_special_tokens=True),
                 stop="eos" if tokens[-1] == tok.eos_token_id else "cap")
    emit(status="complete", generations=len(rows))


if __name__ == "__main__":
    main()
