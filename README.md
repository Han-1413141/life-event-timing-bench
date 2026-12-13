# 命理 AI 基准集 · 人生大事发生在哪一年？

给 AI 一张命盘和几个候选年份，它能选出当事人结婚、迁居或生育的那一年吗？

这份试卷从[全种类 AI 命理基准集](https://github.com/Han-1413141/mingli-paired-bench)的 94 道主卷题里选出 **26 道时间判断题，涉及 15 个命例**。原题都写明了出生时辰。模型每次回答一个问题，八字、紫微斗数各做一遍。用当届比赛公布的答案判分。

## 一道真题

2011 年比赛的 Q012 问一位 1972 年出生的男性在哪一年结婚。除了命盘，模型还能看到候选年份和当年的周岁范围。

| 公历年份 | 1992 | 1995 | 1996 | 1997 | 1999 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 当年可能的周岁 | 19–20 | 22–23 | 23–24 | 24–25 | 26–27 |

出卷后打开 `bazi/packets/Q012.json` 或 `ziwei/packets/Q012.json` 就能看到完整输入。这里举例的年份按时间排列，正式试卷会均衡调整选项顺序。

## 自己试跑

在本仓库运行 `python bench.py list` 可离线查看各届题量。[题号与版本清单](data/timing.json)只有索引，不附个人出生档案。完整题文和命盘从固定版本的原赛事资料在本地重建。

在本仓库的上一级目录下载[主项目](https://github.com/Han-1413141/mingli-paired-bench)，将两个仓库放在一起。先按[主项目的安装说明](https://github.com/Han-1413141/mingli-paired-bench/blob/main/docs/quickstart.md)装好 Python 和 Node.js 依赖，完成 `mingli_paired.build` 那一步。然后回到本仓库运行以下命令。

```shell
python bench.py prepare --root ../mingli-local/work --node-dir ../mingli-paired-bench --out local/timing
python bench.py check local/timing/bazi
python bench.py check local/timing/ziwei
```

如果已在主项目用 `--paper timing` 生成过试卷，可直接检查和评分。每次只把一个题目文件交给模型。两份卷的文件名相同，但各自有独立的答卷编号。

[答卷格式与评分](docs/evaluation.md) · [选题依据](docs/clock.md) · [五术 AI 基准集总目录](https://github.com/Han-1413141/five-arts-bench)
