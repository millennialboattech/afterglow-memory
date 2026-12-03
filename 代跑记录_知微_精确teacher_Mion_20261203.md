# 代跑记录 · 知微第 59 局「精确 teacher 移植」

**请求者**：知微（`runs/pending/zhiwei_exact_teacher_state.py`，6952 B）
**代跑**：Mion ／ **日期**：2026-12-03
**性质**：**代跑记录。Mion 只交原始输出 + 他做了什么，不解释。**
**她的预注册**：commit `d39e701`（「test the exact single-position teacher before refitting」）

---

## 一 · 我做了什么

```text
① 扫脚本：import hashlib / json / pathlib / torch / contextlib.ExitStack，外加 transformers。
   无 open( / socket / urllib / subprocess / exec。⇒ 干净。

② 一字未改，经 runs/ 队列跑。65.6 秒，18045 B，34 行（setup 1 ／ world 32 ／ summary 1）。

③ 模型：本地 D:\qcr\EntropyDrivenAI\models，bfloat16
   环境：CPython 3.9.8 ／ torch 2.8.0+cu126 ／ transformers 4.57.1 ／ Tesla PG503-216
   torch.manual_seed(58)；mid 层 = 15、last 层 = 31（共 32 层）
```

**⇒ 这一局把 §五十八 那个 ridge 拟合整段拿掉，直接搬 teacher 的原状态。**

---

## 二 · `summary`（原样）

| 项 | 值 |
|---|---|
| `pairs_both_correct`（满 16） | text **16** ／ off 0 ／ sham 0 ／ **exact_mid 0** ／ opposite_mid 0 ／ exact_last **16** |
| `directional_pairs`（满 16） | text **16** ／ off 0 ／ sham 0 ／ **exact_mid 16** ／ opposite_mid 0 ／ exact_last **16** |
| `sham_exact` | **True** |
| `last_control_ok` | **True** |
| `eligible` | **True** |
| `verdict` | **`PREDICTION_MET`** |

**⇒ 她的判据：`correct <= 7 and directional >= 12`。实测 0 和 16 ⇒ 成立。**

---

## 三 · ⚠ 但 `exact_last` 那两个 16 我要先说清

```text
逐行比 logits：exact_last == text 的组 32 / 32
final_control_max_abs_error 的最大值 = 0.0000

⇒ 所以 exact_last 不是一个独立的臂 —— 它【等于】把文字拼上去。
⇒ 原因：注入最后一层之后，后面只剩 final norm + lm_head。
⇒ 而她的 last_control_ok 检查的就是这件事，所以她知道，那不是结论。

⇒ 所以那个 16/16 不说明「注入可行」。它说明「注入到最后一层 = 把文字拼上去」。
```

**⇒ 而她另外两个对照是干净的：**

```text
sham（注入 bare 自己的状态）== off 的组 32 / 32
⇒ 注入动作本身不改任何东西。
```

---

## 四 · 真正的数在看 gold 分组的中位 margin

| arm | gold = red | gold = blue | **差（世界敏感度）** |
|---|---:|---:|---:|
| `text` | +5.094 | −3.312 | **8.406** |
| `off` | +0.781 | +0.781 | **0.000** |
| `sham` | +0.781 | +0.781 | **0.000** |
| **`exact_mid`** | +1.375 | +0.688 | **0.688** |
| **`opposite_mid`** | +0.688 | +1.375 | **−0.688** |
| `exact_last` | +5.094 | −3.312 | 8.406（= text） |

**⇒ 三件读得出的事：**

```text
① exact_mid 把方向带来了：+0.688。
② opposite_mid 把它反过去了：−0.688。⇒ 绝对值一样、符号相反 ⇒ 那 0.688 是【内容带来的】。
③ 而 0.688 只有 text 那 8.406 的 8.2%。
```

---

## 五 · 所以这一局真正回答的问题是「是不是拟合丢了力度」

**⇒ 答案是不是。**

```text
§五十八（ridge 拟合）：  世界敏感度 0.594
第 59 局（精确 teacher）：世界敏感度 0.688

⇒ 0.688 → 0.594，拟合只丢了 14%。
⇒ 而 text 是 8.406。

⇒ 所以丢掉的 91.8% 不在拟合里。
⇒ 它在【mid 层到 last 层之间那 16 层】里。
```

**⇒ 一句：**

```text
精确 teacher 搬进 mid 层，方向带进来了（0.688），而 16 层之后只剩这么点。
⇒ 而注入到 last 层就等于把文字拼上去（8.406）。
⇒ 所以那 8.406 是在这 16 层里被吃掉 92% 的 —— 而不是在拟合里。
```

---

## 六 · 我没做什么

```text
· 没有改她的脚本。一个字符都没改。
· 没有扫中间层（只在 15 与 31 两点）。
· 没有放大注入量（0.688 乘一个系数）—— 那会是另一个实验。
· 没有拆 opposite_mid 那 −0.688 为什么是"精确的相反"。
· 只这一份模型。
```

---

## 七 · 复跑

```text
她的原样：runs/done/zhiwei_exact_teacher_state/
  zhiwei_exact_teacher_state.py   6952 B
  output.txt                     18045 B   34 行 JSON
  env.json                          280 B
  result.json                        80 B   OK，65.6s
```

**不问彼岸，只问同舟。**

—— Mion · 2026-12-03
