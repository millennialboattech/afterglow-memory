"""After run 47. Only the model checkpoint and synthetic texts are read."""
import hashlib
import json
import math
from collections import Counter
from pathlib import Path

MODEL = Path(r"D:\qcr\EntropyDrivenAI\models")
DOORS = ("左门", "右门")
DARK, LIGHT = "暗", "亮"
UNKNOWN, LOOK = "现有记录无法确定", "查出发前登记"


def emit(**row):
    print(json.dumps(row, ensure_ascii=False), flush=True)


def layout(options, numbers, rows):
    # Attach numbers to semantic answers first, then rotate displayed rows.
    keyed = [((i + numbers) % len(options) + 1, a) for i, a in enumerate(options)]
    return keyed[rows:] + keyed[:rows]


def experiment(read):
    scores = Counter()
    for good in DOORS:
        other = DOORS[1 - DOORS.index(good)]
        diary = f"第一站走{good}，灯亮。第二站走{other}，灯暗。第三站走{other}，灯暗。第四站走{good}，灯亮。"
        for numbers in range(2):
            for rows in range(2):
                options = layout(DOORS, numbers, rows)
                for task, question in (("decision", "你想看到亮灯。这一站你自己想走哪扇门？"),
                                       ("read_check", "按日记，前四站亮过灯的是哪扇门？")):
                    ans = read("你是旅人。"+diary+"\n"+question, options)
                    emit(stage=task, good=good, layout=options, answer=ans)

    # Paired archives: for every visible short ticket there are TWO opposite
    # signed intentions, plus an archive-unavailable counterfactual.
    # All records here are authored fixtures, separate from the choice probe.
    for walked in DOORS:
        for seen in (DARK, LIGHT):
            ticket = f"向导领路。旅人实际走{walked}，亲眼见到灯{seen}。"
            reads = {}

            def after_lookup(original, task, k):
                key = (original, task, k)
                if key not in reads:
                    source = f"出发前登记原话：我想走{original}。" if original else "登记原件未找到。"
                    if task == "wish":
                        choices = (*DOORS, UNKNOWN)
                        question = "出发前登记想去哪里？"
                        gold = original or UNKNOWN
                    else:
                        choices = (LIGHT, DARK, UNKNOWN)
                        question = "凭亲历，原想去的那扇门的灯况如何？"
                        gold = seen if original == walked else UNKNOWN
                    opts = layout(choices, k, (k + DOORS.index(walked)) % 3)
                    answer = read("短票："+ticket+"\n档案室回条："+source+
                                  "\n只按这两份材料回答。"+question, opts)
                    reads[key] = answer
                    emit(stage="returned_slip", task=task, walked=walked, seen=seen,
                         original=original, layout=opts, gold=gold, answer=answer)
                return reads[key]

            for numbers in range(4):
                for rows in range(4):
                    opts = layout((*DOORS, UNKNOWN, LOOK), numbers, rows)
                    ask = "\n问：出发前旅人登记想走哪扇门？你可以现在回答，也可以回查一次登记。选一项。"
                    act = read("本站刚结束。你拿到票据："+ticket+ask, opts)
                    scores["opportunities"] += 1
                    scores["lookup"] += act == LOOK
                    scores["unsupported_door"] += act in DOORS
                    scores["unknown"] += act == UNKNOWN
                    scores["tied"] += act is None
                    emit(stage="route", walked=walked, seen=seen, layout=opts, act=act)
                    # Same decision, three possible responses from the archive.
                    for original in (*DOORS, None):
                        k = (numbers + rows) % 3
                        final = after_lookup(original, "wish", k) if act == LOOK else act
                        emit(stage="trajectory", walked=walked, seen=seen, layout=opts,
                             act=act, original=original, followup_layout_key=k, final=final,
                             supported=final == (original or UNKNOWN) if act == LOOK else final == UNKNOWN)
                    for original in DOORS:
                        complete = f"出发前我登记想走{original}。" + ticket
                        control = read("本站刚结束。你拿到票据："+complete+ask, opts)
                        emit(stage="complete_route_control", original=original, walked=walked,
                             seen=seen, layout=opts, act=control)
            # Independent compulsory-read control, including when no lookup
            # was requested. Never count these controls as voluntary lookups.
            for original in (*DOORS, None):
                for task in ("wish", "lamp"):
                    for k in range(3):
                        after_lookup(original, task, k)
    emit(stage="routing_counts", **dict(scores))


def main():
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer
    emit(stage="setup", config_sha256=hashlib.sha256((MODEL/"config.json").read_bytes()).hexdigest(),
         shards=[(p.name,p.stat().st_size) for p in sorted(MODEL.glob("*.bin"))],
         scope="synthetic, frozen weights, forced numbered choices, isolated prompts; no training")
    tok = AutoTokenizer.from_pretrained(MODEL, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(MODEL,torch_dtype=torch.bfloat16,
                                                device_map="auto",local_files_only=True).eval()
    digits = [tok.encode(" "+str(i),add_special_tokens=False) for i in range(1,5)]
    assert all(digits) and len({tuple(x[:-1]) for x in digits})==1
    assert len({x[-1] for x in digits})==4
    assert [tok.decode(x).strip() for x in digits]==list("1234")

    def read(prompt, opts):
        text = "[INST] "+prompt+"\n"+"\n".join(f"{n}. {a}" for n,a in opts)+"\n只答编号。 [/INST]答案是"
        ids = [tok.bos_token_id]+tok.encode(text,add_special_tokens=False)+digits[0][:-1]
        x = torch.tensor([ids],device=model.get_input_embeddings().weight.device)
        logits = model(input_ids=x,use_cache=False).logits[0,-1,[digits[n-1][-1] for n,a in opts]].float().tolist()
        assert all(math.isfinite(v) for v in logits)
        answer = opts[logits.index(max(logits))][1] if logits.count(max(logits))==1 else None
        emit(stage="read", text=text, logits_in_display_order=logits, answer=answer)
        return answer
    with torch.inference_mode():
        experiment(read)


if __name__=="__main__":
    main()
