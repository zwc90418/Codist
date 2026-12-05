# 独立只读复审（第 2 轮）：R1 停轮锚点与规则注入（`dispatch/M9/HOST-GOAL`）

## 评审边界（只读、不跑测试套件）

- **只读检查**：你可以阅读仓库文件和执行只读命令（如 `git diff`、`git status`），**严禁修改任何文件**，**严禁运行测试套件或门禁命令**（不要跑 `unittest` / `gates.py`，避免挂死或抢锁）。
- **结论口径**（每条 finding 必须引用下述验收判据 1–6 中的一条，否则只能记 `advisory`）：
  - `P0` / `P1` / `P2` / `P3` 口径与第 1 轮 `dispatch/M9/HOST-GOAL/review-task.md` 完全一致。
- 末尾必须给出**显式逐项计数**：`P0: <N>, P1: <N>, P2: <N>, P3: <N>` 以及结论 `PASS` 或 `FAIL`。

## 上轮评审（`dispatch/M9/HOST-GOAL/review-r1.md`）的 6 条阻断项与本轮修复对照

请逐条核对以下 6 处修复是否彻底、无回退且无新缺陷：

1. **r1 P0（判据 1–4、6：命令收据可复现性）**：
   - `dispatch/M9/HOST-GOAL/run/gates.log` 尾部 `=== r2 final verification ===` 已逐条完整追加（未覆盖旧日志）：
     - 5 个源码文件的精确 UTF-8 物理行数（`supervisor.py=396`、`supervisor_queue.py=367`、`supervisor_wake.py=351`、`worker.py=400`、`doctor.py=1061`）；
     - 完整未截断的定向单测命令 `py -X utf8 -m unittest tests.test_delegation_anchor tests.test_rules_injection tests.test_supervisor_queue tests.test_supervisor_wake tests.test_worker_entry tests.test_channel_adapter tests.test_doctor` 及对应 `EXIT: ... => 0`（透明说明原 `prompt.md:69` 的 `tests.test_worker_channel` 在仓库中不存在，已由真实存在的 `test_supervisor_wake` / `test_worker_entry` / `test_channel_adapter` / `test_doctor` 覆盖）；
     - 完整 `py -X utf8 -m codist.supervisor check-config --json` 及 `EXIT: ... => 0`（透明说明 `codist.dispatch` 仅含 `activate`，配置自检实际入口为 `codist.supervisor check-config`）；
     - 完整 `py -X utf8 dispatch/M9/gates.py --milestone M8 --no-suite` 输出与退出码（注：同工作树内另有并行任务落地 `DRW-0027` / `src/codist/ledger_query.py`，若 `05-arch`/`09-closure`/`12-review-debt` 受并行改动影响，请结合 `gates.log` 中 r1 阶段 13 道全绿基线与 R1 自身文件零异常核实）。
2. **r1 P1（判据 6：缺文件/悬空符号链接/被替换时 fail-closed）**：
   - `src/codist/supervisor_wake.py` 的 `dsh_transport()` 已移除内存 `packet` 回退分支：一律通过 `_read(resolved, WAKE_PATH.as_posix())` 安全读取磁盘字节，反序列化校验 `disk == packet`（不匹配或文件缺失/悬空链接一律抛出 `_invalid("wake packet changed before push")`，由 `_push_wake` 捕获并记 `supervisor.wake.push_fallback`，绝不发送伪造摘要或混拼旧元数据与新文件哈希），且推送句中的 `trigger`/`at`/`sha256` 均来自同一次安全读取。
   - `tests/test_delegation_anchor.py` 的 `test_ac6` 现写入**非规范缩进 JSON**（与 `canonical_bytes(packet) + b"\n"` 字节哈希显式不同），证明 `sha256:` 严格来自磁盘文件字节；并新增「删除 `wake_packet.json` 后抛 `SupervisorLoopError` 且不调用 `send_prompt`」与「替换 `wake_packet.json` 后抛 `SupervisorLoopError` 且不调用 `send_prompt`」两条负例断言。
3. **r1 P1（判据 6：单参数 `Mock` 推送替身兼容）**：
   - `src/codist/supervisor_wake.py` 改用模块级唯一哨兵 `_BIND_ROOT = object()`；`dsh_transport()` 无参时标记 `push._bind_root = _BIND_ROOT`，`_push_wake()` 仅在 `getattr(self.push, "_bind_root", None) is _BIND_ROOT` 时传入 `(packet, self.root)`，避免 `Mock(side_effect=...)` 自动生成的真值属性误触发双参调用。
   - `tests/test_delegation_anchor.py` 新增 `Mock(side_effect=lambda pkt: ...)` 单参数替身通过 `WakeService.pause()` 正常投递并记录 `supervisor.wake.pushed` 的断言。
4. **r1 P1（判据 1：空值键不得被 `.get()` 掩盖）**：
   - `tests/test_delegation_anchor.py` 改为 `self.assertEqual(data, expected_payload)` 完整字典精确比对（锁定 `schema`/`epoch`/`updated_at`/`pending`/`active`/`ok`/`delegated_to`/`next_agent_action` 全部键与值）。
5. **r1 P1（判据 2：最终 stdout 记录验证完整 `key=value` 键名）**：
   - `tests/test_delegation_anchor.py` 改为截取 `[dispatch] ` 最终行并断言 `f"{key}={value}" in dispatch_lines[0]`，同时保留 `.channel.json` 键值断言；`dispatch_session.py new` 亦改为完整字典 `assertEqual`。
6. **r1 P1（判据 4：锁定首行之外完整提示词逐字不变）**：
   - `tests/test_delegation_anchor.py` 改为 `first_line, rest = prepared.prompt.split("\n", 1)`，将 `rest` 与同一夹具构造的完整基线（含旧首句全文与 `Route`/`L1`/`L2`/`Authority` 全部段）做逐字 `assertEqual(rest, expected_rest)`。

## 请重点核查

1. 用 `git diff -- src/codist/supervisor_wake.py src/codist/supervisor.py src/codist/supervisor_queue.py src/codist/worker.py src/codist/doctor.py scripts/dispatch_session.py dispatch/M9/dispatch_worker.py docs/DISPATCH-TEMPLATE.md tests/test_rules_injection.py` 以及 `tests/test_delegation_anchor.py` 核对全部改动。
2. 核对 5 个 R1 源码文件精确行数：`supervisor.py` 396、`supervisor_queue.py` 367、`supervisor_wake.py` 351（净增 0 行）、`worker.py` 400、`doctor.py` 1061（<= 1065）。
3. 核对 `dispatch/M9/HOST-GOAL/run/gates.log` 尾部 `=== r2 final verification ===` 的完整命令与退出码证据（同时核对原日志未被篡改/截断）。
4. 注：同工作树内另有并行任务修改了 `ledger/`、`drawings/REGISTRY.json`、`reviews/REVIEW-DEBT.json`、`src/codist/ledger*.py`、`tests/test_ledger*.py`、`tests/support.py`、`docs/capability-baseline.json`、`dispatch/M9/drawing_register.py` 等文件（对应 DRW-0026/DRW-0027），与 R1 无关，请仅按 R1 写集核查 R1 变更。
