# Open Notes

公开技术随笔、实测数据和复算工具。

## LLM 推理

**[Xing4.0-29B-A4B 上的首词延迟：DSpark、MTP 与前缀缓存](inference/speculative-decoding-ttft.md)**

在昇腾 A3 上，两条长请求少命中了 75,008 个 token，为什么后面一条短请求也晚了 12.53 秒？从同一批 64 条请求的逐条计时查起，再用冷热前缀和容量干预复核。

[五组 K5 对照](inference/speculative-decoding-ttft.md#matched) · [滑窗管理器](inference/speculative-decoding-ttft.md#manager) · [192 条与长请求压力测试](inference/speculative-decoding-ttft.md#earlier) · [CSV 与复算脚本](inference/xing-ttft/) · [Agent 排查任务](inference/speculative-decoding-ttft.md#handoff)
