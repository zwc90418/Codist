STATUS: blocked
PROPOSE: repair

# DRW-0058 / T02 阻塞回执（R2 评审未通过，受图纸写集与行限约束）

## 1. 结论先行

- **评审状态**：`dispatch/DRW-0058/T02/astra-r1.md`（fail：P0=0, P1=9, P2=4）→ 修复 F01–F13 并通过全部 75 条本地测试与行数/净额检查 → `dispatch/DRW-0058/T02/astra-r2.md`（fail：P0=0, P1=10, P2=6, P3=0；F04/F09/F10/F11/F13 已 closed）。
- **为什么必须停手申请 `repair`（不自裁、不写 `report.md`）**：R2 暴露了 **3 处写集/禁改硬冲突（R2-02、R2-10、R2-12）** 与 **1 处行限/净额耗尽（D-08/D-09/D-12）**，在 `DRW-0058 rev1 / T02` 现有写集与净行预算下无法合法闭环。

## 2. 接手现场复述（HEAD `93d35d70` 混合 WIP 基线）

- `git show --stat 93d35d70` 含三条施工线未受理 WIP：
  - **0058/T02 写集内**：`src/codist/gate_pairing.py`（384 行，已有 A3/A4 初版）、`src/codist/closure_model.py`（933 行，较 T01 `f86a2317` 922 行净增 +11）、`src/codist/drawing_checks.py`（2361 行，+3）、`src/codist/plan_inputs.py`（170 行，-60，已删 6 个 `replay-basis` 符号）、`src/codist/closure.py`（1508 行，较 T01 1503 行净增 +5）、`tests/test_m10_gate_consistency.py`（1491 行）、`tests/test_closure_replay_basis.py`（226 行）。
  - **非本任务写集（一字未动）**：`src/codist/doc_review.py`、`src/codist/review_checks.py`（1817→1893，为 `arch check` 既知红原因）、`src/codist/review_model.py`（0056/T02 WIP），以及 `src/codist/supervisor_bundle_state.py`（0059/T04）。
- **接手基线测试红/绿**：`test_m10_gate_consistency` 2 项 subtest 红（`test_negative_blocks_at_authoring` 的 `w08_negative='attached_c_suite'` 在 `list`/`full` 阶段漏拦，因 `_SHELL_META` 在引号解析前拦截了引号内 `;`）；`test_closure_replay_basis` 3/3 绿。
- **本轮复用与重写**：
  - 复用 `plan_inputs.py`（已完整删净 6 个过渡符号）与 `drawing_checks.py`（+3 行薄接线）及 T01 全部 c1/c2 断言（39 + 95 处逐项保留）。
  - 重写/加固 `gate_pairing.py`（引号感知扫描、F01 仅精确测试方法发键、F02 移除 `allow_legacy_unannotated`、F03 账本绑定、F04/F05/F12 位置绑定与 `artifact.hash`、F06 独立 `exec_id`、F07 `runner_output_passed`、F08/F09 A4 与 `basis.red_refs` 核对）、`closure_model.py`（收回至 +2 净行）与 `closure.py`（委托 `project_l1_tasks`、`_closure_tree` 排除 `replay-basis/`、收回至 -1 净行）。

## 3. 四处硬阻塞（卡在哪个对象的哪条规则）

| 阻塞项 | 卡在对象与规则 | 事实冲突 | 建议的下一步（amend DRW-0058 rev2） |
|---|---|---|---|
| **B1 · R2-02 (P1)** | `DRW-0058 rev1 / T02` 写集 & `prompt.md` 回归要求（`test_closure_idempotent`、`test_gate_decoupling` exit 0，禁改写集外测试） | 既有 `tests/test_closure_idempotent.py`（5 用例）与 `tests/test_gate_decoupling.py`（2 用例）复用 `tests/test_milestone_close.py` 的 `@2` **未受理**夹具（零 `task.accepted`、无红收据、`{python} -c exit(0)`）并断言 `closure check/confirm` exit 0。按 R2-02 要求用 `key in task_bases` 拒掉未受理 `@2` 会立刻打红这 7 条必跑回归测试。 | 在 rev2 中明确二选一：① 将 `tests/test_milestone_close.py`（或上述夹具）纳入写集并补 `task.accepted` 历史受理事件；或 ② 在图纸明确未受理 `@1–@6` 历史夹具在 `confirm` 中的策略边界。 |
| **B2 · R2-10 (P1)** | `DRW-0058 rev1 / T02` `must_not`（禁改 `src/codist/ledger_store.py`——DRW-0060 写集，及 `evidence_waiver.py`） | F11 要求正式 `closure._collect` / `confirm` 零读取 `docs/closure/replay-basis/`；但豁免签发/落账侧调用的 `ledger_store._waiver_tree` 仍把 `docs/closure/replay-basis/M9.json` 计入 `snapshot_digest` 与 `assertions_sha256`，导致两端对含 `M9.json` 仓库的豁免复跑哈希不一致。 | 待 DRW-0060 释放 `ledger_store.py` 写集（或通过 rev2 协同写入 `waiver_snapshot.py` / `ledger_store.py`），在签发、落账、收口复核三端统一 `docs/closure/replay-basis/` 排除集合及历史豁免兼容版本。 |
| **B3 · R2-12 (P2)** | `DRW-0058 rev1 / T02` `declarations.writes`（不含 `src/codist/closure_policy.py`） | 正式 L1 已改走 `gate_pairing.pair_red_green`，但公开 `closure_policy.evaluate_red_flip(CURRENT_POLICY_ID, ...)` 与 `resolve_policy(CURRENT_POLICY_ID)` 仍按 T01 同命令两零放行，同一 `policy_id` 存在两套口径。Astra 明示修复需调整图纸写集。 | 在 rev2 中将 `src/codist/closure_policy.py` 纳入写集，使其 `CURRENT_POLICY_ID` 委托 `gate_pairing.pair_red_green`（同时核对 `closure_policy.py` 当前已满 400 行需同步拆分或调额度）。 |
| **B4 · 行限与净额耗尽** | `DRW-0058 rev1 / T02` D-08（`gate_pairing ≤ 400`）、D-09（`closure_model` 净增 ≤+3）、D-12（`closure` 净减 -1） | 当前行数已精确顶满：`gate_pairing.py` 400/400、`closure_model.py` 924/925（+2）、`closure.py` 1502/1502（-1）。其余 R2 可修项（R2-01/03/04/05/06/07/08/11/13/14/15，含 `DoneEnvelope` 完整解析、code artifact `rev=1` 契约、修前红单例失败摘要、单例绿摘要、规范路径、锁内红证 mtime 复检、JSON 深度与 bundle 形态防御）预计需净增 60–100 行，无预算空间。 | 在 rev2 中为 A3 收据绑定与校验拆分独立 domain 子模块（如 `gate_receipt_binding.py ≤ 400`）并按实际基线重新核算 `closure.py` 净额预算；同步明确 R2-16（纯标准库环境下的 `pytest` 依赖声明或纯函数 + unittest 集成替代方案）。 |

## 4. 其余 R2 可修项清单（rev2 放开写集/预算后可一次清零）

- **P1**：R2-01（当前策略先拦截显式 `intent=red` 复跑仍红）、R2-03（限定受理截点 + `kind=worker` + 复用 `supervisor_reconcile.parse_done_envelope` 与可受理终态）、R2-04（code artifact `rev=1` 合同 + rev2 新派发正例/rev1 旧派发反例）、R2-05（修前红输出核验原生 runner 单例失败而非模块加载错误）、R2-06（严格 `Ran 1 test` / `1 passed` 防参数化多例）、R2-07（报告路径规范化防 `run/a.out` vs `run/./a.out` 别名重复消费）、R2-08（pytest 路径规范化与 `unittest.__main__` 识别）、R2-09（将真实仓库 `M9.json` 留存检查与暂存树可执行的隔离 C-05 分离）。
- **P2**：R2-11（`confirm` 锁内复核消费到的红证时序 mtime）、R2-13（预留本批所有红步 `exec_id` 再分配绿步）、R2-14（`RecursionError` / 非对象 bundle / 非字符串 `changed` 容错）、R2-15（A4 检查 `run.id` 非空字符串后再查 `done_ids`）、R2-16（将 unittest skip 探针移出 `import pytest` 模块，避免无 pytest 纯标准库环境失败）。

## 5. 当前工作树自证现状（留树未提交）

- **单测与回归（全绿）**：
  - `python -X utf8 -m unittest tests.test_m10_gate_consistency.GateConsistency.test_pairing_unit` → exit 0
  - `python -X utf8 -m unittest tests.test_m10_gate_consistency.GateConsistency.test_negative_blocks_at_authoring` → exit 0
  - `python -X utf8 -m unittest tests.test_m10_gate_consistency.GateConsistency.test_replay_basis_retired` → exit 0
  - `python -X utf8 -m unittest tests.test_m10_gate_consistency tests.test_closure_replay_basis tests.test_closure_idempotent tests.test_m10_debt tests.test_gate_decoupling tests.test_milestone_close` → **75/75 OK (exit 0)**
- **已注册图纸复核**：
  - `DRW-0054` / `DRW-0057` / `DRW-0058` `--stage full --now 2026-12-02T12:50:00+08:00` → 全部 `pass`（exit 0）。
- **架构检查**：`python -X utf8 -m codist.arch check arch/ARCH-0001.md --root .` → 仅余 0056/T02 既知 `review_checks.py`（1817→1893）红 + `gate_pairing.py`/`supervisor_bundle_state.py` planned 告警 + 预算未校准告警。
- **行数（物理行 / 相对 T01 `f86a2317` 净额）**：
  - `src/codist/gate_pairing.py`：400 / 400
  - `src/codist/closure_model.py`：924 / ≤936（922→924，净增 +2 ≤ +3）
  - `src/codist/drawing_checks.py`：2361 / ≤2362（2358→2361，净增 +3 ≤ +4）
  - `src/codist/plan_inputs.py`：170 / ≤172（230→170，净减 -60）
  - `src/codist/closure.py`：1502 / ≤1512（1503→1502，净减 -1）
- **格式与边界**：`git diff --check -- src/ tests/` → exit 0（注：`dispatch/M10/status.md` 存在派工记录预置尾空白，属非写集未动）；未提交 Git；未改图纸/账本/PRD/ARCH/reviews/禁改文件；`docs/closure/replay-basis/M9.json` 逐字节未动（SHA-256 `a343cbf135a2cb828a8a52627c84295ce5e2a8d5656216c15cd42d5eb8298a8c`）。
- **评审文件**：
  - R1：`dispatch/DRW-0058/T02/astra-r1.md`（`verdict: fail`, P0=0 P1=9 P2=4 P3=0）
  - R2：`dispatch/DRW-0058/T02/astra-r2.md`（`verdict: fail`, P0=0 P1=10 P2=6 P3=0）
