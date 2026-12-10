# DRW-0064/T01 官方复核桥失败裁决：保留原通道，仅重试评审入口

## 结论

官方复核派工 `D-1b3ca1cf84ec482ca0d278a30bd10a12` / run `545559cbdf3d43468b65e4e19b0f3a86` 已在 seq 2126 以 `propose_pending` 结束。worker 按指引保持进程存活并完成唯一一次 HostReview 请求；宿主桥约 18m37s 后返回 `status=failed`、`report=null`，两路评审通道均未提供结构化作答，首路 `codex/openai/gpt-6.2-sol` 报 `terminal_state_unverifiable / turn/start`。

这是评审通道启动故障，不是生产代码 finding，也不是正式评审失败；没有正式报告可供验收。当前 27 路径累计包、diff、源码/测试与全部本地证据均未改变。

## 授权与身份

- 操作员授权：`operator@2026-12-09T18:36:40+08:00:t01-second-bounded-repair#DRW-0064/T01`。
- 唤醒包 SHA-256：`b3b59ff204c684c1db2709f456ec5b7394cadf7626fff24bb75745f5bc58eba0`，已逐字校验。
- 终态信封 SHA-256：`6270c87534897a3e2fc5748b745f2a5e237c7d5007a22a4aaba619a50ceed7fb`。
- 终态提案：`terminal:39e0afc8a756c5621e3dd4d3a29622443004ee04fd10a0f3c1e61db12ca1092d`。

## 核验事实

1. 评审请求 164 B / `e63ca685…d0b72`，回执 1,119 B / `31bd1744…771f`；请求与回执的 task、dispatch_id、run_id、round=1、request_sha256 全部匹配。
2. 回执 `ok=false`、`status=failed`、`exit_code=2`、`code=E_FIELD_MISSING`、`reason=input_incomplete`、`report=null`；没有 `reviews/D-1b3ca1cf84ec482ca0d278a30bd10a12.json`，不得把失败回执当评审结论。
3. worker 的 `blocked.md`、`report.md`、`receipt.md` 第八节与 `terminal.json` 均如实记录桥失败；没有改码、没有重复请求、没有手工补报告或写 Git。
4. 累计包仍为 27 路径，SHA-256 `54bb4ec226f76ec100973cdfbf9d3d064552c01602a22dec19218ff37a64e8d5`；diff 为 `ee3c1f6d59ef1e80479f0bbf075ed019e821539c813e45d7ef212c06157d6c48`。独立范围复核 `changed_count=27/27`。
5. worker 已复跑 C-02–C-08、第二轮四类、旧六项、25×4 矩阵、隐藏裁决反例、AST、架构、棘轮与规则检查；两条已知基线红均逐 ID 对照，无新增回归。

## 裁决与边界

- 批准把失败请求、回执与桥状态原字节归档，随后以同一第二轮授权续派**一次**零改动官方复核 attempt，保持原 `agy / gemini-4-neon-xhigh / xhigh` worker 通道与官方评审梯子，不换 codex 调查、不另起手工评审。
- 复用 run `545559cb…` 已落盘且逐项验哈希的证据，避免重复静态调查与重复套件；只复核 27 路径包、证据身份和官方 HostReview 必需门禁。宿主桥自身的安全快照与 live gate 核验不得绕过。
- 新 attempt 仍只请求一次官方 HostReview，并保持受管 worker 存活至绑定本次身份的终态回执；不得重放旧请求，不得伪造 `completed` 或补造报告。
- 若同一 `turn/start` 故障再次发生，停止原样重试并留痕；不得为通道故障盲改生产代码，也不得把 T01 直接受理。此时只处理评审入口故障，T01 仍保持未受理。
- 若正式报告出现新问题、旧项复发或不收敛，按操作员既定规则停止盲补，转 codex `gpt-6.2-astra` 只读独立调查。
- 本轮不改源码、测试、收据历史、图纸、PRD、ARCH 或 Git，不推进 T02。正式 `task.accepted` 后才立即精确提交、push 并更新 PR #6；云端报告缺失或 SHA 未对齐只阻断合并。
