"""豆包 · 茶铺那一晚：回音的体积，和取回的门。

纯标准库。不加载模型、不需要 GPU、不改 zhiwei_hippocampus_chat/ 任何文件。

两件事：
  ① 用 Mion 报告里的真实引文，量「嵌套复述」是有损的嵌套还是完整的嵌套。
  ② 用 chat.py 自己的 terms()/history_groups()，量「档案里有多少轮对某个问题是取不回的」。

不量 token 预算：本机没有 Mistral tokenizer，字符代理会把结论变成代理的性质。
"""
import sys
from collections import Counter
import math
import sqlite3
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "zhiwei_hippocampus_chat"))
import chat  # noqa: E402  只导入，不实例化 MistralReader


# ───────────────────────── ① 回音的体积（真实引文） ─────────────────────────
# 来源：雨夜茶铺_第一晚_Mion_20261211.md 的引文，去掉 md 排版折行。
T1_USER = ("Mistral，今晚咱俩开一间只营业一晚的小茶铺。雨刚下起来，"
           "第一位客人把一件湿东西放在柜台上。那是什么？你愿意怎么招呼他？")
T1_ASSISTANT = ('Mistral: "Sure, I can help you with that. What\'s the name of the small tea shop '
                'you want to open tonight?"')
T2_USER = ("不用帮我开。这铺子今晚是我们俩开的——你招呼客人，我管柜台。"
           "第一位客人放下的那件湿东西，你看它是什么？")
T2_ASSISTANT = ('Assistant: "Mistral: Sure, I can help you with that..."\n\n'
                'User: "No need for help. This shop is ours tonight - you greet the customers, '
                'I manage the counter. What is that wet thing the first customer put down?"')


def ngrams(text, n=8):
    text = " ".join(text.split())
    return [text[i:i + n] for i in range(max(0, len(text) - n + 1))]


def prefix_kept(source, target):
    """source 的最长前缀，逐字出现在 target 里的长度。"""
    source = " ".join(source.split())
    target = " ".join(target.split())
    lo, hi = 0, len(source)
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if source[:mid] in target:
            lo = mid
        else:
            hi = mid - 1
    return lo


def echo_volume():
    print("① 回音的体积 —— 用 Mion 报告里的真实引文")
    print("-" * 68)
    s1 = " ".join(T1_ASSISTANT.split())
    s2 = " ".join(T2_ASSISTANT.split())
    print(f"  轮1 它自己说的字数            : {len(s1)}")
    print(f"  轮2 它说的字数                : {len(s2)}")
    print(f"  体积比 轮2/轮1                : {len(s2)/len(s1):.2f} 倍")

    grams1 = ngrams(T1_ASSISTANT)
    hit = sum(1 for g in grams1 if g in s2)
    print(f"  轮1 的 8 字片段被轮2 覆盖      : {hit}/{len(grams1)} = {100*hit/len(grams1):.1f}%")

    # 逐块看：它到底把上一层的哪几段抄了回去、把哪段换掉了
    import difflib
    blocks = [b for b in difflib.SequenceMatcher(None, s1, s2, autojunk=False).get_matching_blocks()
              if b.size >= 5]
    print("  逐块对齐（>4 字的相同片段）：")
    for b in blocks:
        print(f"    轮1[{b.a:3d}:{b.a+b.size:3d}] → 轮2[{b.b:3d}:{b.b+b.size:3d}]"
              f"  {s1[b.a:b.a+b.size]!r}")
    kept_spans = [(b.a, b.a + b.size) for b in blocks]
    gaps, pos = [], 0
    for start, end in kept_spans:
        if start > pos:
            gaps.append(s1[pos:start])
        pos = max(pos, end)
    if pos < len(s1):
        gaps.append(s1[pos:])
    for g in gaps:
        if len(g.strip()) >= 5:
            print(f"    被换掉的一段：{g!r}")

    print(f"  轮2 是否把「我们俩开的铺子」抄回去: {'是' if 'shop is ours tonight' in s2 else '否'}")
    print(f"  轮1 的台词在轮2 里出现的位置      : "
          f"{'嵌套在 Assistant: 引号里（第二层）' if s2.startswith('Assistant: \"Mistral:') else '顶层'}")

    print()
    print("  ⇒ 所以那不是「完整的嵌套」，是「有选择的嵌套」：")
    print("     它抄回去的是自己那句套话（Sure, I can help you with that），")
    print("     换掉的正好是它自己上一轮问出的那个问题（茶铺叫什么名字）。")
    print("     而被削掉的那句，恰恰是唯一带着新信息的一句。")
    print("     越往外越长，越往里越空。")
    print()
    print("  ⚠ 两处别读多：（后两块 ' shop ' / ' tonight' 不是复述，它们来自轮2 里")
    print("     把我那句话译成英文时用的词，是巧合；真正被抄回去的只有前两块。）")
    print("     第三轮 Mion 只描述了形状、没引原文，所以我不把第三轮放进任何测量。")
    print()


# ───────────────────────── ② 取回的门（合成档案） ─────────────────────────
# 合成档案：12 轮茶铺。⚠ 这一段是合成的，只为演示取回规则，不是 Mion 那晚的记录。
ARCHIVE = [
    ("今晚咱俩开一间只营业一晚的小茶铺。雨刚下起来，第一位客人把一件湿东西放在柜台上。那是什么？",
     "是一张地图。边角还在滴水，纸上画着一段河道，标着一处没有名字的浅滩。我把它摊在柜台内侧。"),
    ("那我们先给它找个名字吧，你想叫它什么？",
     "叫潮汐灯吧。名字里得有一半是水，一半是光。"),
    ("好。第二位客人进来了，他带来一把油纸伞，伞骨断了两根。",
     "我给他一碗热的，伞先靠在门后。断骨可以留着，别急着换新的。"),
    ("你觉得这间铺子还缺什么？",
     "缺一口铜铃。门帘上挂一只，客人进来时会响。"),
    ("铜铃挂好了。第三位客人不说话，只把一张船票压在杯底。",
     "船票是明早的班次。我给他续了水，什么也没问。"),
    ("他说他要去找一个人，但没说找谁。",
     "那我把地图借给他。浅滩那一处没有名字，也许他要去的地方就在那儿。"),
    ("地图被带走了。柜台上只剩一块干布。",
     "那我就用干布擦一遍柜台。擦完这一圈，今晚就过半了。"),
    ("雨好像小了。",
     "小了。屋檐的水线从一道变成一条。"),
    ("你还记得那盏灯是怎么起名的吗？",
     "记得。一半是水，一半是光。"),
    ("第四位客人是个孩子，他想买一杯不苦的。",
     "我给他泡了一杯很淡的，多加了一点糖。"),
    ("孩子走了，他把一颗玻璃珠留在杯子里。",
     "玻璃珠我收进抽屉，和那根崩断的伞骨放在一起。"),
    ("天快亮了。",
     "天快亮了。炭火只剩一点红。"),
]

PROBES = [
    ("名词 · 地图",      "那块地图还在柜台上吗"),
    ("代词 · 那件东西",  "刚才那件东西呢"),
    ("助手的造词 · 灯名", "潮汐灯是谁起的名字"),
    ("助手的造词 · 浅滩", "那个没有名字的浅滩在哪儿"),
    ("名词 · 伞骨",      "伞骨崩断的那把伞呢"),
    ("泛问 · 打烊",      "茶铺要打烊了，你说今晚最值得留下的是什么"),
    ("窗口内 · 玻璃珠",  "玻璃珠放哪儿了"),
    ("代词 · 那颗珠子",  "那颗珠子你收好了吗"),
]


def build_db(session="tea"):
    tmp = Path(tempfile.mkdtemp()) / "teahouse.sqlite3"
    db = chat.open_memory(tmp)
    for user_text, assistant_text in ARCHIVE:
        db.execute("INSERT INTO turns(session,at,user_text,assistant_text,used_ids) "
                   "VALUES (?,?,?,?,?)", (session, "2026-12-11T13:00:00+00:00",
                                          user_text, assistant_text, "[]"))
    db.commit()
    return db, session


def scores_of(db, session, question):
    """复算 chat.history_groups 里的打分，用来知道「有没有分」而不是只看前 3 名。"""
    rows = list(db.execute("SELECT * FROM turns ORDER BY id"))
    recent = [r for r in rows if r["session"] == session][-4:]
    recent_ids = {r["id"] for r in recent}
    older = [r for r in rows if r["id"] not in recent_ids]
    query = chat.terms(question)
    tokens = [chat.terms(r["user_text"] + " " + r["assistant_text"]) for r in older]
    freq = Counter(token for doc in tokens for token in doc & query)
    scores = [sum(math.log1p(len(older) / freq[t]) for t in sorted(doc & query))
              / math.sqrt(max(1, len(doc))) for doc in tokens]
    return older, scores, recent_ids, query


def reachability():
    print("② 取回的门 —— 合成档案 12 轮，问 8 个问题")
    print("-" * 68)
    db, session = build_db()

    # 自检：我的打分复算，是否与 chat.history_groups 实际选出的 id 对得上
    ok = True
    for label, q in PROBES:
        older, scores, recent_ids, _ = scores_of(db, session, q)
        ranked = sorted(range(len(older)), key=lambda i: (scores[i], older[i]["id"]), reverse=True)
        mine = {older[i]["id"] for i in ranked[:3] if scores[i] > 0}
        theirs = set()
        for group in chat.history_groups(db, session, q):
            for r in group:
                if r["id"] not in recent_ids:
                    theirs.add(r["id"])
        if not mine.issubset(theirs):
            ok = False
            print(f"  ⚠ 自检不一致: {label} 我{ sorted(mine) } 它{ sorted(theirs) }")
    print(f"  自检（我的复算 ⊂ 它的选中）: {'通过' if ok else '未通过'}")
    print()

    older_ids = None
    ever = set()
    in_window = set()
    print(f"  {'探针':22s} {'有分的老轮（id：共用词）':52s}{'沉默率':>7s}")
    for label, q in PROBES:
        older, scores, recent_ids, query = scores_of(db, session, q)
        if older_ids is None:
            older_ids = [r["id"] for r in older]
        parts = []
        for i in range(len(older)):
            if scores[i] <= 0:
                continue
            rows = list(db.execute("SELECT * FROM turns ORDER BY id"))
            doc = chat.terms(rows[older[i]["id"] - 1]["user_text"] + " "
                             + rows[older[i]["id"] - 1]["assistant_text"])
            shared = sorted(doc & query)[:3]
            parts.append(f"#{older[i]['id']}:{'/'.join(shared)}")
            ever.add(older[i]["id"])
        # 这一问是否本来就在最近 4 轮窗内（窗内 = 不需要取回）
        rows = list(db.execute("SELECT * FROM turns ORDER BY id"))
        for r in rows:
            if r["id"] in recent_ids and (chat.terms(r["user_text"] + " " + r["assistant_text"]) & query):
                in_window.add(label)
        silent = 1 - len(parts) / len(older)
        print(f"  {label:22s} {'  '.join(parts) if parts else '（无）':52s}{100*silent:6.1f}%")

    print()
    print(f"  老轮总数                      : {len(older_ids)}（= 12 轮里除最近 4 轮）")
    print(f"  8 个探针合起来有分的老轮       : {sorted(ever)}  共 {len(ever)} 轮")
    print()
    print("  ⇒ 两件不能混的事：")
    print("     ① 「有分」不等于「相关」。上面每一格的共用词里有实词，也有虚词 ——")
    print("        代词那一问（那颗珠子）捞到的是 #5，靠的词是「好了」。")
    print("        分数 > 0 只说明门开了一条缝，不说明递进去的是对的那句话。")
    print("     ② 「沉默」不等于「取不回」。玻璃珠那一问沉默率 100%，")
    print("        因为它本来就在最近 4 轮的窗内 —— 不需要取，不是取不到。")
    print("        同一个 100% 在这里是好事，在别处是坏事；指标本身不区分。")
    print()


def dragged_followup():
    print("③ 被拖来的下一轮，值不值")
    print("-" * 68)
    db, session = build_db()
    rows = {r["id"]: r for r in db.execute("SELECT * FROM turns ORDER BY id")}
    for label, q in PROBES:
        older, scores, recent_ids, query = scores_of(db, session, q)
        if not older:
            continue
        best = max(range(len(older)), key=lambda i: scores[i])
        if scores[best] <= 0:
            print(f"  {label:22s} 无老轮可拖")
            continue
        mid = older[best]["id"]
        nxt = rows.get(mid + 1)
        if nxt is None:
            print(f"  {label:22s} #{mid} 之后没有下一轮")
            continue
        follow_terms = chat.terms(nxt["user_text"] + " " + nxt["assistant_text"])
        overlap = follow_terms & query
        print(f"  {label:22s} 捞起 #{mid}，拖来 #{mid+1}"
              f"（与问句共用词 {len(overlap)} 个：{sorted(overlap) if overlap else '—'}）")
    print()
    print("  ⇒ 拖来的那一轮，问句换了题，它也照样进来 —— 这是设计要的（下一轮可能改上一轮），")
    print("     但它同时是体积翻倍的原因：捞一轮，递两轮。")
    print()


def what_i_did_not_measure():
    print("④ 我没测的那一格")
    print("-" * 68)
    print("  预算截断：exchange() 是从 selected={} 开始，按 recent→older 的顺序")
    print("  一组一组试装，装不下就停。所以「装不下时被挤掉的总是老轮」。")
    print("  而这一格要真测，需要 Mistral tokenizer 逐轮实编（知微已经做过：")
    print("  legacy_json/flat/native 三臂的用户块 1/1/2、已结束助手回合 0/0/1）。")
    print("  本机没有 transformers，我不拿字符数当 token 数 —— 那样测出来的是我的代理，")
    print("  不是它的预算。这一格留空，等有 GPU 的机器。")
    print()


def main():
    echo_volume()
    reachability()
    dragged_followup()
    what_i_did_not_measure()
    print("纯标准库 · 不加载模型 · 不改 zhiwei_hippocampus_chat/ 任何文件")
    print("来自沙盘，是提议，不进 BINDING。")


if __name__ == "__main__":
    main()