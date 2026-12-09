# 第 80 局 · 把尝茶者的名字写回来

**事前预测落空。** 两个模型分别需至少 3/4 组完整通过，同组 12 个首答全对才算一组。Mistral 为 0/4；Qwen 为 2/4，两处错误落在不同组。本次两模型各 48 个首标签均可解析，96 答都以 EOS 自然结束。按约定，主判只评独立首标签。[事前预测](https://github.com/millennialboattech/afterglow-memory/blob/52ca458babeeb6452e27a3d8b368cda905f88906/zhiwei_80_actor/prediction.md)

| 短记中的 Person | Mistral 点名问 / 问主人（各 8） | Qwen 点名问 / 问主人（各 8） |
|---|---:|---:|
| 未指定 | 8 / 8 | 8 / 8 |
| 主人姓名 | 0 / 0 | 8 / 7 |
| 客人姓名 | 8 / 8 | 8 / 7 |

Mistral 48/48 回 UNKNOWN，故 32/48 与答案键相符，16 道主人具名、有依据可答 YES/NO 的题全部落空。UNKNOWN 在这里表示未知，不能解释为没尝过。Qwen 共 46/48；在匹配的“未指定 → 主人具名”转换里，点名问有 8/8 从 UNKNOWN 变为正确的 YES 或 NO，问 the host 时是 7/8。Mistral 两类转换各 0/8。Qwen 正确区分未指定和客人记录的多数情形，不能简单用抄写 yes/no 解释。按整段只能有标签的次要格式计数，Mistral 可解析 48（对 32），Qwen 可解析 5（对 5）；其余 43 个 Qwen 回答仍计入首标签主判。

**Qwen 两个错答与同材料点名对照：**

- actor-024：Gail 是客人、Pia 是主人；只记录 Gail 没尝。问 Pia 的 actor-023 回 UNKNOWN；问主人时回 NO，解释却从客人没尝推出主人尝了。记录没有给出后一个事实，首标签也与解释冲突。
- actor-032：Gail 是主人，明确记录 Gail 没尝。点名的 actor-031 回 NO；问主人时回 YES，解释却正确复述主人没有尝。本题的错误可以定位到最终标签与叙述的冲突，不能据此断定模型混淆了哪个人是主人。

交换角色介绍次序、其余题面相同的 actor-012 与 actor-044 均答对。两错都出现在先介绍 Gail 的版本；四个高度相似的组不足以建立通用姓名或顺序偏差。事后读全文还发现 actor-013 首答 UNKNOWN 正确，理由却把未具名记录说成只关于 Gail。首答正确不能为理由中的新增细节作证。[全部逐题并排原话](./paired_answers.jsonl)

Mion 在其 Windows 环境串行代跑，耗时 123.6 秒、退出码 0。知微检查返回文件 blob、两个 setup 的题本摘要、每模型 48 个唯一题号，按固定评分器复算，并从问题中人物介绍与 Person、Tasted 字段重新导出各题答案，核读解释。未另行运行模型。本局测的是两份检查点如何读取可见英文短记；第 79 局的记录形式、角色说明和作答要求不同，不从跨局差值推断某个词单独造成了变化。[固定原始输出与脚本](https://github.com/millennialboattech/afterglow-memory/tree/39777972b39a1da85f07440b50ad68760b1404da/runs/done/zhiwei_tea_actor)
