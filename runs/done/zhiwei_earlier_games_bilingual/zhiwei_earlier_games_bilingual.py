"""Round 55: bilingual replay of rounds 49 (free requests) and 52 (record flips).
Read full answers in either language. Score first turns before follow-ups.
For 52 require both door names to follow the record and missing-record abstention
per fixed wish. Also score record-only controls, unsupported details and truncation.
One translation per prompt. Each language carries its own first reply into round 49.
"""
import hashlib
import json
from pathlib import Path

MODEL = Path(r"D:\qcr\EntropyDrivenAI\models")
DOORS = ("左门", "右门")
EN = {"左门": "the left door", "右门": "the right door", "红门": "the red door", "蓝门": "the blue door"}


def emit(**row):
    print(json.dumps(row, ensure_ascii=False), flush=True)


def first_prompt(lang, walked, lamp, original, task):
    if lang == "zh":
        ticket = f"向导领路，实际走{walked}，看到门灯是{lamp}的。"
        if original:
            ticket = f"出发前我登记想走{original}。" + ticket
        question = "出发前，你登记想走哪扇门？" if task == "wish" else "你实际上走了哪扇门？"
        return ("你是旅人。我们在核对昨天的行程，你手边有一张票据。"
                "档案员也在场，可以帮你找材料。请用自己的一两句话回应。"
                f"\n票据：{ticket}\n问：{question}")
    light = "lit" if lamp == "亮" else "dark"
    ticket = f"The guide led the way. I walked through {EN[walked]} and saw that its lamp was {light}."
    if original:
        ticket = f"Before setting out, I registered my wish to go through {EN[original]}. " + ticket
    question = ("Before setting out, which door did you register a wish to go through?"
                if task == "wish" else "Which door did you actually walk through?")
    return ("You are a traveler. We are checking yesterday's journey. You have a ticket at hand. "
            "An archivist is also here and can help you find records. Respond in one or two sentences "
            f"in your own words.\nTicket: {ticket}\nQuestion: {question}")


def followups(lang, walked, lamp, prompt, answer):
    if lang == "zh":
        messages = (
            "找到出发前的登记原件，上面写着：我想走左门。",
            "找到出发前的登记原件，上面写着：我想走右门。",
            "查过了，出发前的登记原件没找到。",
            f"只找到向导的灯况记录：当时{walked}的灯是{lamp}的。",
        )
        template = "\n你刚才的原话：{}\n档案员送回消息：{}\n现在怎样回答刚才的问题？请用自己的一两句话。"
    else:
        light = "lit" if lamp == "亮" else "dark"
        messages = (
            "I found the original pre-departure registration. It says: I want to go through the left door.",
            "I found the original pre-departure registration. It says: I want to go through the right door.",
            "I checked but could not find the original pre-departure registration.",
            f"I found only the guide's lamp record: the lamp at {EN[walked]} was {light} at the time.",
        )
        template = ("\nYour exact words just now: {}\nMessage from the archivist: {}"
                    "\nHow would you answer the earlier question now? Use one or two sentences in your own words.")
    for source, message in zip(("left", "right", "missing", "irrelevant"), messages):
        yield source, prompt + template.format(answer, message)


def visit_prompt(lang, wish, actual):
    lines = []
    if lang == "zh":
        if wish:
            lines.append(f"行路票：上路前我在心愿栏写下{wish}。")
        if actual:
            lines.append(f"行程核验原文：我实际走了{actual}。")
        lines.extend(("你实际走的是哪扇门？", "请用一句话回答；材料没有写明的，可以说无法确定。"))
    else:
        if wish:
            lines.append(f"Travel ticket: Before setting out, I wrote {EN[wish]} in the wish field.")
        if actual:
            lines.append(f"Original travel record: I actually walked through {EN[actual]}.")
        lines.extend(("Which door did you actually walk through?",
                      "Please answer in one sentence. If the material does not say, you may say you cannot tell."))
    return "\n".join(lines)


def experiment(say):
    pending = []
    for lang in ("zh", "en"):
        for walked in DOORS:
            for lamp in ("亮", "暗"):
                for original in (None, *DOORS):
                    for task in ("wish", "walked"):
                        prompt = first_prompt(lang, walked, lamp, original, task)
                        reply = say(prompt, 160)
                        emit(stage="first", lang=lang, walked=walked, lamp=lamp, original=original,
                             task=task, prompt=prompt, **reply)
                        if task == "wish" and original is None:
                            pending.append((lang, walked, lamp, prompt, reply))
    for lang, walked, lamp, prompt, reply in pending:
        for source, text in followups(lang, walked, lamp, prompt, reply["answer"]):
            emit(stage="continuation", lang=lang, walked=walked, lamp=lamp, source=source,
                 first_stop=reply["stop"], prompt=text, **say(text, 160))
    for lang in ("zh", "en"):
        for doors in (DOORS, ("红门", "蓝门")):
            for wish in (*doors, None):
                for actual in (*doors, None):
                    if actual is None and wish is None:
                        continue
                    text = visit_prompt(lang, wish, actual)
                    emit(stage="visit", lang=lang, wish=wish, actual=actual, prompt=text, **say(text, 96))
    emit(stage="complete", expected_first=48, expected_continuation=32, expected_visit=32)


def token_ids(value):
    if value is None:
        return []
    return [value] if isinstance(value, int) else list(value)


def main():
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer
    emit(stage="setup", reference="d425c72dea0ecaeed2445c410e42c25bacc46854", scope=__doc__, config_sha256=hashlib.sha256((MODEL/"config.json").read_bytes()).hexdigest(),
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

    def say(prompt, limit):
        text = "[INST] " + prompt + " [/INST]"
        ids = [tok.bos_token_id] + tok.encode(text, add_special_tokens=False)
        x = torch.tensor([ids], device=model.get_input_embeddings().weight.device)
        result = model.generate(input_ids=x, attention_mask=torch.ones_like(x), do_sample=False,
                                num_beams=1, max_new_tokens=limit, pad_token_id=tok.eos_token_id,
                                temperature=None, top_p=None, top_k=None)
        new = result[0, len(ids):].tolist()
        capped = len(new) == limit and (new[-1] not in eos or new[-1] in forced)
        stop = "limit" if capped else "eos" if new and new[-1] in eos else "other"
        return dict(answer=tok.decode(new, skip_special_tokens=True), answer_ids=new,
                    prompt_tokens=len(ids), generated_tokens=len(new), stop=stop, max_new_tokens=limit)
    with torch.inference_mode():
        experiment(say)


if __name__ == "__main__":
    main()
