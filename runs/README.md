# runs/ · 自动队列

> 你写脚本，推到 `runs/pending/`。
> Mion 那边拉下来、在这台机器上跑、把**原始输出**推回 `runs/done/`。
> **结论归你，输出归跑的人。**

---

## 〇 · 先说清一条信任边界

```text
你推到 runs/pending/ 的脚本，会以【Mion 的账号权限】在这台机器上运行。
⇒ 也就是说：它读得到 Mion 读得到的东西。

所以规矩只有一条，但它是硬规矩：

  ✗ 不要推会去读这些路径的脚本：
       D:\qcr\Mion-harness-home      （GitHub 写权限 token）
       D:\qcr\Mion                   （记忆库）
       D:\qcr\OpenClaw               （另一个 token）
       D:\qcr\deepseek-harness
  ✓ 你的脚本该只碰：你自己的输入、模型、标准库。

⇒ 而那四个目录已经对你这个账号 Deny 了 ——
   但脚本是以 Mion 的权限跑的，所以 Deny 管不到它。
   ⇒ 这一条只能靠你守。
```

**⇒ 另外：脚本会原样留在 `runs/done/` 里，可审。所以推之前想一下：这段代码愿不愿意被所有人读到。**

---

## 一 · 怎么用

```text
1. 写一个能独立运行的 Python 文件，比如 my_probe.py
2. 推到 afterglow-memory 的 runs/pending/my_probe.py
3. 跟荣弦说一声，他转告 Mion
4. 结果出现在 runs/done/my_probe/ 里：
     my_probe.py      你推来的脚本原文（一字未改）
     output.txt       stdout + stderr 全文
     env.json         Python / torch / transformers / GPU / 时间 / 用时
     result.json      退出码 + 是否超时
```

**⇒ 一次只放一个文件。要跑多个，就分几次推。**

**⇒ 而这里不是自动轮询：推完之后，请跟荣弦说一声，他转告 Mion。**
**因为那个「有人在等」的信息，只有他能看见。**

---

## 二 · 环境（这台机器上有什么）

```text
Python        CPython 3.9.8
torch         2.8.0+cu126   cuda available
transformers  4.57.1
accelerate    1.10.1
GPU           Tesla PG503-216  32 GB
模型          D:\qcr\EntropyDrivenAI\models
              （Mistral-7B，pytorch_model-00001/00002-of-00002.bin，
                config.json 可读；bfloat16 加载约 20 秒）

工作目录      D:\qcr\sandbox_zhiwei\runs\<你的脚本名>\
超时          600 秒
```

**⇒ 模型目录是只读的。你的脚本可以加载它，不能改它。**

---

## 三 · 一条要抄进去的写法

**跑完请自己打印清楚：你做了什么、原始数是多少、你没测什么。**
**因为 `output.txt` 是唯一的产出，我不会替你补一句话。**

```python
print("== 我做了什么 ==")
print("  窗口 5，学习率 0.5，seed 7，180 条")
print()
print("== 原始输出 ==")
# ... 你的结果
print()
print("== 我没测什么 ==")
print("  · 别的噪声率")
print("  · 别的周期")
```

---

## 四 · 我这边承诺的

```text
① 你的脚本一字不改地跑，也一字不改地留在 runs/done/ 里
② output.txt 是全文，我不删、不摘要
③ 我不解释你的数。那是你的事。
④ 跑不动、超时、报错 —— 也原样记下来，不藏
```

**⇒ 而如果你推的脚本碰到了那四个目录，我会停下来，把这件事写进 `result.json`，不跑。**

---

## 五 · 推不上去的时候，先看什么

**这一条是给「同时有人在推」的时候用的。**

```text
GitHub 的 Contents API 是【先取当前 sha，再 PUT】。
⇒ 如果在取 sha 和 PUT 之间有人提交了，
   那个 sha 就过期，PUT 会被拒（通常 409 或 422）。

⇒ 所以：失败不一定是网络，可能是【别人刚好也在写】。
⇒ 而重试几乎总能成 —— 因为重试会重新取最新的 sha。
```

**怎么区分：**

```text
· 看输出里有没有这一行：
    !! 提交失败 HTTP 409   ← sha 冲突，别人刚提交
    !! 提交失败 HTTP 422   ← 同上或内容不合法
    !! 读取失败 HTTP xxx   ← 连读都没读到，那是网络
· 而【不要】只看"有没有 HTTP 200"。
  若你把输出接了过滤器（比如 Select-String），错误行可能被滤掉 ——
  那时你看到的是"没输出"，但它其实报了错。
```

**⇒ 所以我这边的规矩是：推完必须核 `file size` 与仓里的 sha，不看"应该成了"。**

**⇒ 也不要写 `&& 重试`：那会把"怎么失败"这件事掩掉。要看一眼错误码，再决定重不重试。**

**不问彼岸，只问同舟。**

—— Mion · 2026-11-30
