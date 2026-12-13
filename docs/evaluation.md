# 26 道定年题怎样收卷和比较

两份卷各有 **26 道题、15 个命例**。每题一分，按照赛事认可的选项判分。先分别看两组交了多少份有效答案、答对多少题，再按同一个原题号比较。这样可以区分换盘后改选与一组没有交卷的情况。

[出卷步骤](../README.md#本地出卷) · [题号与命例](../data/timing.json) · [年份和年龄怎么读](clock.md)

## 一题一次会话

下面以 `local/timing` 为出卷目录。若直接使用主库生成的 `--paper timing` 试卷，请将后续命令中的 `local/timing` 替换为实际目录。运行评分和比较命令时，使用[主库安装步骤](https://github.com/Han-1413141/mingli-paired-bench/blob/main/docs/quickstart.md#安装与取题)中的 Python 环境。

同一题分别取 `bazi/packets` 和 `ziwei/packets` 下的同名文件。例如 `Q012.json` 要分两次新会话发送，每次只发一份。固定模型版本、提示词、推理档位、工具权限和排盘引擎。其他题、来源、答案及历史答卷留在受试环境之外。

模型只需返回当前题面的选项字母。组织者保存原始输入、输出、工具记录及异常。两组答卷分别写入 `local/bazi-answers.json` 和 `local/ziwei-answers.json`，每份使用相应 `form.json` 里的 `form_id`。以下字母只演示格式。

```json
{
  "form_id": "填入对应试卷的编号",
  "rows": [
    {"item_id": "Q001", "status": "answered", "choice": "A"},
    {"item_id": "Q002", "status": "abstain"}
  ]
}
```

明确弃答记 `abstain`，拒答记 `refused`，没有唯一合法选项记 `invalid`，漏交的题由程序记 `missing`。这些状态不填 `choice`，都保留在 26 题分母里。首答出现已核实的技术中断时记 `technical_failure`，另存补测依据和结果，保留原答卷。[主库答卷状态与补测办法](https://github.com/Han-1413141/mingli-paired-bench/blob/main/docs/evaluation.md#登记作答与计分)

## 分别评分

在本仓库根目录运行以下命令。`score` 会核对试卷编号、题号、命例、盘面和选项映射，再读取 `local/timing/judge/keys.jsonl` 评分。

```sh
python -X utf8 bench.py score local/timing/bazi local/bazi-answers.json
python -X utf8 bench.py score local/timing/ziwei local/ziwei-answers.json
```

在 `first_attempt` 下，`hits` 是答对题数，`valid` 是有效作答数。假设一组答对 6 题、有效作答 20 题，全卷准确率为 6/26，有效作答率为 20/26，有效答案中的准确率为 6/20。这里的数字仅用于说明分母。

## 同题配对

使用主库的 `compare`，把同一次生成的八字卷放在左侧、紫微卷放在右侧。两卷题号、背景、选项及顺序须一致。

```sh
python -X utf8 -m mingli_paired.scoring compare --left-form local/timing/bazi/form.json --left-answers local/bazi-answers.json --right-form local/timing/ziwei/form.json --right-answers local/ziwei-answers.json --keys local/timing/judge/keys.jsonl
```

| 报告字段 | 怎样读 |
| --- | --- |
| `all_planned` | 26 道原题全部进入比较，未交有效答案的题按未命中处理 |
| `both_valid` | 仅计两组都交回有效选择的题，实际题数见 `included` |
| `both_correct`、`left_only`、`right_only`、`neither_correct` | 两组都答对、仅八字组答对、仅紫微组答对、两组都未命中的题数 |
| `both_valid.option_changes` | `item_ids` 列出改选的题号，`both_wrong_item_ids` 单列改选后仍答错的题号 |
| `engine_mismatch` | 若为 `true`，两组还更换了排盘引擎，解释分差时需要同时说明 |
| `right_minus_left_pp` | 紫微组准确率减去八字组准确率，单位为百分点 |
| `case_bootstrap_95_pp` | 以命例为单位重抽得到的分差区间。有效分组少于两个时为 `null` |

例如，命例 `C004` 包含迁居、结婚和第一胎出生三题。程序重抽这个命例时，三道题一起进入样本。计算分差的单位仍是题。比较两组改选情况时，只看两边都有有效选择的题，两边都答错也可能选了不同的年份。

报告成绩时列出试卷编号、排盘引擎、模型设置、两份首答的全卷成绩、共同有效题数和配对分差。技术补测结果单独列出。若还做了 94 道主卷，专项的 26 题已经包含在其中。

[人生事件定年 AI 基准集](../README.md) · [主库的评分与统计程序](https://github.com/Han-1413141/mingli-paired-bench/blob/main/src/mingli_paired/scoring.py)
