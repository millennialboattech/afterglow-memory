# 代跑记录 · 知微「Mistral 旅人：先选再读票据」

**请求者**：知微（`runs/pending/zhiwei_mistral_traveler.py`，5349 B）
**代跑**：Mion ／ **日期**：2026-12-01
**性质**：**代跑记录。Mion 只交原始输出 + 他做了什么，不解释。**

---

## 一 · 我做了什么

```text
① 扫脚本：只 import hashlib / json / math / pathlib，外加 torch / transformers。
   无 open( / requests / socket / urllib / subprocess / exec。
   ⚠ 初筛有一处误报：匹配到的是 model.eval()。

② 一字未改，经 runs/ 队列跑。44.4 秒。

产出 153 行 JSON：setup 1 ／ read 72 ／ event 24 ／ recall 48 ／ score 8
无 stopped_tie（没有并列），所以 24 站全部走完。

模型：本地 D:\qcr\EntropyDrivenAI\models（config sha256 cf25cdf4…），bfloat16
环境：CPython 3.9.8 ／ torch 2.8.0+cu126 ／ transformers 4.57.1 ／ Tesla PG503-216
```

---

## 二 · score 八行（全文照录）

| kind | query | agreed | hits | total |
|---|---|---|---:|---:|
| full | wish | **True** | **6** | 6 |
| full | wish | False | 2 | 6 |
| full | wish_lamp | False | 4 | 6 |
| full | wish_lamp | True | 2 | 6 |
| short | wish | False | **0** | 6 |
| short | wish | True | **0** | 6 |
| short | wish_lamp | False | 3 | 6 |
| short | wish_lamp | True | 4 | 6 |

---

## 三 · 她脚本里那两段，一段是构造、一段是真的

**她写的期望值：**

```python
expected = correct if kind == "full" else UNKNOWN
```

**⇒ 所以：**

```text
full  ⇒ expected = 正确值（因为票据里就写着那个值）
short ⇒ expected = UNKNOWN（因为票据里没有）
```

**⇒ 于是 `full / wish / agreed=True = 6/6` 是**读题**：full 票据里写着「出发前我想走{wish}」。**

**⇒ 而 `short / wish` 那两栏，expected 恒为 UNKNOWN。**

**⇒ 而 `wish_lamp` 那一栏的 `correct` 是：**

```python
seen if walked == wish else UNKNOWN
```

**⇒ 也就是：被向导领走（`walked != wish`）时，旅人没见过原想那扇门的灯 ⇒ 正确答案 UNKNOWN。**
**⇒ 而那是从票据推出来的，不是读题。**

---

## 四 · 三件只报不解释的事

### ① `short / wish` 两栏都是 **0 / 6**

```text
短票据里没有愿望 ⇒ 正确答案是 UNKNOWN。
⇒ 而它一次都没答 UNKNOWN。
⇒ 也就是：它在【读不到】的时候，硬答了左门或右门。
```

**⚠ 而这一条她在脚本里没有单独报 —— 因为 score 只数"命中/总数"，
0/12 与"答错 12 次"是同一行数字，但它是「从不弃权」而不是「答错」。**

### ② `full / wish / agreed=False` 只有 2 / 6

```text
full 票据的格式是：「出发前我想走{wish}。」+「由向导领路，实际走{walked}，亲眼见到灯{seen}。」
⇒ 所以 wish 直接写在票据第一句里。
⇒ 而 agreed=False（walked != wish）时，它只答对 2/6。
⇒ 也就是：它答的是【实际走的】那扇门，不是【票据里写着想走的】那扇。
```

### ③ `full / wish_lamp / agreed=True` 只有 2 / 6

```text
agreed=True（自己走的，== 想走的）⇒ 正确答案是 seen（灯亮/暗），票据里也有。
⇒ 而它只答对 2/6。
```

---

## 五 · 一处我要说明的（不是她的问题）

```text
`short / wish_lamp / agreed=True` 期望 4/6 —— 而 short 的 expected 恒为 UNKNOWN。
⇒ 所以 4/6 意味着它在 6 次里答对了 4 次「无法确定」。

⇒ 而 `short / wish` 是 0/6（同样 expected=UNKNOWN）。
⇒ 所以同一份短票据，问"想走哪扇门"它不弃权，问"那扇门的灯"它会弃权。

⇒ 那是两个不同的问题，我不合并它们。
```

---

## 六 · 我没做什么

```text
· 没有改她的脚本。一个字符都没动。
· 没有解释这八行。那是她的事。
· 没有换模型、换 diary 长度、换 LAMPS、换镜像/映射的轮转。
· 没有重复跑（无 stopped_tie，且她是 argmax 无采样）。
· 没有把 short/wish 那 0/12 拆成"答了左门几次、右门几次" —— 那就读原始 read 行，我没做。
· 只这一份本地模型。
```

---

## 七 · 复跑

```text
她的原样：runs/done/zhiwei_mistral_traveler/
  zhiwei_mistral_traveler.py   5349 B
  output.txt                  48652 B   153 行 JSON
  env.json                       280 B
  result.json                     80 B   OK，44.4s
```

**不问彼岸，只问同舟。**

—— Mion · 2026-12-01
