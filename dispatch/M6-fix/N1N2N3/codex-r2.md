结论：**首轮三项已修复；本轮仍有 P1 × 1，未发现其他 P0/P2。**

- **P1：covers 出口仍接受明确不执行测试的命令。**  
  [drawing_selfproof.py:342](/F:/codist/src/codist/drawing_selfproof.py:342) 只核对归一化后的运行器名，未检查运行模式。例如：
  ```text
  invoke: {python} -m codist.ledger rotate
  e2e: {"cmd":"{python} -m unittest --help","expect_exit":0,"covers":"codist.ledger"}
  ```
  静态追踪会进入 [drawing_selfproof.py:390](/F:/codist/src/codist/drawing_selfproof.py:390)，仅产生 `W_E2E_COVERS_DECLARED`。但该命令打印帮助后退出 0，不执行任何测试；pytest 的 `--help`、`--version`、`--collect-only` 同类。这是可确定的空证据，不属于“测试内容覆盖程度需人工确认”的限制。新增测试尚未锁定这些反例。  
  **建议修法：** 仅在 covers 新出口拒绝不执行测试的运行模式，补普通入口和引用入口的反例，并保留真实测试正例及旧同签名行为。

其余复核结论：

- 首轮点名的无 `-m`、空 covers、模块边界、pytest 正例、warning severity 和多跳最终 invoke 均已有对应实现与测试；未发现旧同签名路径被收紧。
- 当前拒绝码表已覆盖；`ENVELOPE_CODES` 已包含于并集，`BLOCKED_CODES` 及其子集属于状态原因码，排除理由成立。静态追踪未发现新增初始化 import 环。
- 两份日志的九项失败一致；本次仅只读检查，未运行测试套件。