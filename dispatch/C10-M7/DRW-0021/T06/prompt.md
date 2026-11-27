# C10-M7 · DRW-0021/T06：回归接线与收口

你是本仓施工 worker。只做本任务，不改图纸/ARCH/注册表/根账本，不写 Git。先读文件，再写实现与测试，最后写收据。

## 必读

- `AGENTS.md`
- `drawings/DRW-0021.md` §5、§6、§7
- `prd/PRD-0001.md` REQ-140…REQ-152（重点 REQ-140/141/142/143/144/145/150/152）；AC-170、AC-175、AC-177
- `src/codist/doctor.py`：`check_skills`、`--skills` 输出
- `src/codist/ledger_core.py`：`EVENT_TYPES`、`allowed_roles`、`_CAPABILITIES`
- `src/codist/ledger_shapes.py`：`drawing.activated`、`dispatch.deferred`
- `docs/WORKER.md`、`docs/DISPATCH-TEMPLATE.md`
- 已完成的 T01–T05 收据与代码：`channel_probe.py`、`submit.py`、`activation.py`、`dry_run.py`、`teaching.py`

## 交付物

### 1. `src/codist/doctor.py`

- 增加五个 worker 模块的接线检查：`channel_probe`、`submit`、`activation`、`dry_run`、`teaching`。
- 判据：
  - 模块可导入（`importlib.util.find_spec(f"codist.{name}")` 非空）；
  - 若 `arch/ARCH-0001.md` 存在，五个模块 id 必须都在 ARCH `modules` 集合里；任一缺席 → `E_DOCTOR_MISSING`，path 写 `src/codist/<name>.py`，message 点名缺失模块。
  - ARCH 文件缺失时不报错（测试夹具根没有 ARCH）。
- `doctor --skills` 的文本输出必须包含一行列出五个模块名，供 C-08 断言：
  `worker 模块：channel_probe submit activation dry_run teaching`
- 不改变既有 skill 清单、命令核对和 worker 类型漂移的逻辑。

### 2. `tests/test_event_payload_shapes.py`

`GOOD` 正例表缺 `dispatch.started`、`dispatch.deferred`（T03 已把形状加进 `ledger_shapes.SHAPES`），导致全量套件 9 个错误。补两条正例：

- `dispatch.started`: `dispatch_id`、`prompt_sha256`（可选 `group_id`/`config_digest`/`runner`）
- `dispatch.deferred`: `dispatch_id`、`worker_type`、`artifact_kind`、`stage`、`tried_groups`、`reason`

如 `drawing.activated` 也未在 `GOOD` 中，补一条 `{drawing:{id:"DRW-0001",rev:1}}`。这是测试夹具补全，不改实现判据。

### 3. `tests/test_worker_contract.py`

追加 `Regression` 类，至少包含：

- doctor 的输出/报告看见五个模块；把其中一个模块从 ARCH modules 临时移除（临时根复制 ARCH 文件）→ `E_DOCTOR_MISSING`；
- `drawing.activated` 在 `EVENT_TYPES` 内，`allowed_roles` 只有 `supervisor`，payload `{drawing:{id,rev}}` 缺字段被账本拒，worker 角色 append 被拒；
- `dispatch.deferred` 的 allowed roles 仍只有 supervisor（不因本图重复登记而改变）；
- `tests/fixtures/audit/waived` 的 `ledger verify --schema` 通过。

断言退出码/错误码与账本副作用，不用 `skipTest`、不空断言。测试不得修改仓库根 `arch/ARCH-0001.md`、`ledger/`。

### 4. `docs/WORKER.md`

按 REQ-140…152 补五节，且与图纸 §5/§6 的阶段名、门名逐项对齐：

- `Channels`：四元组、按类型配置/全局默认、优先级串行探针、`dispatch.deferred`、worker 不得选组；
- `Submit`：四类阶段序列、制品类四件套、`@2` 报告与内容哈希、P0/P1/P2、review type、代码 reviewing；
- `Activation`：`drawing.activated`、`(id,rev)` 幂等、旧版不放行新版、未激活拒派代码、干跑豁免；
- `DryRun`：三轴、只读 runner、`dispatch/<图>/dry-run.md` 绑 hash+at、不写仓库、review=not_applicable；
- `Teaching`：M7 起、教学增量对到文档行、冷启动 baseline、教学债 owner+到期。

每节给复跑命令（`py -m unittest tests.test_worker_contract.<Class>`）和对应 AC。不要另造阶段名。

### 5. `docs/DISPATCH-TEMPLATE.md`

补：三轴（worker_type/artifact_kind/stage 由工具给）、通道组记录、deferred、激活与干跑豁免、提交门与 review type。与 `docs/WORKER.md` 同一口径。

### 6. 收据与证据

- `dispatch/DRW-0021/T06/receipt.md`：十步命令与退出码、doctor 输出五个模块名、事件闭集前后差异、两份 docs 与图的逐项对账表。
- `dispatch/DRW-0021/T06/run/`：C-01…C-10 日志，首行完整命令。

## 验证

```
py -m unittest tests.test_worker_contract.Channels
py -m unittest tests.test_worker_contract.Lifecycle
py -m unittest tests.test_worker_contract.Submit
py -m unittest tests.test_worker_contract.Activation
py -m unittest tests.test_worker_contract.DryRun
py -m unittest tests.test_worker_contract.Teaching
py -m codist.closure check --milestone M6 --root tests/fixtures/review/p2-debt/closed
py -m codist.doctor --skills
py -m codist.ledger verify --schema --root tests/fixtures/audit/waived
py -m unittest tests.test_worker_contract.Regression
```

不跑全量、不跑 `arch check`、不写 Git。

## 硬约束

- 五个新模块必须真的进 doctor，不能只写 docs。
- 不把 `dispatch.started` / `dispatch.deferred` 抢来重复登记；本图只消费 `drawing.activated`。
- 两份 docs 与图纸不能各写一套阶段/门口径。
- 不改图纸、ARCH、`drawings/REGISTRY.json`、根账本、`reviews/P2-DEBT.json`。
- 只暂存实际改的文件，不 `git add -A`。

最后一行只写 `STATUS: done` 或 `STATUS: blocked`。

