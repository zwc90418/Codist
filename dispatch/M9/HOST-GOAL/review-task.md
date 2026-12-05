# 独立只读评审：R1 停轮锚点与规则注入（`dispatch/M9/HOST-GOAL`）

## 评审边界（只读、不跑测试套件）

- **只读检查**：你可以阅读仓库文件和执行只读命令（如 `git diff`、`git status`），**严禁修改任何文件**，**严禁运行测试套件或门禁命令**（不要跑 `unittest` / `gates.py`，避免挂死或抢锁）。
- **结论口径**（每条 finding 必须引用下述验收判据 1–6 中的一条，否则只能记 `advisory`）：
  - `P0`：越权改动白名单外文件 / 修改了 `codist/supervisor-queue@1` 定义本体（`QueueState.document()`）或 `wake_packet.json` schema / 破坏既有门禁或既有测试语义 / 行数超限（`supervisor.py` > 400、`worker.py` > 400、`supervisor_wake.py` > 400、`supervisor_queue.py` > 400、`doctor.py` > 1065）/ 不可复现。
  - `P1`：假绿或假红（例如未真正通过假 HTTP / 假 push 探针验证、`dsh_transport()` 未包含绝对 root / `at` / `sha256:`（对 `run/supervisor/wake_packet.json` 字节哈希）/「校验不过就别动」四要素、或 `WakeService` 绑定 `root` 失效、`doctor.rules_body()` 缺「宿主 Goal」或「结束 Turn」）。
  - `P2`：与派工书 `dispatch/M9/HOST-GOAL/prompt.md` 验收判据 1–6 或硬约束（含不藏 AST、不写裸 `codex`、模板硬规矩两条）存在漂移。
  - `P3` / `advisory`：文字、风格或未命中验收判据 1–6 的非阻断建议。
- 末尾必须给出**显式逐项计数**：`P0: <N>, P1: <N>, P2: <N>, P3: <N>` 以及结论 `PASS` 或 `FAIL`。

## 任务合同与验收判据（摘自 `dispatch/M9/HOST-GOAL/prompt.md`）

### 白名单写集（除此之外零改动；不改 `ledger/`、`drawings/`、`prd/`、`arch/`、`dispatch/M9/SUPERVISOR-STATE.md`、`dispatch/M8/OPS-LOG.md`）

1. `src/codist/supervisor_queue.py`：新增常量式函数 `delegate_anchor()` 返回 `{"delegated_to": "codist.supervisor", "next_agent_action": "end_turn_and_wait_for_wake_without_host_goal"}`；不动 `QueueState.document()`。
2. `src/codist/supervisor.py`：`_queue()` stdout 就地并入 `**queue_model.delegate_anchor()`，`_run()` 里 `dsh_transport(root)` 传入 `root`；净增 0 行（396 行 <= 400）。
3. `scripts/dispatch_session.py`：`cmd_new` stdout JSON 并入同两个字段。
4. `dispatch/M9/dispatch_worker.py`：最终记录与 `<out>.channel.json` 并入同两个字段。
5. `src/codist/worker.py`：生成的 worker 提示词首行加 `禁止启用宿主 Goal / 自循环；本会话写完 report.md 就收尾。`，其余内容不变；400 行 <= 400。
6. `src/codist/supervisor_wake.py`：`dsh_transport()` 推送句子补绝对 `root`、`at`、`sha256:`（对 `run/supervisor/wake_packet.json` 字节哈希）与「收不到/校验不过就别动」；净增 0 行（351 行 <= 400）；`_push_wake()` 在 `dsh_transport()` 无参调用时亦能绑定 `self.root`。
7. `src/codist/doctor.py`：`RULES_BODY` 增一条宿主 Goal / 结束 Turn 硬规则，`RULES_VERSION` 由 `1` 升到 `2`；行数不超过基线 1065。
8. `docs/DISPATCH-TEMPLATE.md`：① 自评审命令不写裸 `codex`（改写为 `py -X utf8 scripts/review.py …` / `cmd /c codex exec …`）；② 模板「硬规矩」加两条（不建宿主 Goal、长程推进入队后结束 Turn）。
9. `tests/test_delegation_anchor.py`（新建）：覆盖判据 1、2、3、4、6。
10. `tests/test_rules_injection.py`：第 289 行字面量 `1` 改 `doctor.RULES_VERSION`；第 231 行因 `stale` 夹具仍为 version 1 改为 `self.assertEqual(status.version, 1)`，保持 STALE 语义不变。

### 验收判据 1–6

1. `supervisor queue list` 的 stdout 是单个 JSON 对象，含 `"delegated_to": "codist.supervisor"` 与 `"next_agent_action": "end_turn_and_wait_for_wake_without_host_goal"`，且原有键（`schema`/`pending`/`active`/`ok` 等）一个不少、值不变；`QueueState.document()` 本身未加键。
2. `dispatch_session.py new` 的 stdout JSON 与 `dispatch_worker.py` 的最终记录 / `<out>.channel.json` 均含同两个字段（离线假 HTTP / 假 probe 探针，不发真实请求）。
3. `doctor.rules_body()` 含「宿主 Goal」与「结束 Turn」，`doctor.RULES_VERSION == 2`；`codist.rules check` 对旧版注入块仍报 STALE（退出 2），既有用例语义未破坏。
4. `worker` 生成的提示词首行含「宿主 Goal」，且提示词其余内容不变。
5. 写集白名单外零改动（注：工作树中若有派工前即存在的督导侧未提交文件如 `dispatch/M9/DRAW-M9B/DRW-0026.draft.md`，本任务未触碰）。
6. `dsh_transport()` 拼出的推送句子含绝对 `root` 路径、`at`、`sha256:`（对 `run/supervisor/wake_packet.json` 的字节哈希）及「校验不过就别动」四要素；且通过假 push 夹具断言四要素（不连真 DSH）。

## 请重点核查

1. 用 `git diff` 逐文件检查上述 9 个已修改文件 + 新建的 `tests/test_delegation_anchor.py`，确认无越权改动、无硬编码机器路径/凭据、无 AST 隐藏语法。
2. 核查 `src/codist/supervisor.py`（396 行）、`src/codist/worker.py`（400 行）、`src/codist/supervisor_wake.py`（351 行）、`src/codist/supervisor_queue.py`（367 行）、`src/codist/doctor.py`（<=1065 行）均未超行数上限。
3. 核查 `src/codist/supervisor_wake.py` 中 `dsh_transport(root=None)` 与 `_push_wake` 的边界：
   - 传 `root` 与不传 `root` 走 `WakeService` 时是否都能解析绝对 `root` 并用 `_read(resolved, WAKE_PATH.as_posix())` 防符号链接计算 `wake_packet.json` 字节 sha256；
   - 自定义 1 参数 `push(packet)` 测试替身是否完全向后兼容；
   - `DSH_*` 环境变量缺失时是否仍返回 `None`。
4. 核查 `tests/test_rules_injection.py` 第 231 行与第 289 行改动是否合理，且未削弱 STALE/DRIFT 判定语义。
5. 核查 `docs/DISPATCH-TEMPLATE.md` 两处改动是否完整（无裸 `codex exec` 命令示例、两条硬规矩齐全）。
6. 核查 `dispatch/M9/HOST-GOAL/run/gates.log` 中的实测先红与转绿证据（`test_delegation_anchor` 先 5 FAIL 后全绿、定向单测全绿、`supervisor check-config` 退出 0、13 道 M8 门禁全部 `exit=0`）。
