# DRW-0064/T01 HostReview 输入超限裁决：缩减 diff 上下文，不缩减评审范围

## 结论

复核派工 `D-4472ef3dbc3746cea8e3075b5fea5522` / run `82fbed6fc98143438aa4adbc1f842f9e` 在 seq 2131 以 `propose_pending` 结束。官方 HostReview 再次返回 `status=failed`、`report=null`，首路 codex 报 `terminal_state_unverifiable / turn/start`。

督导按操作员纠正改查命令与请求体，已复现根因：Codist 实际评审提示词为 **1,066,728 字符**，Codex `turn/start` 上限为 **1,048,576 字符**，超出 **18,152 字符**。同一直接可执行文件、同一参数下，小提示词退出 0；同尺寸最小载荷稳定退出 1，完整 stderr 为 `Input exceeds the maximum length of 1048576 characters`。因此不是通道连通性、额度或模型故障，而是评审输入超过命令入口上限。

## 授权与身份

- 操作员授权：`operator@2026-12-09T18:36:40+08:00:t01-second-bounded-repair#DRW-0064/T01`。
- 唤醒包 SHA-256：`c5bf972794ba978f11f1587ed435f29ace1ecdcd275217c41d676f289743ac3b`，已校验。
- 终态信封 SHA-256：`ac7b754e32ca6f1b072aa97fc5fa4b9b070bdb80fc26b47932ac5ebe0622be8c`。
- 终态提案：`terminal:28616daff76574cada9a1b4521f9a4d449a7a9d0fa3e895dc7004c2221db5c63`。

## 复现证据

诊断目录：`run/t01-review-command-probe-20261209/`。

1. `actual-review-prompt.txt`：通过拦截官方 `review.run` 的通道执行点、未调用模型取得真实提示词；1,066,728 B，SHA-256 `4ee29a383459f4dd6dff3ff84aaad1b7910ff0ceb72732491fee85f4ff37edc6`，无 NUL/CR，单行 JSON 快照 1,057,739 字符。
2. `small-direct-stderr.log` 与 `small-direct-output.json`：官方 `_direct_executable` 解析出的 codex.exe，同参数小提示词 exit 0，输出 `{"probe":true}`。
3. `size-probe-stderr.log`：同尺寸载荷 exit 1，明确 `max_chars=1048576, actual_chars=1066728`。
4. 失败评审请求/回执身份与哈希均匹配；没有正式报告，不能把失败回执当评审结论。

## 裁决与边界

- 批准将累计 `task.diff` 的 unified-diff 上下文从默认 3 行降为 1 行，保留全部 27 个路径、全部改动行与全部 hunk；只减少未改上下文行，不删文件、不改源码/测试、不改变 bundle 的 27 路径范围或基线 `2246982d`。
- 实测上下文 3→1 时 diff 从 1,017,751 B 降为 934,371 B，减少 83,380 B；预计完整提示词约 983k 字符，低于 1,048,576 上限并留余量。重建后必须再次捕获真实提示词核验字符数，未低于上限不得派工。
- 只改督导运行目录的重建脚本、累计 diff/bundle、guidance、裁决与状态记录；不改生产代码、测试、收据历史、图纸、PRD、ARCH 或 Git。
- 归档本次失败请求/回执/桥状态后续派一次零改动官方 HostReview，保持原 `agy / gemini-4-neon-xhigh / xhigh` worker 通道与官方评审梯子，复用已验哈希证据。
- 若修正后仍出现同一超限或新的通道启动故障，停止原样重试并留痕；若正式报告出现新问题、旧项复发或不收敛，按操作员规则转 codex `gpt-6.2-astra` 只读独立调查。
- T01 仍未受理；PR #6 未更新、不合并；T02 未授权。正式 accepted 后才立即精确提交、push 并更新 PR #6。
