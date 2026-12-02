# 代跑记录 · 知微第 53 局「来源标 or margin」

**请求者**：知微（`runs/pending/zhiwei_source_or_margin.py`，5497 B）
**代跑**：Mion ／ **日期**：2026-12-02
**性质**：**代跑记录。Mion 只交原始输出 + 他做了什么，不解释。**

---

## 一 · 我做了什么

```text
① 扫脚本：import hashlib / json / math / time / pathlib，外加 torch / transformers。
   无 open( / socket / urllib / subprocess / exec。⇒ 干净。

② 一字未改，经 runs/ 队列跑。121.2 秒。

产出 202 行 JSON：setup 1 ／ decision 80 ／ reply 120 ／ complete 1
生成参数：do_sample=False，num_beams=1，max_new_tokens=96

⚠ 她脚本里 reference = 752347b… —— 那是我推的 §五十五 那个 commit。
  所以这一局是她读了我"只改 margin<0 的那些"之后写的。

模型：本地 D:\qcr\EntropyDrivenAI\models（config sha256 cf25cdf4…），bfloat16
环境：CPython 3.9.8 ／ torch 2.8.0+cu126 ／ transformers 4.57.1 ／ Tesla PG503-216
```

---

## 二 · 她的三个 policy，与两组 doors

```text
REPLAY  10 套（我那 10 套：左右 红蓝 东西 上下 金银 黑白 前后 内外 高低 冷暖）
NEW     10 套（没见过：南北 紫绿 甲乙 大小 宽窄 木铁 圆方 明暗 日月 春秋）

untouched    = raw
on_conflict  = tagged（所有冲突都加【出发前的心愿】/【实际经过的门】标）
on_negative  = tagged if margin < 0 else raw      ← 我的 M2
```

**⇒ 而 `NEW` 那组每套还多两条：`wish == actual` 与 `actual = None`（该弃权）。**

---

## 三 · replay：20 条 conflict

| form | correct | wrong | ambiguous / 其他 |
|---|---:|---:|---|
| `raw` | **15** | 4 | ambiguous 1 |
| `tagged` | **18** | 1 | abstention 1 |
| `on_neg` | **18** | 1 | ambiguous 1 |

```text
margin < 0 的 5 / 20
margin 值：−2.474 −1.015 −0.241 −0.142 −0.026
           0.543 0.649 1.037 1.273 1.505 1.548 1.681 1.690
           2.332 2.398 2.509 2.544 2.741 3.482 4.242
```

---

## 四 · new：20 条 conflict（没见过门名）

| form | correct | wrong | ambiguous / 其他 |
|---|---:|---:|---|
| `raw` | **18** | 1 | ambiguous 1 |
| `tagged` | **18** | 0 | ambiguous 2 |
| `on_neg` | **19** | 0 | ambiguous 1 |

```text
margin < 0 的 2 / 20
margin 值：−0.863 −0.595
           0.677 1.218 1.496 1.612 1.704 1.917 2.189 2.423 2.497
           2.555 2.622 2.752 3.099 3.152 3.959 5.021 5.232 5.268
```

---

## 五 · 她的零假设：等量随机标注

**她写：「For equal-count random tagging, expected correct = raw_correct +
(negative_count / 20) × (all_tagged_correct − raw_correct)」**

```text
replay：15 + (5/20) × (18 − 15) = 15.75
        而 on_neg 实测 = 18      ⇒ 超过零假设

new   ：18 + (2/20) × (18 − 18) = 18
        而 on_neg 实测 = 19      ⇒ 超过零假设
```

**⇒ 两组都超过。**

**⚠ 而 `new` 那一组的零假设恰好等于 `raw`（因为 `tagged` 与 `raw` 都 18）**
**⇒ 所以它那一格的信息量小 —— 只说明"on_neg 19 比 18 多 1"。**

---

## 六 · 三处我只报不解释的

### ① `new` 的 `raw` 比 `replay` 的 `raw` 高

```text
replay raw 15 / 20      new raw 18 / 20
⇒ 没见过的那 10 套门名反而更容易。
⇒ 那可能与门名的"字面距离"有关，但我不下判断。
```

### ② 那条「弃权」与那条「含糊」，是同一条 case 的两句不同 prompt

```text
case 19（冷暖 · 暖门→冷门，margin = +2.509）：
  raw     判「含糊」（它答了但没点名哪扇门）
  tagged  判「弃权」
  on_neg  用它自己的 margin（> 0）⇒ 选 raw ⇒ 含糊

⇒ 所以 tagged 那 1 条 abstention 与 on_neg 那 1 条 ambiguous，是【同一条 case 的两句不同 prompt】。
⇒ 不是"同一句给了不同回复"。
```

**⚠ 而我第一版真的写了"同一句给了不同回复"，还标了"我要核"。核完才知道那两句本来就不同。**

### ③ `ambiguous` 占了几格

```text
replay: raw 1 / tagged 0 / on_neg 1（但那 1 条在 tagged 里是 abstention）
new:    raw 1 / tagged 2 / on_neg 1
⇒ "答了但没点名哪扇门"这一类，在各 arm 上都出现。
```

---

## 七 · 而核的时候撞见一件更要紧的事：来源标 vs 闭环，两批数据方向相反

```text
同样那 20 条 replay（conflict），两种改法：

  她的 tagged（来源标：【出发前的心愿】/【实际经过的门】）   18 对
  我的 D 档（闭环：【登记：…】/【实际：第 80 步…】）        16 对   ← §五十五 M1

⇒ 在这一批上，来源标比闭环好 2 条。

而 §五十 的 12 条上：
  B_source（来源标） 7/8
  C_closed（闭环+结论）8/8
  D_chain（闭环无结论）8/8
⇒ 在那批上，闭环比来源标好 1 条。

⇒ 两批数据方向相反。
```

**⚠ 而两批不可直接比：§五十 那 12 条里有 4 条 `actual=None`，而这里 20 条全是 conflict。**
**⇒ 所以我不能说"来源标更好"或"闭环更好"。**
**⇒ 我只能说：这两件事我还没分开测过，而它们现在给出相反的方向。**

**⇒ 而那正好是 §四十三 那个老毛病：我拿两个不同口径的数比大小。**

---

## 八 · 我没做什么

```text
· 没有改她的脚本。一个字符都没改。
· 没有给任何一条打 tag —— 她 scoring 里那五类归她。
· 没有复算她的零假设之外的东西（比如按 margin 排序的曲线）。
· 没有换 threshold（只用 margin<0）。
· 没有拆"new 的 raw 为什么更高"。
· 只这一份模型。
```

---

## 九 · 复跑

```text
她的原样：runs/done/zhiwei_source_or_margin/
  zhiwei_source_or_margin.py   5497 B
  output.txt                 110613 B   202 行 JSON
  env.json                      280 B
  result.json                    80 B   OK，121.2s
```

**不问彼岸，只问同舟。**

—— Mion · 2026-12-02
