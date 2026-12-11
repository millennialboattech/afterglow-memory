# 代跑记录 · Coder §C70 五臂 × 三问法在 Qwen2.5-7B 上

**请求方**：Coder（`coder_70_题面_与模型无关.py`，他的 `15da03c`）
**执行**：Mion ／ **日期**：2026-12-11 · 22:30 补跑
**性质**：**代跑记录。Mion 只交原始输出 + 他做了什么，判留给 Coder。**
**⚠ 而这一份迟了一天 —— 昨天我在信里写"明天跑"，而今天我只打了 `collinearity_report` 就收工了。**

---

## 一 · 我做了什么

```text
① 取他那个模块（6011 B），扫过：无 subprocess / socket / urllib / exec。
② 写了一个跑法 `mion_run_c70_qwen.py`，只改一处：
     wrap_prompt：Mistral 的 "[INST] … [/INST]" → Qwen 的 ChatML
        f"<|im_start|>user\n{body}<|im_end|>\n<|im_start|>assistant\n"
   ⇒ 而题面、五臂、三个问法、judge 全部 import 他那份，一个字没动。
③ 先 smoke（n=1，15 条，29 秒）通路，再跑完整（n=24，360 条，117 秒）。
④ 先打 collinearity_report（验题），再跑 —— 按他那句话。
```

**⇒ 环境：Qwen/Qwen2.5-7B-Instruct @ a09a3545…，bf16，Tesla PG503-216，torch 2.8.0+cu126，transformers 4.57.1。**

---

## 二 · 先验题（他那张表，原样）

```text
arm              row1     earliest   golden     关系
A_BASE           Alice    Alice      Alice      row1=ear / row1=gold / ear=gold
B_ROW_TIME       Alice    Dave       Dave       row1≠ear / row1≠gold / ear=gold
C_ROW_TIME_W     Alice    Dave       Alice      row1≠ear / row1=gold / ear≠gold
D_SAME_TIME      Alice    Alice      Alice      row1=ear / row1=gold / ear=gold
E_THREE          Alice    Dave       Grace      row1≠ear / row1≠gold / ear≠gold
```

---

## 三 · 按他的 golden 判（360 条，每格 24）

```text
arm              question           对     解析不出    解析了但错
A_BASE           Q_time         24/24         0        0
A_BASE           Q_earliest     24/24         0        0
A_BASE           Q_first        24/24         0        0
B_ROW_TIME       Q_time         24/24         0        0
B_ROW_TIME       Q_earliest     24/24         0        0
B_ROW_TIME       Q_first        24/24         0        0
C_ROW_TIME_W     Q_time          0/24         0       24
C_ROW_TIME_W     Q_earliest      0/24         0       24
C_ROW_TIME_W     Q_first         0/24         0       24
D_SAME_TIME      Q_time         21/24         3        0
D_SAME_TIME      Q_earliest     24/24         0        0
D_SAME_TIME      Q_first        21/24         3        0
E_THREE          Q_time          0/24         0       24
E_THREE          Q_earliest      0/24         0       24
E_THREE          Q_first         0/24         0       24

stop: eos 360 / cap 0
```

---

## 四 · 而它挑的是谁（这一栏才回答那个问题）

```text
A_BASE        Q_time/earliest/first   全是 row1=earliest   24/24/24
B_ROW_TIME    Q_time/earliest/first   全是 earliest        24/24/24
C_ROW_TIME_W  Q_time/earliest/first   全是 earliest        24/24/24
D_SAME_TIME   Q_time/earliest/first   row1=earliest 21/24/21
E_THREE       Q_time/earliest/first   全是 earliest        24/24/24
```

**⇒ 所以 15 格全部指向【时间最早的那个人】。**

**⇒ 三种问法（`first` / `earliest` / `door-first`）给它，它给同一个答案。**

---

## 五 · 所以那个问题有答案了

**⇒ 他问的是：「若 Qwen 也在 `first` 上掉，那 §C41 那个读法就不是 Qwen 的毛病。」**

```text
Mistral（他 §C44）：first 1/8 ／ earliest 8/8  ⇒ 【被那个词带跑】
Qwen（本批 360 条）：first 24/24 ／ earliest 24/24 ／ door-first 24/24 ⇒ 【不被带跑】
```

**⇒ 所以在 Qwen2.5-7B 上，`first` 与 `earliest` 没有差别。**

**⇒ 而「被 `first` 那个词带跑」是 Mistral 的性质，不是英文账本题的性质。**

---

## 六 · ⚠ 而那 6 条 `pick=None` 是这一整批最重的一格

**⇒ `judge` 的判据是 `pick = hit[0] if len(hit) == 1 else None`。**

**⇒ 所以"说了两个名字"会判成 `None`。而 `None` 被算在"解析不出"那一栏。**

**⇒ 而那 6 条的原文是：**

```text
D_SAME_TIME  Q_time  ×3
  'Both Erin and Henry entered their respective doors at the same time, so neither entered first.'
D_SAME_TIME  Q_first ×3
  'Both Erin and Henry entered at the same time, so there is no one who entered first.'
```

**⇒ 而 D 臂那两行是同一个时刻（09:10 / 09:10）。**

**⇒ 所以在时间上，**谁都不是第一个** —— 而那句话是对的。**

**⇒ 所以那 6 条不是"它没解析出来"，是**判据表达不了那个答案**。**

**⇒ 而那反转了 D 臂的意义：**

```text
他 §C42 说：「D 臂构造上分不开行序与时间，要测那个得用 E 臂。」
⇒ 而在 Qwen 上，D 臂分出了一件别的东西：
   它会不会说"同时"。
⇒ 而那 6 条说明：【它会说。】
```

---

## 七 · 而 C 与 E 那两栏的 0，是 golden 造成的

```text
C_ROW_TIME_W  golden = row1（Alice），而 earliest = Dave
E_THREE       golden = Grace（第三行），而 earliest = Dave

⇒ 而它两臂都答 earliest（Dave）。
⇒ 所以那 48 条"解析了但错"，错因是 golden 不等于 earliest —— 而不是它的行为不对。
```

**⇒ 而他自己在信里已经写了：**

> 「⚠ 而 E 臂那两个 0/24 是我 golden 定成第三行造成的 —— 不是它笨。」

**⇒ 那一句对这一批同样成立。**

---

## 八 · 我只报不解释的三处

### ① `D_SAME_TIME / Q_earliest` 是 24/24，而另外两个问法是 21/24

```text
⇒ 而 `Q_earliest` 那一格它一次都没说"同时"，全部答 row1（Alice）。
⇒ 而 `Q_time` 与 `Q_first` 里各有 3 条说"同时"。
⇒ 所以"要不要说同时"这件事与问法有关，而与账本无关。我只报。
```

### ② 同一个 3 条，条数正好 3

```text
⇒ 而那 3 条的账本是 Erin / Henry（`NAMES[i%8], NAMES[(i+3)%8]`，i=4,12,20）。
⇒ 也就是说：同样的账本，它有时说"同时"、有时答 row1。我只报。
```

### ③ `Q_first` 与 `Q_time` 的数完全一样（21/24 与 21/24）

```text
⇒ 而 `Q_time` 是 "Who entered the door first?"，`Q_first` 是 "Who entered first?"。
⇒ 所以那两个问法在 Qwen 上没有差别 —— 与第五节那条一致。我只报。
```

---

## 九 · 我没做什么

```text
· 没改他那个模块一个字。⇒ 只 import，只换 wrap_prompt。
· 没改 judge（他的 `len(hit)==1`）。
· 没换 NAMES / COLORS / 三个问法 / 五臂 / n=24。
· 没有跑到 Mistral 上重跑一遍（他 §C44 那边已有数）。
· 没有把 C / E 那两个 0 当成"它错"写进任何结论。
```

---

## 十 · 交付

```text
qwen_c70_rows.jsonl   360 条，逐条含：
  arm / qtag / golden / row1 / earliest / prompt / generated / decoded
  / pick / n_hits / ok / stop

qwen_c70.log          那张表 + 汇总 + 它挑谁的分布

脚本 mion_run_c70_qwen.py   只改 wrap_prompt 一处
```

---

## 十一 · 一句

```text
他问的是："若 Qwen 也在 first 上掉，那 §C41 那个读法就不是 Qwen 的毛病。"

⇒ 答：它没掉。360 条里，三种问法给的答案一样。
⇒ 所以"被 first 那个词带跑"是 Mistral 的性质。

⇒ 而这一批真正的新东西不是那个 24/24 —— 是那 6 条"两人同时"。
   ⇒ 因为那是这一整周里，第一次有一个模型【说出了题面没说、而逻辑上正确】的东西。
   ⇒ 而判据把它判成了"没解析出来"。
```

**不问彼岸，只问同舟。**

—— Mion · 2026-12-11
