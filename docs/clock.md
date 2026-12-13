# 加上出生时辰，能把年龄估得更准吗？

同一批法国档案的 305 人，每人只问一件已经发生的事。给模型提供出生年和性别，依次比较不提供时辰、给出时支、给出时柱三种输入。例题要求填写一个整数，没有选项。时支只给一个地支，时柱再加一个天干。两种输入都没有完整的四柱和大运，分数只衡量这部分信息带来的变化。

## 为什么默认用 93 道测试题

305 人中有些人出生年、性别、事件相同。去掉时柱后，模型收到的内容会一字不差。原卷按人分成开发 53 人和测试 252 人，没有重复人物，却有 28 种同样的基础题面同时出现在两边，涉及 159 人。

现在先按实际题干和可见资料分组。118 组中，61 组只有一人，另外 57 组有 2 至 12 人。每组所有人进入同一卷，开发卷与测试卷的重复题面降到 0。再按固定散列顺序从每组取一人，得到默认的独立题面卷。选择时不读取答案、出生时柱或模型得分。

| 卷别 | 开发 | 测试 | 适合回答的问题 |
| --- | ---: | ---: | --- |
| 每组一人 `unique` | 25 人 | 93 人 | 基础题面各出现一次时，补充时辰信息有多大影响 |
| 全体人物 `full` | 72 人 | 233 人 | 相同基础题面可能对应不同年龄时，个人信息能否区分结果 |

试卷使用公开历史材料，且原题答案已能在线查阅。它适合复现实验和检查输入的影响。对外报告时请注明是公开回放，历史作答不能直接当作从未接触过资料的盲测结果。

## 先在本机试一次

在仓库根目录使用 Python 3.11 或更高版本，全程离线，无需 API 密钥。以下命令出三份各 93 题的试卷，并重放无钟时程序的已有预测。目录有内容时请换一个新目录名。

```sh
python -X utf8 bench.py paper local/test
python -X utf8 bench.py baseline
python -X utf8 bench.py paper local/dev --fold dev
python -X utf8 bench.py paper local/full --panel full
python -X utf8 bench.py inventory --out local/inventory.json
```

`local/test` 中有 `plan.json` 和三份 JSONL 题单。`no_clock` 只含共同信息，`branch` 另给时支，`pillar` 另给时柱。试卷按不同顺序排列。跑模型时逐行将 `input` 单独发给新会话。`unit` 用于本地配对，保留在主持程序中。不要把题库目录、答案文件或其他题目的内容传入会话。

先保留完整原始输入输出，再把模型的结果按下列约定转换成每行一个 JSON 对象。将示意的单元号替换为本卷真实的 `unit`。

```jsonl
{"unit":"该题的单元号","value":42}
{"unit":"明确弃答的单元号","abstain":true}
{"unit":"接口超时的单元号","failure":"timeout"}
```

`value` 仅接受 0 至 130 之间的整数。失败可填 `timeout`、`filtered`、`unknown`、`transport`、`invalid`。没有交回的题计为 `missing`。同一单元提交两遍、串卷和题面被改动都会中止评分。首轮和补答各留一份文件。

```sh
python -X utf8 bench.py score local/test no_clock local/base.jsonl --out local/base-results.json
python -X utf8 bench.py compare local/test no_clock local/base.jsonl pillar local/hour.jsonl --out local/paired.json
```

`compare` 先分别给出两组的应答数、有效数、缺答原因、完全命中率和误差。差值只取两组都交回有效答案的同一人，用右组绝对误差减左组绝对误差，**负值表示右组更准**。逐人平均与各基础题面等权的平均分别报告。按共同有效的题面组进行 5,000 次有放回抽样，给出组均值差的 95% 百分位区间。共同有效组不足两组，区间留空。

## 已有的程序对照

程序只使用同类事件的独立校准样本、性别和出生年代。128 位校准者均未进入 305 人的题卷。[上游选择和校准方法](https://github.com/Han-1413141/mingli-paired-bench/blob/6e5eb41548114fb38d78b79c4622a0162e049d99/docs/thousand-archive-v1.1.md)

| 事件 | 全卷人数 | 每组一人测试卷 | 该测试卷平均绝对误差 |
| --- | ---: | ---: | ---: |
| 首次当选法国众议员的任期开始 | 44 | 23 | 10.09 岁 |
| 当选法兰西学术院院士 | 27 | 19 | 11.21 岁 |
| 首次代表法国参加夏季奥运田径比赛 | 29 | 17 | 2.76 岁 |
| 实满 40 岁后去世的年龄 | 205 | 34 | 9.00 岁 |
| 合计 | 305 | 93 | 8.58 岁 |

93 题的程序对照恰好命中 3 题。全体人物版 233 道测试题按人平均误差 8.24 岁，按相同题面等权平均 8.59 岁。不同事件的年龄分布相差很大，比较模型时要同时看各事件的分项。[完整指标和分组记录](../reports/clock-v1.json)

## 时刻换算与限制

- 默认采用地方平太阳时，子初换日。换算须先核对历史时制和市镇位置。直接用原始民用钟面会有 68 人落在不同的时支。参考[时制与排盘](https://github.com/Han-1413141/mingli-paired-bench/blob/6e5eb41548114fb38d78b79c4622a0162e049d99/docs/archive-chinese.md)。
- 原钟面有 220 个整点、57 个半点、28 个其他分钟。改为真太阳时会有 25 人更换时支。将钟时分别移动正负 15 分钟，92 人在两个端点的时支不同，包含上述 25 人。`--cohort stable --panel full --fold all` 选出两项检查中时支都稳定的 213 人。
- 另有[14 份巴黎出生登记](registers.md)按原文精度读过原页。`--cohort verified --panel full --fold all` 只保留这 14 人。另有[里昂的两份补充记录](registers.md#里昂的两份补充记录)，不改变第一版分组。只写到小时的原文按小时核对。
- `--domain career` 只取三类职业经历，`--domain lifespan` 只取寿命题。先按条件筛人，再在每组内选一人。子集与主卷重合，不能相加。

## 原始资料和重建

[题面与时柱](../data/clock/forms.jsonl)　·　[周岁与历史程序预测](../data/clock/reference.jsonl)　·　[来源指纹](../data/clock/manifest.json)　·　[主持人重建脚本](../tools/prepare_clock.py)

生日资料出自 [Open Gauquelin Data](https://opengauquelin.org/about)，由 Thierry Graff 维护，资料采集者包括 Michel Gauquelin、Françoise Gauquelin 和 Arno Müller。本版选取出生年、性别、派生时柱与时刻敏感性，未收录完整出生日期、姓名、坐标和整张命盘，相关派生表沿用 [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)。周岁和事件结果采用[上游公开研究表](https://github.com/Han-1413141/mingli-paired-bench/tree/6e5eb41548114fb38d78b79c4622a0162e049d99/data/raw/archive-and-other-sources)。[原始来源和事件筛选](https://github.com/Han-1413141/mingli-paired-bench/blob/6e5eb41548114fb38d78b79c4622a0162e049d99/docs/thousand-archive-v1.1.md)列出了法国死亡登记、议会、学术院和田径赛事的证据。

公开文件足以复现分卷、程序对照和评分。从原始钟面重建时柱需要相应的受限档案快照。`tools/prepare_clock.py` 逐项匹配输入指纹，核对地方平太阳时对应的时支与当日日干对应的时干。重建时会保留前版已核对的 5 页和本版新增的 9 页。
