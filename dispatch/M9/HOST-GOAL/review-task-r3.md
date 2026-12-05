# 独立只读复审（第 3 轮）：R1 停轮锚点与规则注入（`dispatch/M9/HOST-GOAL`）

## 评审边界（只读、不跑测试套件）

- **只读检查**：你可以阅读仓库文件和执行只读命令（如 `git diff`、`git status`），**严禁修改任何文件**，**严禁运行测试套件或门禁命令**（不要跑 `unittest` / `gates.py`，避免挂死或抢锁）。
- **结论口径**（每条 finding 必须引用验收判据 1–6 中的一条，否则只能记 `advisory`）：与第 1、2 轮一致。
- 末尾必须给出**显式逐项计数**：`P0: <N>, P1: <N>, P2: <N>, P3: <N>` 以及结论 `PASS` 或 `FAIL`。

## 上轮评审（`dispatch/M9/HOST-GOAL/review-r2.md`）剩余 3 条 P1 与本轮修复对照

请逐条核对以下 3 处修复是否完全闭合、无回退且无新缺陷：

1. **r2 P1-1（判据 6：JSON 类型区分防 `False == 0` 绕过）**：
   - `src/codist/supervisor_wake.py:79` 由 `if disk != packet:` 改为 `if canonical_bytes(disk) != canonical_bytes(dict(packet)): raise _invalid("wake packet changed before push")`。
   - `canonical_bytes` 按 JSON 规范序列化（`false` ≠ `0`、`true` ≠ `1`），仍严格区分 JSON 类型；同时推送摘要仍对磁盘原始字节 `raw` 计算 `sha256_hex(raw)`（不覆盖非规范缩进格式）。
   - `tests/test_delegation_anchor.py` 新增负例：`bool_packet` 含 `stream_tail_truncated=False`，磁盘写 `stream_tail_truncated=0`，断言抛 `SupervisorLoopError` 且 `send.call_count == 0`。
   - `src/codist/supervisor_wake.py` 物理行数仍为精确 351 行（净增 0 行）。
2. **r2 P1-2（判据 1：空队列原有键独立锁定）**：
   - `tests/test_delegation_anchor.py` 在夹具中独立手写 `expected_queue_doc = {"schema": "codist/supervisor-queue@1", "epoch": 0, "updated_at": None, "pending": []}`，同时断言 `raw_doc == expected_queue_doc` 与 `data == {**expected_queue_doc, **EXPECTED_ANCHOR, "active": None, "ok": True}`，不再用生产代码返回值推导预期字典。
3. **r2 P1-3（判据 2：最终 `[dispatch]` stdout 行按完整字段 token 匹配）**：
   - `tests/test_delegation_anchor.py` 将 `dispatch_lines[0]` 按空白切分为 `dispatch_tokens = dispatch_lines[0].split()`，断言 `f"{key}={value}" in dispatch_tokens`（如将键名误改为 `old_delegated_to=codist.supervisor` 会直接失败）。

## 请重点核查

1. 用 `git diff -- src/codist/supervisor_wake.py src/codist/supervisor.py src/codist/supervisor_queue.py src/codist/worker.py src/codist/doctor.py scripts/dispatch_session.py dispatch/M9/dispatch_worker.py docs/DISPATCH-TEMPLATE.md tests/test_rules_injection.py` 以及 `tests/test_delegation_anchor.py` 核对全部 R1 改动。
2. 核对 5 个 R1 源码文件精确物理行数：`supervisor.py` 396、`supervisor_queue.py` 367、`supervisor_wake.py` 351、`worker.py` 400、`doctor.py` 1061。
3. 核对 `dispatch/M9/HOST-GOAL/run/gates.log` 尾部 `=== r3 final verification ===` 的完整命令与退出码证据（定向 127 项单测退出 0、`supervisor check-config` 退出 0、M8 门禁结果）。注：同工作树内并行任务（DRW-0026/DRW-0027 / `ledger_query.py`）的改动与 R1 无关。
