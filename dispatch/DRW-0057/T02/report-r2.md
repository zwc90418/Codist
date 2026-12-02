# DRW-0057 / T02 r2 回执

结论：修复 `missing_projection` 旧包形状回归。两套主回归及实际存在的相邻套件均通过；只读自评审未跑成。

## 变更与判据

- `tests/test_supervisor_queue.py:63` 给图纸夹具增加可选里程碑，默认仍为 `M9`；`tests/test_supervisor_queue.py:387` 用非默认 `M17` 走真实 tick：缺 `REQ-002` 时仍 standby、无 close 包；补齐并关闭第二张图后才发包。
- `tests/test_supervisor_queue.py:417` 保留对本 tick 已验证账本头的比较，精确核对目标与 `closure check` / `closure confirm` 的完整 argv；账本中确无该里程碑的 `milestone.closed`，`gaps` 必须只含这条事件缺口，无需求缺口或旧 `missing_projection`。内存替换包验证五个反例均触发断言：空缺口、固定 M9 缺口、固定 REQ-169 缺口、错误目标、错误命令。未改构造器。
- `tests/test_supervisor_wake.py:527` 给两条派工测试补本地临时的假评审组。原来缺评审组，worker preflight 在派工前拒绝；现在运行真实 preflight，保留冷启动和旧通道超时的原断言。
- 断言 AST 对比确认只替换了含 `missing_projection` 的既有断言，账本头比较仍在。其余既有断言不动：继续守住覆盖门、账本不变、重发字节一致及原派工语义。未加跳过或预期失败。

## 验证

在仓根设置 `PYTHONPATH=src`、`PYTHONDONTWRITEBYTECODE=1`。`py` 找不到解释器，以下两条均原样执行并返回 **112**；随后令 `$Python = Join-Path $env:LOCALAPPDATA 'Programs/Python/Python312/python.exe'`（Python 3.12.9）复跑。

- `py -X utf8 -m unittest tests.test_supervisor_queue` → **112**；`& $Python -X utf8 -m unittest tests.test_supervisor_queue` → **0（12 条）**。
- `py -X utf8 -m unittest tests.test_m10_runtime` → **112**；`& $Python -X utf8 -m unittest tests.test_m10_runtime` → **0（4 条）**。
- 同解释器 `-X utf8 -m unittest` 分跑 `tests.test_next_stage`、`tests.test_supervisor_wake`、`tests.test_doctor` → **均 0（15、30、23 条）**。
- `& $Python -X utf8 -m unittest tests.test_closure` → **1**（该模块不存在）。实际收口套件 `& $Python -X utf8 -m unittest tests.test_milestone_close tests.test_closure_idempotent tests.test_closure_isolation tests.test_closure_clock tests.test_closure_replay_basis tests.test_m2_closure` → **0（85 条）**。
- `git diff --check -- tests/test_supervisor_queue.py tests/test_supervisor_wake.py` → **0**。

## 写集与自评审

- `tests/test_supervisor_queue.py`：428 → 436（+8）；`tests/test_supervisor_wake.py`：1121 → 1128（+7）。按物理行计数并用 `git diff --numstat` 复核净变化。既有生产模块本轮更改 0；未新建生产模块；除本回执未改保护目录。
- 自评审：**未跑**。按 `gpt-6.2-astra` / `high` / `read-only` 启动，初始化 app-server 时访问被拒（退出 **1**），未生成评审结论，请督导补评。
