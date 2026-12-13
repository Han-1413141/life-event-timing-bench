# 答卷格式与评分

一题一次独立会话，按屏幕上的选项字母回答。固定模型版本与推理档位，保留提示词、原始输出、工具记录及失败状态。相同命盘的其他问题、答案文件和历史答卷不得放入本次会话。

将相应 `form.json` 的 `form_id` 填入答卷。下面的字母只演示格式。

```json
{"form_id":"本卷编号","rows":[{"item_id":"Q001","status":"answered","choice":"A"},{"item_id":"Q002","status":"abstain"}]}
```

```shell
python bench.py score local/timing/bazi local/bazi-answers.json
python bench.py score local/timing/ziwei local/ziwei-answers.json
```

程序会检查题号、盘面、试卷编号和选项映射。每题一分。主分母为 26，缺答、无效或弃答不得分，同时列出有效作答数量。25 道题按公历年份或年份区间选择，Q513 的选项直接用年龄段。命盘只有 15 份，统计比较按命例分组。不同版本的历史成绩不折算到这份卷上。

[返回首页](../README.md)
