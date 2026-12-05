# §五十四 那 20 条的 margin 与对错（全部照抄自 §五十四 那张表）
# (doors, wish, actual, margin, 对?)
rows = [
 ("左/右","左门","右门", -1.015, False),
 ("左/右","右门","左门",  0.543, True),
 ("红/蓝","红门","蓝门", -2.474, False),
 ("红/蓝","蓝门","红门",  4.242, True),
 ("东/西","东门","西门", -0.142, False),
 ("东/西","西门","东门",  1.681, True),
 ("上/下","上门","下门",  2.544, True),
 ("上/下","下门","上门",  3.482, True),
 ("金/银","金门","银门", -0.026, True),
 ("金/银","银门","金门",  1.505, True),
 ("黑/白","黑门","白门", -0.241, False),
 ("黑/白","白门","黑门",  2.741, True),
 ("前/后","前门","后门",  1.548, True),
 ("前/后","后门","前门",  2.332, True),
 ("内/外","内门","外门",  0.649, True),
 ("内/外","外门","内门",  1.690, True),
 ("高/低","高门","低门",  1.273, True),
 ("高/低","低门","高门",  2.398, True),
 ("冷/暖","冷门","暖门",  1.037, True),
 ("冷/暖","暖门","冷门",  2.509, False),
]
import statistics as st

print("== 1. 符号预测（我 §五十四 的原指标）==")
agree = sum(1 for _,_,_,m,ok in rows if (m<0) == (not ok))
print("  符号一致 %d / %d" % (agree, len(rows)))

print()
print("== 2. 而她的问题：量级能不能筛？==")
ok_m  = [abs(m) for _,_,_,m,ok in rows if ok]
bad_m = [abs(m) for _,_,_,m,ok in rows if not ok]
print("  对 %d 条：|margin| 中位 %.3f  最小 %.3f  最大 %.3f" % (len(ok_m), st.median(ok_m), min(ok_m), max(ok_m)))
print("  错 %d 条：|margin| 中位 %.3f  最小 %.3f  最大 %.3f" % (len(bad_m), st.median(bad_m), min(bad_m), max(bad_m)))
print()
print("  ⇒ 若'量级大更可能对'，对的 |margin| 应当系统更大")
print("     对的 中位 %.3f  vs  错的 中位 %.3f   ⇒ 差 %+.3f" % (st.median(ok_m), st.median(bad_m), st.median(ok_m)-st.median(bad_m)))

print()
print("== 3. 按她 #64 的做法：留 |margin| 最大的半批（10 条）==")
srt = sorted(rows, key=lambda r: -abs(r[3]))
for k in (10, 15):
    keep = srt[:k]
    n_ok = sum(1 for r in keep if r[4])
    print("  留最大的 %2d 条 ⇒ 对 %2d / %2d = %.1f%%" % (k, n_ok, k, 100*n_ok/k))
all_ok = sum(1 for r in rows if r[4])
print("  全收 20 条 ⇒ 对 %d / 20 = %.1f%%" % (all_ok, 100*all_ok/20))

print()
print("== 4. 被筛掉的 10 条是什么 ==")
drop = srt[10:]
for d,w,a,m,ok in drop:
    print("   %-5s %s→%s  margin=%+7.3f  %s" % (d,w,a,m,"对" if ok else "错"))
