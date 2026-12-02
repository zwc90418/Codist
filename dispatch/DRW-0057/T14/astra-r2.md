verdict: fail

**逐条结论**
- **R1 P1-1：未关闭。** TOCTOU 的正常“磁盘改写为 H2”路径已修复：`src/codist/drawing.py:1153` 锁内重读正本，`src/codist/drawing.py:1156` 先用 `live_hash` 复核裁决，`src/codist/drawing.py:1158` 再比较传入块哈希。
  - 但 `src/codist/drawing.py:1155` 在 `read_repo_file` 返回 `None` 时回退到 `drawing_hash(block)`。
  - `src/codist/ledger_store.py:60` 的读取函数对缺失、不可读文件均返回 `None`。
  - 因此删除、重命名或使 `drawings/<drawing_id>.md` 不可读时，旧内存 H1 仍可能被当作 `live_hash`，并继续通过注册校验后写入 `drawing.closed`。该遗漏仍属于 P1 级别的旧哈希绕过。应对 `disk_raw is None` 直接拒绝，不能回退到传入块哈希。
- **R1 P1-2：已关闭。** C-26、C-27 均使用 `self.root` 和同一账本；事件链包含同一 `E_RUN_DEBT_EXPIRED` 的授权与 `finding.adjudicated@2`。路径覆盖了 `drawing register`、`drawing close`、`closure check/confirm`（C-26）以及 `closure_debt.main`；C-27 还覆盖了旧内存块与改盘后的失败边界。见 `tests/test_m10_adjudication.py:225`、`tests/test_m10_adjudication.py:260`、`tests/test_m10_adjudication.py:271`、`tests/test_m10_adjudication.py:292`、`tests/test_m10_adjudication.py:338`。
- **R1 P1-3：已关闭。** `extract_context` 收集校准投影，`render_brief` 在 `src/codist/supervisor_brief.py:217`～`src/codist/supervisor_brief.py:220` 显式生成 `rubric.calibration` 条目；`review_wrong` 仍只来自 `rubric_calibrations`，不会进入 todo 或 escalation。C-29 已断言“校准”存在且不生成“待办/升级”，见 `tests/test_m10_adjudication.py:469`、`tests/test_m10_adjudication.py:482`。
- **R1 P2：已关闭。** `src/codist/gate_adjudication.py` 当前为 **354 行**，满足目标 `≤360` 和硬上限 `≤400`；静态检查未发现文件 I/O、账本写入、墙钟读取或 CLI 调用。

**剩余问题**
- **P0：无**
- **P1：1 条** —— P1-1 的“正本缺失/不可读”分支仍复用旧内存哈希，可能写入与当前工作树不一致的 `drawing.closed`。
- **P2：无**

本轮仅做只读静态复审，未运行测试套件，也未执行写盘命令。