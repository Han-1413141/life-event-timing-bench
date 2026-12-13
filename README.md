# 人生事件定年 AI 基准集

**一位 1972 年出生的男性，在哪一年结婚？** 2011 年赛事的 `Q012` 给出了五个年份。模型分两次作答，一次看八字，一次看紫微斗数。每次选出一个年份，再与赛事公布的答案核对。

![赛事原题 Q012，五个候选年份及对应周岁范围。1992 年 19 至 20 岁，1995 年 22 至 23 岁，1996 年 23 至 24 岁，1997 年 24 至 25 岁，1999 年 26 至 27 岁](assets/overview.svg)

[26 道题的清单](data/timing.json) · [出生时辰与选题](docs/clock.md) · [评分与配对比较](docs/evaluation.md) · [命理赛事主库](https://github.com/Han-1413141/mingli-paired-bench)

同一年里，生日前后相差一岁。题面把两种可能都列出来，避免把年份硬换算成一个周岁。原题对时间另有限定时，出卷也保留原意。例如 `Q143` 的一个选项限定在「2003 年立秋前」，`Q513` 则直接选择年龄段。

## 这 26 题如何比较

| 选题与计分 | 具体做法 |
| --- | --- |
| 10 届赛事，15 个命例 | 从[国内主卷 94 题](https://github.com/Han-1413141/mingli-paired-bench/blob/main/docs/china-time.md)中选出 26 道迁居、婚育和亲属变故等定年题。每例原文都写明地支时辰 |
| 25 道年份或年份区间，1 道年龄段 | 21 题沿用原题干和选项，5 题去掉指定术数的提示。两组共用出生年、性别、背景、候选项及其顺序 |
| 20 道四选一，6 道五选一 | 每题只有一个认可答案。逐题均匀随机选择的期望为 `20/4 + 6/5 = 6.2` 题，约 **23.85%** |
| 每组分母都是 26 | 每题一分，未答、弃答与无效作答均不得分。一位命主可能有多题，分析两组差异时按命例分组 |

## 本地出卷

只想核对题量时，在本仓库运行 `python -X utf8 bench.py list` 即可，无需安装排盘工具。

完整出卷需要[主库](https://github.com/Han-1413141/mingli-paired-bench)与本仓库放在同一父目录中。按[主库安装说明](https://github.com/Han-1413141/mingli-paired-bench/blob/main/docs/quickstart.md)安装 Python、Node.js 依赖，执行到 `mingli_paired.build` 完成，然后回到本仓库，用同一个 Python 环境运行。

```sh
python -X utf8 bench.py prepare --root ../mingli-local/work --node-dir ../mingli-paired-bench --out local/timing
python -X utf8 bench.py check local/timing/bazi
python -X utf8 bench.py check local/timing/ziwei
```

依次打开 `local/timing/bazi/packets/Q012.json` 和 `local/timing/ziwei/packets/Q012.json`。每次新开会话，只发其中一份。上图按年份展示候选项，正式试卷会调整选项顺序。两套卷使用各自的 `form_id`，保存答卷后可[逐卷评分和比较](docs/evaluation.md)。

已在主库用 `--paper timing` 出过卷时，可以直接使用现有目录。这个专项与主卷共享题号和答案，汇总题数时只计一次。[旧年龄卷的取舍](docs/clock.md#旧年龄卷为何撤下) · [五术 AI 基准集](https://github.com/Han-1413141/five-arts-bench)
