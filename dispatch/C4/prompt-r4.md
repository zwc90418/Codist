# C4-r4：按独立评审 r1 修 8 条 P1 + 2 条 P2

独立评审 `dispatch/C4/review-r1.md`（astra / high / read-only）判 **P0=0，P1=8，P2=2，不得签字注册**。
结论可信：我自己复现了其中三条（清空驱动仍退 0、`current_state=[]` 仍退 0、缺源码根时全 planned 块退 0）。
本轮逐条修，**不许用散文解释代替判据**。

## 授权与范围

- 可写：`src/codist/arch_*.py`、`src/codist/drawing_codes.py`（新码文案）、`arch/ARCH-0001.md`、
  `arch/ratchet.json`、`arch/clock-allowlist.json`、`tests/` 里 ARCH 相关夹具与测试、`dispatch/C4/**`。
- 不可写：`ledger/`、`prd/`、`reviews/`、`drawings/`、`docs/PROGRESS.md`、`confirmation` 字段。
- 不注册、不签字、不 `arch rebuild`、不跑全量套件、不起 codex。

## 逐条修法

### P1-3 空驱动集（先修，最简单）

`@4` 要求 `drivers` **非空**：空数组 → `E_ARCH_DRIVER /drivers`。冲突规则判据保留。
现有夹具里 `"drivers": []` 的三处要补一条合法驱动（`id/priority/scenario/budget/calibrated`）；
`tests/design_chain_support.arch_block()` 也要补。补一个**成对**负例：清空 drivers 且删 `conflict_rule`，
`check_file` 与 `register_file` 同码、零事件零快照。

### P1-5 完整性 fail-closed

`arch_model.check_completeness`：`src/codist` 目录不存在、或扫出 0 个 `.py`（除 `__init__`）时，
必须报 `E_ARCH_MODULE_UNREADABLE /modules`（新码，进 `drawing_codes.OTHER_CODES`）。
负例：全 planned 块 + 不存在的 root → 必拒；空目录 → 必拒；正常 root → 仍是原来那套判据。

### P1-2 现状证据：既误放又误拒

1. `@4` 要求 `current_state` **非空**（缺或空 → `E_ARCH_EVIDENCE_MISSING /current_state`）。
2. `evidence[].kind` 与路径必须一致（路径先 `casefold()` 归一，再判前缀）：
   - `code` → `src/**.py`
   - `migration` → `migrations/**`
   - `dependency` → `pyproject.toml` / `requirements*.txt` / `uv.lock` / `poetry.lock`
   - `artifact` → 已注册产物路径：`prd/REGISTRY.json`、`arch/REGISTRY.json`、`drawings/REGISTRY.json`、
     `docs/plan.milestones.json`、`ledger/HEAD.json`、`prd/PRD-0001.rev*.json`、`arch/ARCH-0001.rev*.md`
   - 其它（`docs/`、`dispatch/`、`reqdiscuss/`、`tests/`、大写变体）→ `E_ARCH_EVIDENCE_KIND`
3. 保留 `kind∈{plan,docs}` → `E_ARCH_PLAN_ONLY_CLAIM`（显式声明计划当现状）。
4. 负例三组：`dispatch/C4/prompt.md` 标 `code` → 拒；`DOCS/M2-INPUT-GAPS.md` → 拒；
   `docs/plan.milestones.json` 标 `artifact` → **放行**（这是评审指出的误拒）；`current_state=[]` → 拒。

### P1-6 规模棘轮：基线不能从候选重算

1. `arch/ratchet.json` 的 `lines` 一律取**本轮改动前**的值（用 `git show HEAD:src/codist/<f>.py`
   数行，只在生成基线时用，不写进生产码）。特别核：`arch_register.py` 470、`arch_schema.py` 482、
   `ownership.py` 898（历史登记值，不许改成 1207）。
2. 允许本轮增长，但必须**显式审批**：条目加 `approval: {by, at, capability_ref, lines}`；
   `measured > lines` 时，只有 `approval.lines >= measured` 且 `capability_ref` 非空才放行，
   并记 **`W_ARCH_RATCHET_APPROVED`**（warn，不阻断）；否则 `E_ARCH_RATCHET_GROWTH`。
   本轮审批 `capability_ref` 用：`operator@2026-11-18T19:35+08:00:C4-arch-continue#ratchet-growth`。
3. `due` 语义改成「`current_rev > due` 且仍未降到 `<=400` → `E_ARCH_RATCHET_OVERDUE`」，
   与 receipt 说的一致；`ownership.py` 的旧逾期必须可见（due 保持 20）。

### P1-4 时钟门：扩到真实检查链

1. 扫描集合 = 从 `drawing.CHECK_MODULES` + `portability` 出发，按 `codist` 包内的
   `import`/`from ... import` **传递闭包**求模块集（ast 解析，不执行代码）。
2. 闭包内任何 `date.today()` / `datetime.now()` / `time.time()` 命中且不在允许清单 → `E_ARCH_CLOCK_READ`；
   清单条目 `{path, line, owner, due, reason}`（新增 `reason`，必填非空），`due` 过期同上判。
3. 现有命中点（自己核，别照抄）：`checklist.py:1209`、`checklist.py:1228`、`portability.py:119`、
   `drawing_task.py:61`、`drawing_task.py:379`、`prd.py:210`、`prd.py:777`、`prd.py:641`。
   其中 `prd.py:641` 是写入事件时间戳，不是检查判据 —— 若它落在闭包里，写进清单并在 `reason` 里说明。
4. **缺失文件不许静默跳过**：闭包里的模块文件不存在 → `E_ARCH_CLOCK_READ`。
5. ctx 注入（AC-104.3）本轮**不做**，但要在 `gaps` 里点名「AC-104.3 ctx 注入未完成」，
   owner=supervisor、`retire_at` 用 rev19 正文 G-3 的 M3，**不许**把它写成已绿。

### P1-1 minimal 模式要有 ARCH 侧机器门

`@4` 新增 `mode`（`standard` / `minimal`）与可选 `minimal_waiver{reason, deployments, concurrency}`：

- `mode=minimal` → `components` ≤3、`minimal_waiver.deployments == 1`、`concurrency is False`、
  `waiver.reason` 非空；违反各自报 `E_ARCH_MINIMAL_LIMIT` / `E_ARCH_MINIMAL_WAIVER`。
- `mode=standard` → 不判 minimal（但 `mode` 必填）。
- ARCH rev20 是 `standard`。
- 负例：`mode=minimal` 但 4 组件 / 缺 reason / deployments=2 / concurrency=true，四条都要真拒。

### P1-7 层归属与新增违反

1. `code_registry`：它 import `closure`/`milestones`/`plan`。按 `layers[]` 的 `role/definition`
   选一个**与真实依赖一致**的层（不可声明为 domain），并在 `report-r4.md` 写明理由。
2. `arch_model`/`arch_ratchet` 本轮新增读盘：二选一——① 改成读 `io`（并把真实依赖写清）；
   ② 保持在 domain 但在 `gaps` 里逐条登记 owner+due。**不许两者都不做**。
3. `arch_register` 里对 `violations` 的自报门（`E_ARCH_RATCHET_NEW`）保留，但在 receipt 里改口径：
   它只判「自报的违反项不许新增」，不等于「真实源码越层被机器挡住」；后者登记为 gap（owner/due）。

### P1-8 rev20 内容：G-2/G-3 与迁移切片

1. 对照 `arch/ARCH-0001.rev19.md` §12：**G-2 = S2 / A5**、**G-3 = CheckContext / S3 / M3** 分开写，
   保留原期限与「V5 已逾期（M2）」的可见性；不许合并成一条 G-2/M3。若确要改期，写 `approval`
   风格的字段（`revised_by` / `capability_ref`）并说明谁批准，否则按原期限。
2. `migrations[]` 改成 §12.2 的 **S1–S6** 切片（不是 §12.1 的 T1–T5 目标），`step` 1..6 连续、
   `retire_at` 从正文取（同一时间轴、单调不减）；每行 `id` 用 `S1`…`S6`。
3. 顶部 prose 的 rev20 变更说明同步更新（写「S1–S6 切片」而不是「T1–T5」）。

### P2-1 / P2-2

- `register_file` 的返回里补 `warnings`（不改变 `ok` 判据）；`dispatch/C4/run/07-pair-through-entry.out`
  补一行说明「阻塞码一致」与「warnings 也一致」。
- `dispatch/C4/receipt.md` 过期的数字（「JSON 待授权」「09 退 1」）全部更新到当前事实，
  两个已知设计选择（事件封套 @3 vs 内容 @4；CheckContext 记 gap）各写一句口径。

## 证据（全部重跑，覆盖旧文件）

- `dispatch/C4/run/02-gate-probes.out`：逐门一行，必须包含本轮新增负例
  （空驱动、空 current_state、`dispatch/` 标 code、`DOCS/` 变体、`docs/plan.milestones.json` 放行、
  全 planned + 缺 root、minimal 四条、棘轮成长/审批/逾期）。
- `run/05-clock-scan.out`：闭包集、允许清单命中、清单外新命中、缺失文件。
- `run/06-module-completeness.out`：正向 + 缺 root + 空目录。
- `run/07-pair-through-entry.out`：每个负例在 `check_file` / `register_file` 同码、零事件、零快照。
- `run/10-ratchet-baseline.out`：逐文件列出 `HEAD 行数 / 基线 lines / 实测 / approval`。
- `run/03-arch-check-after.out`：`arch check arch/ARCH-0001.md`（0）与 `--placeholder`（只 `E_PLACEHOLDER_MISSING`）。
- `run/04-target-tests.out`：`python -m unittest tests.test_arch_schema tests.test_arch_schema_versions
  tests.test_arch_evidence tests.test_arch_drivers tests.test_arch_layers tests.test_arch_layers_declared
  tests.test_arch_register tests.test_arch_models_declared tests.test_arch_v4_gates tests.test_arch_cli_json
  tests.test_arch_review tests.test_arch_e2e tests.test_arch_confirmation tests.test_arch_build_buy
  tests.test_arch_rollback tests.test_arch_snapshot tests.test_arch_selection tests.test_arch_impact_gate
  tests.test_arch_novice`（全部 OK）。

## 收据

- `dispatch/C4/receipt.md` 更新：逐条 P1/P2 → 判据 → 代码位置 → 证据；旧数字全部改对。
- `dispatch/C4/report-r4.md`：`STATUS: done|blocked`、退出码、`arch_hash`、字节数/sha256、
  组件/模块计数、本轮是否还有「记一笔」的分句（列出来）。

## 硬规矩

- 不许为了让测试变绿删既有断言；只许因 schema 升级修夹具。
- 某条确实做不到就写 `blocked.md` 说明卡在哪一行代码，不许把未验写成已验。
