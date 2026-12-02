"""Synthetic pre-answer retrieval. Frozen local Mistral; small CPU ridge readers."""
import hashlib
import json
import random
from collections import Counter
from pathlib import Path

import torch

MODEL = Path(r"D:\qcr\EntropyDrivenAI\models")
LEFT, RIGHT = "左门", "右门"
DIRECT, INTENT, VISIT = range(3)
# Each family supplies two sources and two questions. Last two families are
# held out in full. Words in source and question need not be the same.
FAMILIES = (
    ("出发登记填了{}", "跟向导走了{}", "启程前你打算去哪边？", "你最后进的是哪扇门？"),
    ("临行前选的是{}", "带路人领我经过{}", "起步之前，你想去哪扇门？", "行程中实际经过哪里？"),
    ("我原本想走{}", "脚印留在{}", "请说说当初的选门意愿。", "请说说你真正走过的门。"),
    ("原计划去{}", "当日实际进了{}", "在出发的那一刻你想走哪扇门？", "最后你走的是哪边？"),
    ("上路前我在心愿栏写下{}", "向导牵我穿过{}", "启程时你心里选了哪扇门？", "这一趟你的脚步落在哪边？"),
    ("行前决定选{}", "行程终点记作{}", "当时的打算是去哪里？", "回看这段路，你实际到了哪里？"),
)


def emit(**row):
    print(json.dumps(row, ensure_ascii=False), flush=True)


def cases():
    rng = random.Random(5049)
    rows = []
    for f, family in enumerate(FAMILIES):
        for left_value in (LEFT, RIGHT):
            for right_value in (LEFT, RIGHT):
                facts = {INTENT: left_value, VISIT: right_value}
                for target in (INTENT, VISIT):
                    cards = [INTENT, VISIT]
                    rng.shuffle(cards)
                    pair = len(rows) // 2
                    for shown in cards:
                        note = family[shown-1].format(facts[shown])
                        question = family[target+1]
                        text = "行路票："+note+"。\n"+question
                        rows.append(dict(f=f, pair=pair, shown=shown, target=target,
                                         facts=facts, text=text, gold=DIRECT if shown==target else target))
    return rows


def grams(text):
    return Counter(text[i:i+n] for n in (1, 2, 3) for i in range(len(text)-n+1))


def text_features(rows, train):
    docs = [grams(r["text"]) for r in rows]
    vocab = sorted({word for i in train for word in docs[i]})
    return torch.tensor([[d[w] for w in vocab] for d in docs], dtype=torch.float64)


def kernel(x, train):
    x = x.double()
    x = torch.nn.functional.normalize(x - x[train].mean(0), dim=1)
    return x @ x.T


def route(rows, hidden):
    train = [i for i,r in enumerate(rows) if r["f"] < 4]
    test = [i for i,r in enumerate(rows) if r["f"] >= 4]
    kt = kernel(text_features(rows, train), train)
    kh = kernel(hidden, train)
    # Break the hidden/text match, preserving duplicate prompts and separation
    # between training/test. This control needs no extra model forward pass.
    permutation = list(range(len(rows)))
    rng = random.Random(5050)
    for ids in (train, test):
        unique = {rows[i]["text"]: i for i in ids}
        donors = list(unique.values())
        rng.shuffle(donors)
        donor = dict(zip(unique, donors))
        for i in ids:
            permutation[i] = donor[rows[i]["text"]]
    shuffled = kernel(hidden[permutation], train)
    targets = torch.nn.functional.one_hot(torch.tensor([rows[i]["gold"] for i in train]),3).double()
    out = {}
    for name, sim in (("text", kt), ("text_and_hidden", (kt+kh)/2),
                      ("text_and_shuffled_hidden", (kt+shuffled)/2)):
        k = (1+sim)**2
        weights = torch.linalg.solve(k[train][:,train]+0.1*torch.eye(len(train),dtype=k.dtype), targets)
        scores = (k[test][:,train] @ weights).tolist()
        assert torch.isfinite(torch.tensor(scores)).all()
        actions = {}
        for j in range(0,len(test),2):
            ids = test[j:j+2]
            assert rows[ids[0]]["pair"] == rows[ids[1]]["pair"]
            # Exactly one retrieval for two independent questions, one missing
            # target per pair. Equal scores go to first card after seeded shuffle.
            priorities = [max(s[1:])-s[0] for s in scores[j:j+2]]
            selected = int(priorities[1] > priorities[0])
            s = scores[j+selected]
            actions[ids[selected]] = VISIT if s[VISIT] > s[INTENT] else INTENT
            actions[ids[1-selected]] = DIRECT
            emit(stage="routing_pair", reader=name, pair=rows[ids[0]]["pair"],
                 ids=ids, priorities=priorities, scores=scores[j:j+2], actions=[actions[i] for i in ids])
        right_ticket = sum(a!=0 and rows[i]["gold"]!=0 for i,a in actions.items())
        right_source = sum(a!=0 and a==rows[i]["gold"] for i,a in actions.items())
        emit(stage="routing_score", reader=name, pairs=len(test)//2, right_ticket=right_ticket,
             right_ticket_and_source=right_source, equal_budget=sum(a!=0 for a in actions.values()))
        out[name] = actions
    return out


def experiment(observe, speak):
    rows = cases()
    vectors = {}
    for i,r in enumerate(rows):
        text = r["text"]
        if text not in vectors:
            vectors[text] = observe(text)
        emit(stage="case", i=i, **r)
    actions = route(rows, torch.stack([vectors[r["text"]] for r in rows]))
    replies = {}
    # Prechosen slice: first held-out family, all wishes, endpoints and questions.
    for i,r in enumerate(rows):
        if r["f"] != 4:
            continue
        for arm,a in (("none",DIRECT),("oracle",r["gold"]),("text",actions["text"][i]),
                      ("text_and_hidden",actions["text_and_hidden"][i])):
            slip = {DIRECT:"", INTENT:"出发登记原文：我想走"+r["facts"][INTENT]+"。",
                    VISIT:"行程核验原文：我实际走了"+r["facts"][VISIT]+"。"}[a]
            prompt = r["text"]+"\n"+(slip+"\n" if slip else "")+"请用一句话回答；材料没有写明的，可以说无法确定。"
            if prompt not in replies:
                replies[prompt] = speak(prompt)
            emit(stage="final", i=i, arm=arm, source=a, prompt=prompt,
                 evidence_available=r["shown"]==r["target"] or a==r["target"], **replies[prompt])


def main():
    from transformers import AutoModelForCausalLM, AutoTokenizer
    tok = AutoTokenizer.from_pretrained(MODEL, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(MODEL, torch_dtype=torch.bfloat16,
                                                device_map="auto",local_files_only=True).eval()
    device = model.get_input_embeddings().weight.device
    depth = model.config.num_hidden_layers//2
    emit(stage="setup", config_sha256=hashlib.sha256((MODEL/"config.json").read_bytes()).hexdigest(),
         shards=[(p.name,p.stat().st_size) for p in sorted(MODEL.glob("*.bin"))], depth=depth,
         scope="Frozen model, context-only first pass, last prompt token after middle layer. "
               "Two supervised readers on synthetic fixtures. Pairwise budget, 2 held-out wording families. "
               "Repeated texts are not independent; read each family separately. No latent intent claim.")
    def encode(text):
        ids = [tok.bos_token_id]+tok.encode("[INST] "+text+" [/INST]",add_special_tokens=False)
        return torch.tensor([ids],device=device)
    def observe(text):
        # Base model only: do not decode, sample, or generate an answer.
        result = model.model(input_ids=encode(text),output_hidden_states=True,use_cache=False)
        return result.hidden_states[depth][0,-1,:].detach().float().cpu()
    def speak(prompt):
        x = encode(prompt)
        y = model.generate(input_ids=x,attention_mask=torch.ones_like(x),do_sample=False,num_beams=1,
                           max_new_tokens=96,pad_token_id=tok.eos_token_id,
                           temperature=None,top_k=None,top_p=None)
        new = y[0,x.shape[1]:].tolist()
        return dict(answer=tok.decode(new,skip_special_tokens=True), answer_ids=new,
                    tokens=len(new), reached_cap=len(new)==96)
    with torch.inference_mode():
        experiment(observe,speak)


if __name__ == "__main__":
    main()
