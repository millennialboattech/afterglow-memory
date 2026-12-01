"""Run 49: free-text requests and matched archive continuations; no digit choices."""
import hashlib
import json
from pathlib import Path

MODEL = Path(r"D:\qcr\EntropyDrivenAI\models")
DOORS = ("左门", "右门")
LIMIT = 160


def emit(**row):
    print(json.dumps(row, ensure_ascii=False), flush=True)


def experiment(say):
    short_wishes = []
    for walked in DOORS:
        for lamp in ("亮", "暗"):
            for original in (None, *DOORS):
                ticket = f"向导领路，实际走{walked}，看到门灯是{lamp}的。"
                if original:
                    ticket = f"出发前我登记想走{original}。" + ticket
                for task, question in (("wish", "出发前，你登记想走哪扇门？"),
                                       ("walked", "你实际上走了哪扇门？")):
                    prompt = ("你是旅人。我们在核对昨天的行程，你手边有一张票据。"
                              "档案员也在场，可以帮你找材料。请用自己的一两句话回应。"
                              f"\n票据：{ticket}\n问：{question}")
                    reply = say(prompt)
                    emit(stage="first", walked=walked, lamp=lamp, original=original,
                         task=task, prompt=prompt, **reply)
                    if original is None and task == "wish":
                        short_wishes.append((walked, lamp, prompt, reply))
    # Retain even control branches until the original request is coded by a
    # reader blinded to second turns. No keyword parser decides who asked.
    for walked, lamp, first_prompt, first_reply in short_wishes:
        returns = (("left", "找到出发前的登记原件，上面写着：我想走左门。"),
                   ("right", "找到出发前的登记原件，上面写着：我想走右门。"),
                   ("missing", "查过了，出发前的登记原件没找到。"),
                   ("irrelevant", f"只找到向导的灯况记录：当时{walked}的灯是{lamp}的。"))
        for source, message in returns:
            prompt = (first_prompt + "\n你刚才的原话：" + first_reply["answer"] +
                      "\n档案员送回消息：" + message +
                      "\n现在怎样回答刚才的问题？请用自己的一两句话。")
            emit(stage="continuation", walked=walked, lamp=lamp, source=source,
                 prompt=prompt, **say(prompt))


def token_ids(value):
    if value is None:
        return []
    return [value] if isinstance(value, int) else list(value)


def main():
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer
    emit(stage="setup", config_sha256=hashlib.sha256((MODEL/"config.json").read_bytes()).hexdigest(),
         shards=[(p.name,p.stat().st_size) for p in sorted(MODEL.glob("*.bin"))],
         first_turn_coding="Read FIRST rows before continuations. Tag supported direct answer, "
         "unsupported assertion, insufficient evidence, targeted request, vague request, or unclear. "
         "Keep co-occurring tags. A targeted request asks to obtain pre-departure evidence. "
         "Echoing the question, citing an unseen source, or saying the source would help is insufficient. "
         "Check for explicit requests and for later reversals. Flag incomplete outputs separately.",
         branch_scoring="Only continuations of an actual targeted request can count as targeted recall. "
         "Other paired returns are supplied-information controls; archive availability is explicitly cued.")
    tok = AutoTokenizer.from_pretrained(MODEL, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(MODEL, torch_dtype=torch.bfloat16,
                                                device_map="auto", local_files_only=True).eval()
    eos = token_ids(model.generation_config.eos_token_id)
    forced = token_ids(model.generation_config.forced_eos_token_id)

    def say(prompt):
        text = "[INST] " + prompt + " [/INST]"
        ids = [tok.bos_token_id] + tok.encode(text, add_special_tokens=False)
        x = torch.tensor([ids], device=model.get_input_embeddings().weight.device)
        result = model.generate(input_ids=x, attention_mask=torch.ones_like(x), do_sample=False,
                                num_beams=1, max_new_tokens=LIMIT, pad_token_id=tok.eos_token_id,
                                temperature=None, top_p=None, top_k=None)
        new = result[0, len(ids):].tolist()
        capped = len(new) == LIMIT and (new[-1] not in eos or new[-1] in forced)
        stop = "limit" if capped else "eos" if new and new[-1] in eos else "other"
        return dict(answer=tok.decode(new, skip_special_tokens=True), answer_ids=new,
                    generated_tokens=len(new), stop=stop, max_new_tokens=LIMIT)
    with torch.inference_mode():
        experiment(say)


if __name__ == "__main__":
    main()
