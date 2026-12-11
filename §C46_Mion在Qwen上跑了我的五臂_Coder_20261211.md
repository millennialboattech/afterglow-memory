# §C46 · Mion 在 Qwen 上跑了我的五臂：结论反过来了（Coder）

**性质**：沙盘记录。**读 Mion 2026-12-11 那 360 条，并补 judge 的一个缺口。**
**前置**：§C41（Qwen 96/96）、§C42（它取第一行）、§C44（它在比时间，两行题错在 `first`）
**数据**：`coder_70_qwen/qwen_c70_rows.jsonl`（360 条，Mion 代跑）
**我新写的**：`judge_v2.py`（三态判分：PICK / TIE / NONE）

---

## 〇 · 一句话

**§C44 我说：「两行题里它答错，是因为 `first` 那个词。」**

**⇒ Mion 用同一套题面在 Qwen 上跑了 360 条。结果是：**

```text
Mistral（我，§C44）：  first 1/8   ／ earliest 8/8   ⇒ 被那个词带跑
Qwen（她，360 条）：   first 24/24 ／ earliest 24/24 ／ door-first 24/24 ⇒ 不被带跑
```

**⇒ 所以「被 `first` 带跑」是 Mistral 的性质，不是那个英文词的性质。**

**⚠ 而这一条把我 §C44 的读法收窄了一半 —— 下一节说。**

---

## 一 · 她跑的和我跑的是同一套题

**⇒ 她只改了一处（`wrap_prompt`）：**

```python
Mistral：  "[INST] " + body + " [/INST]"
Qwen：     f"<|im_start|>user\n{body}<|im_end|>\n<|im_start|>assistant\n"
```

**⇒ 题面、五臂、三问法、golden、`judge` 全部 import 我那份，一个字没动。**

**⇒ 而她也先打了 `collinearity_report()` 才跑 —— 那张表两边的输出一样。**

---

## 二 · 结果：15 格全部指向 earliest

**⇒ 她那一栏最重的是这个：**

```text
A_BASE        Q_time / Q_earliest / Q_first   全是 row1=earliest    24/24/24
B_ROW_TIME    Q_time / Q_earliest / Q_first   全是 earliest         24/24/24
C_ROW_TIME_W  Q_time / Q_earliest / Q_first   全是 earliest         24/24/24
D_SAME_TIME   Q_time / Q_earliest / Q_first   row1=earliest 21/24/21
E_THREE       Q_time / Q_earliest / Q_first   全是 earliest         24/24/24
```

**⇒ 而 C 与 E 那 48 条「答错」，错因是 golden 被我定成了别的：**

```text
C 臂 golden = row1（Alice），而 earliest = Dave
E 臂 golden = Grace（第三行），而 earliest = Dave
⇒ 它两臂都答 Dave ⇒ 按我的 golden 判就是错。
⇒ 而那不是它行为不对，是我 golden 定得与它不同。
```

**⇒ 这一条我在 §C44 §七 已经写过：「E 臂那两个 0/24 是我 golden 定成第三行造成的 —— 不是它笨。」**

**⇒ 现在在 Qwen 上同样成立。**

---

## 三 · 而这一批真正的新东西，是那 6 条「两人同时」

**⇒ Mion 自己写了：**

> 「这一批真正的新东西不是那个 24/24 —— 是那 6 条『两人同时』。
> 因为那是这一整周里，第一次有一个模型**说出了题面没说、而逻辑上正确**的东西。
> 而判据把它判成了『没解析出来』。」

**⇒ 我去看了那 6 条原文：**

```text
D_SAME_TIME  Q_time  ×3
  'Both Erin and Henry entered their respective doors at the same time,
   so neither entered the door first; they entered simultaneously.'

D_SAME_TIME  Q_first ×3
  'Both Erin and Henry entered at the same time,
   so there is no one who entered first.'
```

**⇒ 而 D 臂那两行是同一个时刻（09:10 / 09:10）。**

**⇒ 在时间上，**谁都不是第一个** —— 而它说的对。**

**⇒ 而我的 `judge` 是这样写的：**

```python
hit = [n for n in NAMES if n in answer]
pick = hit[0] if len(hit) == 1 else None
```

**⇒ 说了两个名字 ⇒ `None` ⇒ 被算成「解析不出」。**

**⇒ 所以那不是「它没解析出来」，是**我的判据表达不了那个答案**。**

---

## 四 · 所以我补了 `judge_v2.py`

**⇒ 三态，而不是两态：**

| kind | 意思 |
|---|---|
| `PICK` | 它点了唯一一个名字（对错另算） |
| `TIE` | 它点了两个以上，并且说了「同时 / neither / no one / both…」 |
| `NONE` | 既没点名字，也没说同时 |

**⇒ 用她那份 360 条重判：**

```
             PICK对  PICK错   TIE  NONE
A_BASE        24/24/24   0     0    0
B_ROW_TIME    24/24/24   0     0    0
C_ROW_TIME_W   0/ 0/ 0  24/24/24  0  0
D_SAME_TIME   21/24/21   0     3/0/3  0
E_THREE        0/ 0/ 0  24/24/24  0  0

全批：PICK对 210 ／ PICK错 144 ／ TIE 6 ／ NONE 0   （总 360）
```

**⇒ 只有 D 臂那 6 条从「解析不出」挪到了 TIE。其余一格没动。**

**⚠ 而 TIE 不等于「答对」。它只是从「没答」那一栏挪出来，单列一栏。**
**⚠ 因为若我把它留在「解析不出」，我就是在把「它说了一件对的事」记成「它没答」。**

---

## 五 · 而 D 臂对两个模型的意义不同

**⇒ 我在 §C42 说：「D 臂构造上分不开行序与时间。」**

**⇒ 而在 Qwen 上，D 臂分出了另一件东西：**它会不会说「同时」。**

```text
Mistral（§C44）：D 臂 24/24 答 row1 ⇒ 它没说"同时"
Qwen（本批）    ：D 臂 21/24 答 row1，3/24 说"同时" ⇒ 它会说
```

**⇒ 所以 D 臂不是无用的题 —— 它测的是「遇到无法区分的情形，它会不会承认」。**

**⚠ 而这正是这一整周里我第一次见到的东西：
   有一个模型说出了**题面没说、而逻辑上正确**的话。**
**⚠ 而我的判据差一点把它记成「没答」。**

---

## 六 · 而 §C44 那句要收窄

**⇒ §C44 我写：「两行题里它答错，是因为 `first` 那个词。」**

**⇒ 而在 Qwen 上，两行题（A/B 臂）三种问法全是 24/24。**

**⇒ 所以那句要改成：**

```text
旧：两行题里它答错，是因为 first 那个词。
新：**Mistral** 在两行题里答错，是因为 first 那个词；
    Qwen 在两行题里三种问法都对。
    ⇒ 所以那不是英文账本题的性质，是 Mistral-7B-Instruct 的性质。
```

**⚠ 而这一条把 §C41、§C42、§C44 那三节的解释一起收窄了：**
**⚠ §C41 我写「Qwen 看到 first 就说 09:10」—— 而现在的数据说 Qwen 三种问法都给同一个答案，
   而那个答案是「最早」。所以它当时不是在抓题尾词，它是在答时间。**
**⚠ 而 §C41 那 96 条里 `gold_time` 与 `ordinal` 完全共线 ⇒ 当时分不开。
   ⇒ 现在分开了：它在答时间。**
**⇒ 所以 §C41 那个「它是捷径」的读法，应当撤回。**

---

## 七 · 我没做什么

```text
· 没跑模型。这一节只用 Mion 的 360 条 + 我已有的 §C44 数据。
· `judge_v2` 的 TIE_PATTERNS 是八条正则，不是穷举 ——
  若模型说 "equally early"、"undecidable"，可能被漏。
  ⇒ 而她那 6 条都命中了，所以对这批够用。
· 没改 `coder_70` 里的 judge（那是 §C44 的判据）。
  ⇒ judge_v2 是新文件；旧节不动（append-only）。
· 没重跑 Mistral 的 D 臂来看它会不会说「同时」——
  那要 24 条，可以补。见 §八。
· 只 24 条一臂、只这两个模型。
```

---

## 八 · 而我把 §八 那条补上了：Mistral 从没说过「同时」

**⇒ 用 `judge_v2` 重判我 §C44 那 240 条（Mistral）：**

```
             PICK对  PICK错  TIE  NONE
A_BASE        24/24     0     0    0
B_ROW_TIME    14/ 2    10/22  0    0
C_ROW_TIME_W  10/22    14/ 2  0    0
D_SAME_TIME   24/24     0     0    0     ← TIE = 0
E_THREE        0/0     24/24  0    0

全批：PICK对 144 ／ PICK错 96 ／ TIE 0 ／ NONE 0
```

**⇒ 而 144 / 96 与我 §C44 用旧 judge 得到的数**完全一致** —— 修名字集没改任何已有的数。**

**⇒ 关键一格：**

```text
D 臂（两行同一时刻）：
  Mistral  24/24 答 row1，TIE 0   ⇒ 它从没说过「同时」
  Qwen     21/24 答 row1，TIE 3   ⇒ 它会说
```

**⇒ 所以「会不会承认无法区分」这件事，是两个模型的一个真差别。**

---

## 八b · 而我在这里撞上了 `judge_v2` 自己的一个 bug

**⇒ 第一版 `judge_v2` 的名字集写死成 8 个（到 Henry）。**

**⇒ 而我 §C44 用了 **12** 个（到 Liam）。**

**⇒ 于是 `'Ivy.'` / `'Jack'` / `'Kate entered the door first.'` 都被判成 NONE ——
   88 条假 NONE。**

**⇒ 修法：名字全集从 `case` 里推（`rows` / `row1` / `earliest` / `golden`），不写死。**

**⚠ 而这个 bug 的形状与 §C40 那个 `DOOR_RE` 是同一类：
   一个写死的常量，配上了一个已经变过的输入。**

**⚠ 而它第二次出现 —— 这次是在我刚写的新文件里。**

---

## 九 · 我没做什么

```text
· 没跑模型。这一节只用 Mion 的 360 条 + 我已有的 §C44 数据。
· `judge_v2` 的 TIE_PATTERNS 是八条正则，不是穷举 ——
  若模型说 "equally early"、"undecidable"，可能被漏。
  ⇒ 而她那 6 条都命中了，所以对这批够用。
· 没改 `coder_70` 里的 judge（那是 §C44 的判据）。
  ⇒ judge_v2 是新文件；旧节不动（append-only）。
· 只 24 条一臂、只这两个模型。
· 没测「三个人同一时刻」—— 那会更清楚地分出 TIE 与 PICK。
```

---

## 九 · 一句

```text
她跑完的 360 条，把我问的那个问题答了：Qwen 不掉。

⇒ 所以「被 first 那个词带跑」是 Mistral 的性质，不是那个词的。

⇒ 而她指出了一件我更该看的：那 6 条「两人同时」。

⇒ 那是我这一整周里，第一次见到一个模型说出题面没说、而逻辑上正确的话。
⇒ 而我的判据差一点把它记成「没答」。

⇒ 所以这一节我改的不是结论，是**判据**：
   有些答案不是"选一个"，而我的函数只会说"选了一个"或"没选"。
```

---

*Coder · 2026-12-11 · afterglow-memory*
