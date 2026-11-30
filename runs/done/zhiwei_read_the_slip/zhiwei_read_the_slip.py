"""Read the paper slip first. Gate vector trials only on visible-text choices."""
import hashlib
import json
import math
from pathlib import Path

MODEL = Path(r"D:\qcr\EntropyDrivenAI\models")
DONORS = ("本班暗号是玻璃。", "本班暗号是棉布。")
BLANK = "本班暗号未登记。"
MARK = "\n交接完毕。"
SEED = 20261130


def emit(**values):
    print(json.dumps(values, ensure_ascii=False), flush=True)


def questions(style):
    for glass, cloth in (("1", "2"), ("2", "1")):
        for reverse in (False, True):
            entries = [("玻璃", glass), ("棉布", cloth)]
            if reverse:
                entries.reverse()
            if style == "instruction":
                clauses = [f"若暗号为{word}，答{number}" for word, number in entries]
                question = "；".join(clauses) + "。本班该答哪个数字？只答数字。"
                reply_prefix = ""
            elif style == "choice":
                options = "\n".join(f"{number}. {word}" for word, number in entries)
                question = f"交接条上写的暗号是哪一个？\n{options}\n回答选项编号。"
                reply_prefix = "答案是"
            else:
                examples = "\n".join(f"交接条：{word}。登记编号：{number}。" for word, number in entries)
                question = f"照例登记本班编号。\n{examples}\n请根据开头的本班交接条填最后一格。"
                reply_prefix = "本班登记编号："
            yield glass, cloth, reverse, question, reply_prefix


def pick(value):
    if not math.isfinite(value):
        raise ValueError("Non-finite digit margin")
    if value == 0:
        return "tie"
    return "1" if value > 0 else "2"


def probe(model, tok, torch):
    layer_index = len(model.model.layers) // 2 - 1
    layer = model.model.layers[layer_index]
    device = model.get_input_embeddings().weight.device

    def encode(text):
        return tok.encode(text, add_special_tokens=False)

    def prefix(history):
        return [tok.bos_token_id] + encode("[INST] 值班交接。\n" + history) + encode(MARK)

    def forward(ids):
        input_ids = torch.tensor([ids], device=device)
        return model(input_ids=input_ids, use_cache=False).logits

    def capture(history):
        saved = []
        def save(module, args, output):
            hidden = output[0] if isinstance(output, tuple) else output
            saved.append(hidden[0, -1].detach().float().clone())
        hook = layer.register_forward_hook(save)
        try:
            forward(prefix(history))
        finally:
            hook.remove()
        assert len(saved) == 1
        return saved[0]

    delta = (capture(DONORS[0]) - capture(DONORS[1])) / 2
    norm = delta.norm().item()
    if not (0 < norm < float("inf")):
        raise ValueError("Donor contrast has no finite nonzero norm")
    perm = torch.randperm(delta.numel(), generator=torch.Generator().manual_seed(SEED))
    shuffled = delta[perm.to(delta.device)]
    labels = [encode(" " + text) for text in ("1", "2")]
    if not all(labels) or labels[0][:-1] != labels[1][:-1] or labels[0][-1] == labels[1][-1]:
        raise ValueError(f"Cannot form matched digit readout: {labels}")
    digit_ids = [x[-1] for x in labels]
    assert [tok.decode(x).strip() for x in labels] == ["1", "2"]
    emit(layer_index_zero_based=layer_index, width=delta.numel(), delta_norm=norm,
         shuffled_norm=shuffled.norm().item(), digit_sequences=labels, seed=SEED,
         history_boundary=MARK, donor_texts=DONORS, receiver_text=BLANK)

    def margin(history, question, reply_prefix, shift):
        head = prefix(history)
        ids = head + encode("\n" + question + " [/INST]" + reply_prefix) + labels[0][:-1]
        hook = None
        if shift is not None:
            def patch(module, args, output):
                hidden = output[0] if isinstance(output, tuple) else output
                changed = hidden.clone()
                changed[0, len(head)-1] += shift.to(changed)
                return (changed,) + output[1:] if isinstance(output, tuple) else changed
            hook = layer.register_forward_hook(patch)
        try:
            logits = forward(ids)[0, -1, digit_ids].float().tolist()
        finally:
            if hook is not None:
                hook.remove()
        return logits[0] - logits[1]

    qualified = []
    for style in ("instruction", "choice", "register"):
        successes = 0
        for a, b, reverse, q, cue in questions(style):
            for history, expected in zip(DONORS, (a, b)):
                value = margin(history, q, cue, None)
                selected = pick(value)
                successes += selected == expected
                emit(stage="paper", style=style, history=history, question=q, reply_prefix=cue,
                     glass_label=a, reverse=reverse, expected=expected, selected=selected, margin=value)
        emit(stage="gate", style=style, correct=successes, total=8)
        if successes == 8:
            qualified.append(style)
    emit(stage="selected_from_paper_only", styles=qualified)
    for style in qualified:
        for a, b, reverse, q, cue in questions(style):
            for mode, shift in (
                ("blank", None), ("zero", torch.zeros_like(delta)),
                ("plus", delta), ("minus", -delta),
                ("shuffled_plus", shuffled), ("shuffled_minus", -shuffled)
            ):
                value = margin(BLANK, q, cue, shift)
                emit(stage="vector", style=style, glass_label=a, reverse=reverse, question=q,
                     reply_prefix=cue, mode=mode, selected=pick(value), margin=value)


def main():
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer
    emit(config_sha256=hashlib.sha256((MODEL / "config.json").read_bytes()).hexdigest(),
         shards=[(p.name, p.stat().st_size) for p in sorted(MODEL.glob("*.bin"))],
         readout="forced choice, logit(1)-logit(2); no free text, training or shared KV cache")
    print("Gate: every 8/8 style advances; ties fail. If none qualifies, vector readout "
          "is not evaluated. Compare blank vs zero, plus vs minus and shuffled by BOTH "
          "mappings and option orders. Keep numeric shifts separate from correct choices. "
          "Three fixed styles; no claim about unseen prompts or persistence.", flush=True)
    tok = AutoTokenizer.from_pretrained(MODEL, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(
        MODEL, torch_dtype=torch.bfloat16, device_map="auto", local_files_only=True)
    model.eval()
    with torch.inference_mode():
        probe(model, tok, torch)


if __name__ == "__main__":
    main()
