# 出生时辰与档案周岁 · Birth Hour Bench

同一个人的资料，只给出生年和性别，再加上时支，或再给出完整时柱，AI 能不能更准确地估计他第一次当选议员、成为院士或参加奥运会时的年龄？

这套公开回放卷收录 305 人，每人只问一件有原始记录的事。其中 100 人问职业事件，205 人问已登记的寿命。答案都是已经满的周岁，不设选择项。可按事件分别出题。

**[看题目与方法](docs/clock.md)　·　[核对出生登记](docs/registers.md)　·　[查看各组误差](reports/clock-v1.json)**

## 试一份卷

在仓库根目录运行下面两条命令。Python 3.11 及以上即可，不联网，不发送模型请求。

```sh
python -X utf8 bench.py paper local/test
python -X utf8 bench.py baseline
```

第一条命令在 `local/test` 写入三份试卷。每份 93 道题，问题完全对应。给模型看每行的 `input`，把返回的整数和 `unit` 配对后，用 [score 和 compare](docs/clock.md#先在本机试一次) 计分。

第二条命令重放已有的无时辰程序预测。这个程序按同类事件、出生年代和性别，从独立的 128 人资料里取年龄中位数。默认测试卷的平均绝对误差为 **8.58 岁**，完全命中 3/93。这一成绩供模型对照。

| 试卷 | 开发 | 测试 | 说明 |
| --- | ---: | ---: | --- |
| 每种基础题面只取一人 | 25 | 93 | 默认，用于避免重复题面影响成绩 |
| 全体人物 | 72 | 233 | 同样题面的人进同一卷，分别报告按人和按题面计算的误差 |

为什么 305 人只有 118 种题面？同一性别、同年出生的两个人，如果所问事件相同，去掉时辰后模型看到的材料可能完全相同。旧版有 28 种题面同时出现在开发卷和测试卷。这里先按题面分组再划分，两卷不再共享同一基础题面。

## 数据和来源

[匿名题面与时柱](data/clock/forms.jsonl) · [判分表](data/clock/reference.jsonl) · [版本及校验值](data/clock/manifest.json) · [分组与估计方法](docs/evaluation.md)

本卷沿用[命理同题测评](https://github.com/Han-1413141/mingli-paired-bench)千题卷中的档案人物。它单独检验时辰信息，与完整命盘测试分开。出生资料来自 Open Gauquelin Data，派生表按 [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) 共享。[资料署名、使用范围和重建说明](docs/clock.md#原始资料和重建)列在数据说明中。

[五术基准集总目录](https://github.com/Han-1413141/five-arts-bench)
