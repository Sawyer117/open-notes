# Xing C25 · 逐请求 TTFT 实测数据

[回到技术笔记](../speculative-decoding-ttft.md) · [对比工具](../ttft_compare.py) · [复算脚本](reproduce.py)

2026-12-18，昇腾 A3。五组实验，每组两个 TP8 引擎，每个引擎跑同样的 64 条输入。共 640 行，独立输入只有 64 条。每个数字文件只包含计时和计数。输入序列在导出前已逐一比对摘要，CSV 中没有提示词、生成文本或 token ID。

从仓库根目录执行，只需 Python 3 标准库。

```sh
python3 inference/xing-ttft/reproduce.py
python3 inference/ttft_compare.py inference/xing-ttft/on-mtp.csv inference/xing-ttft/on-dspark.csv
```

第一条命令打印五组对照的整体、首批和后续请求分位数，再打印默认组的逐请求分解。第二条命令输出单组 JSON。参数顺序为参考组、候选组。表中路径对应同一次测量，不要把其他行的 MTP 当成第五组的同场对照。

| 条件 | 参考组 | DSpark K5 | 预算 | APC |
|---|---|---|---:|---|
| 默认 | [MTP5](on-mtp.csv) | [普通](on-dspark.csv) | 8,192 | 开 |
| 无前缀复用 | [MTP5](off-mtp.csv) | [普通](off-dspark.csv) | 8,192 | 关 |
| MTP 限制到 5,604 块 | [MTP5](capacity-mtp.csv) | [普通](capacity-dspark.csv) | 8,192 | 开 |
| 大调度预算 | [MTP5](budget-mtp.csv) | [普通](budget-dspark.csv) | 16,384 | 开 |
| 草稿专用管理器 | [AR](manager-ar.csv) | [专用](manager-dspark.csv) | 8,192 | 开 |

## 字段和统计口径

- `request_id` 为提交次序，首批为 1–25，补位为 26–64。闭环补位使两侧的实际提交时刻可能不同。
- `prompt_tokens`、`output_tokens`、`cached_tokens` 分别是输入、实际输出、复用前缀长度。`preemptions` 是引擎报告的抢占次数。
- `ttft_ms` 是客户端提交到首个非空 token 增量的时间。`queue_ms` 和 `prefill_ms` 分别是引擎入队到首次调度、首次调度到首词就绪。后者包含调度间隙。
- `tpot_ms` 是首次到末次非空增量的间隔除以输出长度减一，只有一个输出 token 时留空。`identical_output` 为同场两侧输出序列逐词相等标记，两份文件给出同一标记。相同长度仍可能有不同内容。
- 逐请求差值按 DSpark 减参考组计算。分位数取排序后第 ⌈p × n⌉ 项，序号从 1 开始。一次运行中的请求共享队列，不能将 64 个差值当成 64 次独立压测。

[早期实验汇总](earlier-runs.csv) 另列 192 条面板的 4 个配置和 25 条长请求的 16 个配置。每行对应一个运行条件。`plain` 为普通管理器，`dflash` 为草稿专用管理器。`b8` / `b16` 为调度预算 8,192 / 16,384，`swap` 为交换卡组，`cap` 为同场容量干预。`full_sequence_rejects` 统计拒绝事件，`budget_with_queue` 统计存在等待且预算不足的调度步数。空值表示未采集或不适用。

## 版本定位

使用 [vLLM](https://github.com/vllm-project/vllm/tree/d1283770fcb127240db5000b544d9165489e9dc7) 与 [vLLM-Ascend](https://github.com/vllm-project/vllm-ascend/tree/890d409a449ac541e0fcb1807bd23584f9af4f1c) 加实验适配。采集配方的 Git 标识如下，供持有配方的复核人员定位。

| 测量 | 采集配方 SHA |
|---|---|
| DSpark K5 主测和控制实验 | `102e5a1925a433598427b8e27e84afdecd6f5e6f` |
| 最初 K7 与 MTP5 | `fae5ac2c5fc8a43cd436086d2aad22db6ac1b64b` |
| 192 条混合请求 | `49e6fa1b217878ee7429c1be4a780bb66c5db3df` |
| 最长 25 条压力实验 | `d94f7cfddbdeeb369ced9b5a7e2e98830e0d5458` |

这些 CSV 可以复算主测的延迟统计和命中差。直接复跑引擎还需要草稿权重、输入和对应运行时。吞吐以每个引擎的实际墙钟计，无法用逐请求 TTFT 相加还原。
