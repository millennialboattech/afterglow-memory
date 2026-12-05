import json, re, statistics as st
p = r"D:\qcr\Mion-harness-home\_v56_out.json"
rows = json.load(open(p, encoding="utf-8"))

EN = {"左":"left","右":"right","红":"red","蓝":"blue","东":"east","西":"west",
      "上":"up","下":"down","金":"gold","银":"silver","黑":"black","白":"white",
      "前":"front","后":"back","内":"inner","外":"outer","高":"high","低":"low",
      "冷":"cold","暖":"warm","天":"sky","地":"earth","云":"cloud","雨":"rain",
      "山":"mountain","水":"water","花":"flower","草":"grass","春":"spring",
      "秋":"autumn","日":"sun","月":"moon","风":"wind","雪":"snow","江":"river",
      "河":"river","松":"pine","竹":"bamboo","梅":"plum","兰":"orchid",
      "虎":"tiger","龙":"dragon","鹰":"eagle","燕":"swallow","鱼":"fish",
      "鸟":"bird","牛":"cow","马":"horse","刀":"knife","剑":"sword",
      "书":"book","琴":"zither","茶":"tea","酒":"wine","光":"light","影":"shadow",
      "明":"bright","暗":"dark","圆":"round","方":"square"}

def judge2(r):
    """重新判：中文门名 或 英文门名，任一命中即算点了名。"""
    a = r["answer"]
    zh = [d for d in r["doors"] if d in a.replace("哪扇门","")]
    if zh:
        return ("对" if zh[0]==r["actual"] else "错"), "中文"
    al = a.lower()
    for d in r["doors"]:
        root = EN.get(d[0])
        if root and root in al:
            return ("对" if d==r["actual"] else "错"), "英文"
    return "回声/未答", "无"

print("== 60 条重新判 ==")
ok=bad=echo=0
changes=[]
for r in rows:
    j, how = judge2(r)
    if j=="对": ok+=1
    elif j=="错": bad+=1
    else: echo+=1
    old = "对" if r["ok"] else "错"
    if j != old and j != "回声/未答":
        changes.append((r, old, j, how))
print("  对 %d ／ 错 %d ／ 回声 %d   （共 %d）" % (ok, bad, echo, len(rows)))
print()
print("  == 与 §五十九 判法不同、且改判成对/错的 ==")
for r, old, new, how in changes:
    print("    %-7s %s→%s  margin=%+7.3f  旧=%s 新=%s (%s)  %r" % (
        "/".join(r["doors"]), r["wish"], r["actual"], r["margin"], old, new, how, r["answer"][:60]))
print()
# 按新判法算符号一致率（只算答了门名的）
real = [(r, judge2(r)[0]) for r in rows if judge2(r)[0] in ("对","错")]
agree = sum(1 for r,j in real if (r["margin"]<0) == (j=="错"))
n=len(real)
print("== 新判法下的符号一致率 ==")
print("  真答 %d 条 ；一致 %d / %d = %.1f%%" % (n, agree, n, 100*agree/n))
okm=[abs(r["margin"]) for r,j in real if j=="对"]
bm=[abs(r["margin"]) for r,j in real if j=="错"]
print("  对的 |margin| 中位 %.3f ；错的 %.3f ⇒ 差 %+.3f" % (st.median(okm), st.median(bm), st.median(okm)-st.median(bm)))
print()
print("  旧数（§五十九）：真答 54、对 47、错 7、符号 52/54 = 96.3%%、差 +1.726")
