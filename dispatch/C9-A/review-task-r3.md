# C9-A 第 3 轮只读复审

请只读核对以下两处改动和已有测试输出。

- `docs/capability-baseline.json` 的 `ratchet.total` 从 391 更新为 393，与已有 `items` 长度相等。C8-C 为 `portability` 和 `prd` 各追加一个 `--now`，由 `REQ-84` 认领。
- `tests/test_code_capability_trace.py` 的 `FROZEN_BASELINE_DIGEST` 更新为 `447a39bde74b24a1c62620fd9c71c78053184e5595ee6a5a38a9dd5da0aa2ffb`，即现有 `items` 的 `content_hash`，并补记 C8-C 来源。
- 请确认冻结测试仍断言原始 `items` 的摘要等于硬编码常量，并且追加 `code:E_SNEAKED` 后的摘要与常量不等。请据此判断冻结校验是否被放宽。
- 测试证据见 `run/15-trace-before.out` 与 `run/15-trace-after.out`。全工作区的差异包含前两轮改动。

请列出发现的 P0/P1/P2、文件行与依据。若无问题，请给出 `pass`。
