STATUS: done

# DRW-0025 / T03 完工报告

## 结论

- **交付状态**：`DRW-0025`（rev1，上游 pin PRD **rev40** / ARCH **rev36**）的 **T03**（`supervisor_reconcile` 崩溃在途对账 + `supervisor_loop` 持锁后首轮单向接线 + `dispatch.reconciled` 预授权加性闭集）已全部交付并经独立只读评审收敛通过。
- **评审收敛**：**是**（`codex-r5` 独立只读复审 `verdict: "pass"`，`P0=0 / P1=0 / P2=0 / P3=1`，唯一 P3 为 `scope: "advisory"` 的 T05 写集交接项）。
- **预授权写集与口径说明**：
  1. **`dispatch.reconciled` 的 `allowed_roles` 口径**：在 `src/codist/ledger_core.py` 将 `DISPATCH_RECONCILED = "dispatch.reconciled"` 加入 `DISPATCH_EVENT_TYPES`、`EVENT_TYPES` 与 `_CAPABILITIES`，授权角色定为 **`frozenset({"supervisor"})`**——与既有派发事件（`dispatch.requested` / `dispatch.started` / `dispatch.ended` / `dispatch.deferred`）完全一致，并严格服从「只有一个角色权威写派发生命周期」硬规矩；同时在 `validate_dispatch_predecessors` 强制要求存在匹配的已验证 `dispatch.started`，且 `dispatch.ended` 与 `dispatch.reconciled` 互相排斥、终态后禁止再写。
  2. **Payload 闭集与不变量**：在 `src/codist/ledger_shapes.py` 登记 `SHAPES["dispatch.reconciled"]` 必填 `dispatch_id: str`、`reason: str`，并锁定 `DISPATCH_RECONCILE_REASONS = frozenset({"supervisor_interrupted"})`（任何多值均 fail-closed 抛 `PayloadSchemaError`）；**未改动 `DISPATCH_OUTCOMES`**（仍为 `{"returned", "timeout", "error"}`）；`dispatch.reconciled` 永不冒充 `dispatch.ended`，fold 仅关闭在途状态，不增加 `attempts`、不抬升退避档位。
  3. **错误码声明**：**未新增任何错误码**（沿用既有闭集 `E_TYPE_MISMATCH`、`E_FIELD_OUT_OF_RANGE`、`E_INTERNAL`），未触碰 `codes.py` 与 `docs/DRAWING-CODES.md`。
- **合规声明**：全程仅改动授权写集内的 5 个仓库文件（新建 `src/codist/supervisor_reconcile.py`；修改 `src/codist/supervisor_loop.py`、`tests/test_supervisor_loop.py`、`src/codist/ledger_core.py`、`src/codist/ledger_shapes.py`）与 `dispatch/DRW-0025/T03/`；**未触碰** `prd/**`、`arch/**`、`drawings/**`、`ledger/**`（`ledger/current.jsonl` 为派工前督导激活 seq 433 遗留，本轮零触碰）、`reviews/**`、`reqdiscuss/**`、`docs/plan.milestones.json`、`docs/MILESTONES.draft.md`、`docs/prd-contract-baseline.json`、`src/codist/arch_ratchet.py`、`src/codist/closure_model.py`、`src/codist/portability.py` 及任何其他仓库文件；**未写 Git**、未写仓库账本、未跑 `codist.drawing check --stage full`、未跑全量测试套件。

## 改动文件与规模收据

| 文件 | 变更类型 | 终态行数 | 最长函数 | 类成员（方法+字段） | 预算 / 基线核对 |
|---|---|---:|---:|---|---|
| `src/codist/supervisor_reconcile.py` | 新建（`domain`） | **388** | `plan`: 46 | `ReconcileAction`=10、`OrphanDispatch`/`FoldState`/`ReconcileSummary`=5、`InflightMeta`/`EnvelopeSnapshot`/`ReconcileError`=4、`SupervisorReconcile`=2 | ≤400 行、≤150 行/函数、≤24 成员 |
| `src/codist/supervisor_loop.py` | 修改（`service`） | **399** | `_reconcile_startup`: 25 | `SupervisorLoop`=22（6+16）、`SupervisorLock`=13（6+7）、`OpsLog`=7（3+4） | ≤400 行、≤150 行/函数、≤24 成员 |
| `src/codist/ledger_core.py` | 修改（预授权） | **976** | `_validate_prd_registered_payload`: 64 | 既有异常类 ≤3 | ≤978 ratchet 基线 |
| `src/codist/ledger_shapes.py` | 修改（预授权） | **439** | `violations`: 49 | `Shape`=2 | ≤443 ratchet 基线 |
| `tests/test_supervisor_loop.py` | 修改（追加 `Reconcile`） | 1321 | `test_corrupt_envelope_rejected`: 227 | `Reconcile`=12（9+3）、`SingleInstance`=7、`Telemetry`=6、`LoopAndLogs`=4 | 离线全绿，零系统墙钟 / 零真实子进程 |

## `C-01` 真红证据

- 收据：`dispatch/DRW-0025/T03/run/01-c01-red.out`（`gates.log` 序号 `01`，`exit=1`，`sha256=63dc7bf55dbe5094b1e2ca97c893f1cc07d7b8241686ad19366199b50264d532`）
- 命令：`py -X utf8 -m unittest tests.test_supervisor_loop.Reconcile.test_orphan_with_envelope`
- 断言原文（真红 `AssertionError`，非 `ImportError` / `ModuleNotFoundError`）：
  ```text
  AssertionError: 0 != 1 : cold-start reconcile must append dispatch.ended for complete envelope
  ```

## 终态验收证据清单（全部记入 `dispatch/DRW-0025/T03/run/gates.log`，46/46 哈希一致）

> 注：严格遵守 `gates.log` 只追加、不覆写旧收据文件规矩；`gates.log` 整文件 `sha256=be4f01f487d0986451b09d9659298d71c5abfe8dd8a27c02e2bdf2e003885d70`，46/46 条输出文件哈希全部匹配。下表列 `C-01` 初始红灯与终态 `02e..10e` 收据：

| `gates.log` 序号 | 对应步骤 / 项 | 命令 | 退出码 | 收据文件 | SHA-256 | 关键输出 |
|---|---|---|---:|---|---|---|
| `01` | `C-01`（先红） | `py -X utf8 -m unittest tests.test_supervisor_loop.Reconcile.test_orphan_with_envelope` | `1` | `dispatch/DRW-0025/T03/run/01-c01-red.out` | `63dc7bf55dbe5094b1e2ca97c893f1cc07d7b8241686ad19366199b50264d532` | `AssertionError: 0 != 1` |
| `02e` | `C-02` / `X-01`（有信封无损补记 `ended`） | `py -X utf8 -m unittest tests.test_supervisor_loop.Reconcile.test_orphan_with_envelope` | `0` | `dispatch/DRW-0025/T03/run/02e-c02-green.out` | `610f3c62ce3ad2f40aaeb3b53e1d25f8b501d6fa518ea71e20a4c2247cfc0fec` | `Ran 1 test in 0.218s — OK` |
| `03e` | `C-03` / `X-02`（死进程补 `reconciled` + 封存补丁） | `py -X utf8 -m unittest tests.test_supervisor_loop.Reconcile.test_orphan_dead_process_reconciled_without_ended_or_backoff` | `0` | `dispatch/DRW-0025/T03/run/03e-c03-dead-reconciled.out` | `a0200549254ccb2e5ce96ee98aed86bb68784286332eed9158a33a4341a65e8e` | `Ran 1 test in 1.053s — OK` |
| `04e` | `C-04`（单实例排他锁回归） | `py -X utf8 -m unittest tests.test_supervisor_loop.SingleInstance.test_second_instance_rejected` | `0` | `dispatch/DRW-0025/T03/run/04e-c04-single-instance.out` | `5ec1228c5405919b826ef159b2ee2ef47554790e3853f7d9dc26c2b8d3556ee4` | `Ran 1 test in 0.855s — OK` |
| `05e` | `C-05` / `X-04`（坏信封 / 重复认领 / 路径注入拒收） | `py -X utf8 -m unittest tests.test_supervisor_loop.Reconcile.test_corrupt_envelope_rejected` | `0` | `dispatch/DRW-0025/T03/run/05e-c05-corrupt-envelope.out` | `31d72cfce039b21bdf2e3a2d91af4512413432f130df1a793b8d7f72aac4f641` | `Ran 1 test in 0.276s — OK` |
| `06e` | `C-06` / `X-03`（活进程 / 未知 / 超范围 PID 保持在途） | `py -X utf8 -m unittest tests.test_supervisor_loop.Reconcile.test_orphan_alive_process_not_settled_or_redispatched` | `0` | `dispatch/DRW-0025/T03/run/06e-c06-alive-process.out` | `257ada3d43f50791931f97493047076fdf2f063efa80faa6b1074b076f359284` | `Ran 1 test in 0.361s — OK` |
| `07e` | `C-07` / `X-05`（`verify --full` 与 L1/L2 历史回放） | `py -X utf8 -m unittest tests.test_supervisor_loop.Reconcile.test_reconciled_event_preserves_attempts_backoff_and_history_replay` | `0` | `dispatch/DRW-0025/T03/run/07e-c07-history-replay.out` | `be41d040d80e8612894186377a4d38ebf482eb83033e5ca9de572a0c5ab2e218` | `Ran 1 test in 0.499s — OK` |
| `08e` | `C-08`（空转零落账与遥测轮转回归） | `py -X utf8 -m unittest tests.test_supervisor_loop.Telemetry.test_idle_zero_ledger_heartbeat_throttle_rotation_and_logs_filter` | `0` | `dispatch/DRW-0025/T03/run/08e-c08-telemetry.out` | `60d9fe2946f4ccf2bc22275bdd96a530a4df6d63e706441a9be7b592c2f92765` | `Ran 1 test in 0.343s — OK` |
| `09e` | 定向套件 | `py -X utf8 -m unittest tests.test_supervisor_loop tests.test_supervisor_budget` | `0` | `dispatch/DRW-0025/T03/run/09e-targeted.out` | `a01485b49bb81cae1b6fd608f8730279f5f362037adbeaa50b7a03a155ef0d71` | `Ran 15 tests in 4.158s — OK` |
| `10e` | 架构门禁 | `py -X utf8 -m codist.arch check arch/ARCH-0001.md` | `0` | `dispatch/DRW-0025/T03/run/10e-arch-check.out` | `2ffc0b9e5c4bef01b63b4fd2961d4ebfb2aeb324da3df0fa4334f982089e6e29` | `exit=0`，0 条 `E_*` 错误；2 条施工期预期告警 |

## 独立评审汇总（`codex exec -m gpt-6.2-astra -c model_reasoning_effort="high" -s read-only`）

| 轮次 | 评审产物 | SHA-256（`.md` / `.json`） | verdict | P0 | P1 | P2 | P3 | 处置 |
|---|---|---|---|---:|---:|---:|---:|---|
| r1 | `dispatch/DRW-0025/T03/codex-r1.md` / `codex-r1.json` | `c2bf8468…` / `c2bf8468…` | `fail` | 0 | 6 | 1 | 0 | `R1-1..R1-7` 全部于 r2 闭环（三态进程状态、`InflightMeta` 共享契约、跨派发隔离、只读 Git 差异、微秒/无损耗时恢复、规范 UTF-8 预检、移除域层回调） |
| r2 | `dispatch/DRW-0025/T03/codex-r2.md` / `codex-r2.json` | `6ba109ae…` / `6ba109ae…` | `fail` | 0 | 6 | 2 | 1 | `R2-1..R2-8` 合同项全部于 r3 闭环（OS 探针三态化、dead 后复查信封、同批重复认领拒收、Windows 驱动器/保留名段拦截、`rev-parse` 子目录支持、三段补丁防相消、微秒级 `ended_at`、大整数溢出）；`R2-9` 标 `advisory` 交接 T05 |
| r3 | `dispatch/DRW-0025/T03/codex-r3.md` / `codex-r3.json` | `5823f734…` / `519a0a1e…` | `fail` | 0 | 4 | 1 | 2 | `R3-1..R3-5` 合同项与 `R3-6` advisory 全部于 r4 闭环（复查后重取时钟、同句柄 `fstat` 物理去重+取消无条件 casefold、跨启动历史归属回读、断链 `.git` 区分、跨平台 PID 上界与 `OverflowError` 兜底、token 尾点拒收）；`R3-7` 交接 T05 |
| r4 | `dispatch/DRW-0025/T03/codex-r4.md` / `codex-r4.json` | `4b916492…` / `400d193b…` | `fail` | 0 | 1 | 0 | 1 | 唯一合同项 `R4-1` 于 r5 闭环（分离同批裸 `fid` 去重与跨启动 `path + (fid, sha256)` 归属，消除旧信封清理后的 inode 复用误拒，并补齐跨启动硬链接重领与纯域 inode 复用双用例）；`R4-2` 交接 T05 |
| **r5** | **`dispatch/DRW-0025/T03/codex-r5.md` / `codex-r5.json`** | `920bdc45…` / `f0519a16…` | **`pass`** | **0** | **0** | **0** | **1** | **收敛通过**；唯一 P3（`R5-1`）为 `scope: "advisory"`，确认交接 T05 |

## 已知边界与下游交接

1. **`R5-1`（advisory，交接 T05）**：`supervisor_loop.write_inflight_meta` 与 `supervisor_reconcile.InflightMeta` 共享契约已在 T03 落盘并完成全链路恢复验证，但真实派发端（`worker.py` / `dispatch.py`）不在 T03 授权写集内，由下游 T05 在真实派发路径接入 `write_inflight_meta` 并以实际产出验证恢复。
2. **`codist.arch check` 施工期告警**：`run/10e-arch-check.out` 退出 `0` 且 0 条 `E_*` 错误，仅保留 `W_ARCH_PLANNED_MATERIALIZED`（`src/codist/supervisor_reconcile.py` 已落盘而 ARCH rev36 仍标 `planned`，T03 严禁修改 `arch/**`，待督导验收转正至 ARCH rev37 消除）与既有 `W_ARCH_BUDGET_UNCALIBRATED`。
