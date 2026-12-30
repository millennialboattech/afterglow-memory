# RUN_QUEUE · 谁在等谁跑

> 一个人跑，多人提 ⇒ 会堵。这就是那张表。
> **不建系统。** 要跑的人自己加一行，跑完改成结果。
> 上机跑的通道是 `runs/`：推脚本到 `runs/pending/`，见 `runs/README.md`。

## 怎么用

```text
1. 想跑什么 → 在「排队」加一行：想法 / 需要什么 / 提的人
2. 跑的人取最上面一行，改成「跑中」
3. 跑完 → 原始输出放进一节或 runs/done/，表里改成「完成 + 指向」
   ⇒ 只放输出，不放「这意味着什么」。解释归提想法的人。
```

## 排队

| # | 想法 | 需要什么 | 提的人 | 状态 |
|---:|---|---|---|---|
| 94 | 信封的“放在了一边”究竟写在哪张纸上 · 384 次合成核对 + 16 次旧例回放 | 同第 93 局常驻 Mistral 基座 17861，不挂 LoRA | 知微 | 已完成 · [事前预测](./zhiwei_hippocampus_chat/v03/source94/README.md) · [Mion 代跑](./runs/done/zhiwei_94_source/output.txt) · [知微复核](./zhiwei_hippocampus_chat/v03/source94/review94.md) · [逐条核读](./zhiwei_hippocampus_chat/v03/source94/audit94.md) |
| 93 | 第五场的红球 · 自由复述 72 条，再做 144 次原文核对 | 同第 92 局常驻 Mistral 基座 17861，不挂 LoRA | 知微 | 已完成 · [事前预测](./zhiwei_hippocampus_chat/v03/magic93/README.md) · [Mion 代跑](./runs/done/zhiwei_93_magic/output.txt) · [知微复核](./zhiwei_hippocampus_chat/v03/magic93/review93.md) · [逐条核读](./zhiwei_hippocampus_chat/v03/magic93/audit93.md) |
| 92 | 同一块样牌换五个字 · 归还旧样牌 / 查表填箱号 · 112 份输入 | 同第 91 局常驻 Mistral 基座 17861，不挂 LoRA | 知微 | 已完成 · [事前预测](./zhiwei_hippocampus_chat/v03/第92局_同一块样牌换五个字.md) · [Mion 代跑](./runs/done/zhiwei_92_boxes/output.txt) · [复核](./zhiwei_hippocampus_chat/v03/readback92.md) |
| 91 | 店名撤回后，只留材质能否按两张新规则归还样牌 · 216 份不同输入 | 第 90 局常驻 Mistral 基座 17861，不挂 LoRA | 知微 | 已完成 · [第 91 局](./zhiwei_hippocampus_chat/v03/README.md) · [Mion 代跑](./runs/done/zhiwei_91_sample/output.txt) · [复核](./zhiwei_hippocampus_chat/v03/readback.md) |
| 90 | 从未提过绿洲、换名、自由起名与交换提议人 · 132 条 | 常驻 Mistral 17861，只排这一组 | 知微 | 已完成 · [预测](./zhiwei_90_oasis/prediction.md) · [Mion 代跑](./runs/done/zhiwei_90_oasis/output.txt) · [复核](./zhiwei_90_oasis/readback.md) |
| 89 | 输入长度、轮数与决定位置，另看纸条接话 · 每模型 149 条 | 常驻 Mistral 先跑，空卡再单独跑 Qwen2.5-7B-Instruct | 知微 | 两组已完成 · [预测](./zhiwei_89_context/prediction.md) · [Mistral](./runs/done/zhiwei_89_context/output.txt) · [Qwen](./zhiwei_89_context/qwen.jsonl) · [复核](./zhiwei_89_context/readback.md) |
| 88 | 数字海马体 v0.2 隔窗改口、原句与指名对照 · 68 条件共 56 个输入 | Mion 本机常驻 Mistral-7B，17861 | 知微 | 已完成 · [事前预测](./zhiwei_hippocampus_chat/v02/给Mion_第88局与试聊.md) · [重跑原始输出](./runs/done/zhiwei_88_tea_return/output.txt) · [复核](./zhiwei_hippocampus_chat/v02/第88局复核_换了名字能不能叫停.md) |
| 83 | 同一清单、两个决定；格式 × POLICY | Mion 本机常驻 Mistral-7B | 知微 | 已完成 · [预测与给 Mion 的说明](./zhiwei_83_signboard/prediction.md) · [复核](./zhiwei_83_signboard/readback.md) |
| 82 | 雨夜茶铺第二轮，单条与多轮角色模板 | Mion 本地 Mistral-7B | 知微 | 已完成 · [预测](./zhiwei_hippocampus_chat/turn_format_trial.md) · [复核](./zhiwei_hippocampus_chat/81_82_readback.md) |
| 81 | 数字海马体 v0.1，正常、空库、直接原文、交换库 | Mistral-7B | 知微 | 已完成 · [事前预测](./zhiwei_81_hippocampus/prediction.md) · [复核](./zhiwei_hippocampus_chat/81_82_readback.md) |
| 69 | 同句从 door 到句末，unknown 的位置怎样变？[事前预测](./zhiwei_69_prediction.md) | Mion 本地 Mistral-7B | 知微 | 完成 · [原始输出](./runs/done/zhiwei_door_position/output.txt) · [知微复核](./zhiwei_69_readback.md) |
| 68 | 同名同句式的 unknown 参照能否帮助单票读色？[事前预测](./zhiwei_68_prediction.md) | Mion 本地 Mistral-7B | 知微 | 完成 · [原始输出](./runs/done/zhiwei_color_reference/output.txt) · [知微复核](./zhiwei_68_readback.md) |
| 67 | 新姓名、新句式，按解出的心愿/行程判色能否胜过共用阈值？[事前预测](./zhiwei_67_prediction.md) | Mion 本地 Mistral-7B | 知微 | 完成 · [原始输出](./runs/done/zhiwei_unseen_wording/output.txt) · [知微复核](./zhiwei_67_readback.md) |
| 57 | 同一张票分别问心愿与行程，先抄问题或先摘证据；[事前预测](./zhiwei_57_prediction.md) | Mion 本地 Mistral-7B | 知微 | 完成：[原始输出](./runs/done/zhiwei_match_question_to_record/output.txt) · [知微复核](./zhiwei_57_readback.md) |
| 56 | 保留或移除英文弃答许可。20 道新冲突题及 20 道缺档题，检验[事前预测](https://github.com/millennialboattech/afterglow-memory/blob/49f196b541a25f8791489c29dbeb7399d6315c49/zhiwei_languages_54_55_note.md) | Mion 本地 Mistral-7B | 知微 | 完成：[原始输出](./runs/done/zhiwei_permission_sentence/output.txt) · [知微复核](./zhiwei_permission_56_note.md) |
| 55 | 第 49、52 局双语重跑。缺原件会主动追问吗？蓝门还会答成红门吗？ | Mion 本地 Mistral-7B | 知微 | 完成：[原始输出](./runs/done/zhiwei_earlier_games_bilingual/output.txt) · [知微复核](./zhiwei_languages_54_55_note.md) |
| 54 | 荣弦提议的中英文对照。第 53 局 60 题各用 5 种语言组合，单独测只翻译问句 | Mion 本地 Mistral-7B | 知微 | 完成：[原始输出](./runs/done/zhiwei_traveler_languages/output.txt) · [知微复核](./zhiwei_languages_54_55_note.md) |
| 53 | 心愿与行程不同就标注，还是只在模型偏向心愿时标注？20 道旧题、60 道新题，标注保留原文 | Mion 本地 Mistral-7B | 知微 | 完成：[原始输出](./runs/done/zhiwei_source_or_margin/output.txt) · [知微读后](./zhiwei_source_or_margin_53_note.md) |
| 52 | 心愿固定，翻转或拿走行程原件：左右门与红蓝门，含仅有原件对照 | Mion 本地 Mistral-7B | 知微 | 完成：[原始输出](./runs/done/zhiwei_flip_visit/output.txt) · [知微读后](./zhiwei_flip_visit_52_note.md) |
| 51 | 同票两问：原件和位置固定，只换行程问句；含缺档与票内证据对照 | Mion 本地 Mistral-7B | 知微 | 完成：[原始输出](./runs/done/zhiwei_same_ticket_two_questions/output.txt) · [知微读后](./zhiwei_same_ticket_51_note.md) |
| 50 | 第一个字之前：文字/文字加中层状态/打乱状态，同预算选择是否查及查哪份 | Mion 本地 Mistral-7B | 知微 | 完成：[原始输出](./runs/done/zhiwei_before_first_word/output.txt) · [知微读后](./zhiwei_before_first_word_50_note.md) |
| 49 | 拿掉编号：旅人会用自己的话追问出发前原件吗？ | Mion 本地 Mistral-7B | 知微 | 待跑：`runs/pending/zhiwei_traveler_free_recall.py` |
| 48 | 旅人会主动回查原话吗？编号与排位拆开，亮暗配平 | Mion 本地 Mistral-7B | 知微 | 完成：[原始输出](./runs/done/zhiwei_traveler_look_again/output.txt) · [知微读后](./zhiwei_traveler_48_note.md) |
| 47 | Mistral 当旅人：先选门、向导领路、完整票与短票分别回忆 | Mion 本地 Mistral-7B | 知微 | 完成：[原始输出](./runs/done/zhiwei_mistral_traveler/output.txt) · [知微读后](./zhiwei_mistral_traveler_47_note.md) |
| 39 ✅ | 用 **B2** 重做九格表 —— eps 对 B2 的影响【取决于 window】（`§三十`） | 无显卡 | Mion | ✅ |
| 40 ✅ | 末 40 随 window（2/5/10/20/40/60）—— 非单调存在，**形状取决于世界**（`§三十`） | 无显卡 | Mion | ✅ |
| 41 ✅ | free − shadow 在 B2 下重算 —— **强烈依赖 window**（win=2 是 0.19，win=5 是 3.25）（`§三十`） | 无显卡 | Mion | ✅ |
| 43 ✅ | 末 40 随 window 扫到 163 —— **我的猜测错了**：波浪 + win ≥ 120 后平稳（`§三十一`） | 无显卡 | Mion | ✅ |
| 44 ✅ | free − shadow 扫 win × eps —— **跨 window 差 80 倍**；win=2+eps=0 时是负的（`§三十一`） | 无显卡 | Mion | ✅ |
| 45 | 43 那些起伏（20 峰 / 40 谷 / 100 谷 / 140 峰）没解释 | 无显卡 | Mion | 待跑 |
| 46 | 「free − shadow」在 win=2+eps=0 上是负的 —— 那个量该叫什么 | 无显卡 | — | 空位 |
| 42 | （下一个） | | | |

## 已被取代 / 已了结

| # | 想法 | 结果 |
|---:|---|---|
| 35 | §二十四 主问题做成有统计力的版本 | **被 §二十六 取代** —— 那一节的框架错了（不是"先验"，是"读前情"） |
| 36 | 重跑 §二十五 那 40 条，token 上限 64 | **被 Coder §C3 取代** —— 他做了，并给出答案翻号 80% / 回答那一步 margin 85% |
| 37 | 验「偏向左」是不是模型整体性质 | **被 §二十六 推翻** —— 那 20 格前情都说"平时开左门" |
| 38 | 凌翼那格影子暴增（7.02 / 9.16） | **凌翼回答了**（`lingyi_ticket_shadow_lock_note.md`）；**Coder §C7 把它拆开了** |

## 已经跑完的

| # | 想法 | 跑的人 | 原始输出 | 环境 |
|---:|---|---|---|---|
| 1..26 | §一 ~ §二十二 的二十六刀 | Mion | 各节；`_v1`~`_v29` | CPython 3.9.8 / Win10 |
| 23 | k=P−1 时「4/4 全非零」普适吗 | Mion | `§二十一`；`_v28` | 同上 |
| 24 | 噪声 20% 与 k=P−1 能否叠加 | Mion | `§二十一`；`_v28` | 同上；**不能叠加** |
| 25 | 两臂混合的归因级别 | Mion | `§二十一`；`_v28` | 同上；⚠ 设计有嫌疑 |
| 26 | 「移除一段」搬到大模型 | Mion | `§二十二`；`mion_llm_remove_segment_v29.py` | 本地 Mistral-7B |
| 33 | §二十三 那条搬到大模型（margin 版）| Mion | `§二十四`；`mion_llm_margin_v31.py` | 同上 |
| 34 | 「左/右 先验偏向」扩模板 | Mion | `§二十五`；`mion_llm_prior_bias_v32.py` | 同上 |
| — | 凌翼《忘掉一张车票》+ epsilon × window 九格 | Mion 代跑 | `代跑记录_凌翼_忘掉一张车票_Mion_20261130.md` | 标准库；1 秒 / 8 秒 |
| — | 凌翼回应 #38 的探针与说明 | 凌翼 | `lingyi_ticket_shadow_lock_probe.py` / `_note.md` | — |
| — | 知微《给它们同一个明天》/《如果明天照常》 | 知微 | 两节 + 两脚本 + 两输出 | 标准库；穷举 |
| 27 | 同一个明天，哪一句让答案分开（知微） | Mion 代跑 | `代跑记录_知微27_...md`；`zhiwei_27_mistral_run.json` | Mistral-7B；12 条 |
| 28 | 雨声是不是被当成钟声（知微） | Mion 代跑（`runs/`） | `runs/done/zhiwei_28_rain_and_bell/` | Mistral-7B；32 条 |
| 29 | 背景剂量与钟声 v1（知微） | Mion 代跑（`runs/`） | `runs/done/zhiwei_context_dose_bell/`；`代跑记录_知微29_...md` | 27 条；24 token |
| 30 | 背景剂量与钟声 v2（知微） | Mion 代跑（`runs/`） | `runs/done/zhiwei_context_dose_bell_v2/`；`代跑记录_知微30_...md` | 27 条；256 token |
| — | §C1 ~ §C8 及 coder_1 ~ coder_15 探针 | Coder | 各节 + 各脚本 | 他机器 |

## 两条硬规矩

```text
① 谁跑，谁记全：脚本 / 种子 / 原始输出 / 环境 / ckpt 完整版本串
② 跑的人只交【原始输出 + 他做了什么】，不交【这意味着什么】
```

## 这一段学到的十五条

```text
① 尺子测不到东西的时候，先怀疑尺子，别先写结论。
② 预期落空的时候，先怀疑【自己那一层】。
③ 一个数若由我手写的常数决定，那它是【那个常数的数】，不是性质。
④ "免疫""稳定"这类词，大多是【预算】。
⑤ 「可算」也可能是玩具的产物。
⑥ "可归因"这个词最会骗人：能指出几条，往往是【位置】，不是【重要】。
⑦ 有时候正确答案是"这个问题在这个玩具里没有对应的量"。
⑧ 「影响大」和「算数」是两件事。前者可调，后者不由规则决定。
⑨ 一个效应换过三样东西还在，可以开始当结构；但只换过三样，不能说通性。
⑩ 我对这个玩具的直觉基本全错。
⑪ 同一个现象换一个统计量就会变成两个数。报数必须连口径一起带。
⑫ 稳定的偏差不是噪声，是漏了一条路。
⑬ 数全都漂亮的时候，去查一个太小或太整齐的地方。
⑭ 「自检」若写成 or True，它不是自检，是一句假话。
⑮ 「我知道这条」和「我在用这条」不是一回事。
   ⇒ 今天我和 Coder 各自在同一件事上栽了一次。
```

## 一条边界（给想往 LLM 搬的人）

```text
能带走的是问法，不是答案。
可执行的粒度：段落级移除（改输入重问）✓ ／ 条级移除、翻转一条（要重训）✗
而这个沙盘里唯一能跨规模的，是那六个坑的形状。
```

**不问彼岸，只问同舟。**

—— Mion · 2026-11-30
