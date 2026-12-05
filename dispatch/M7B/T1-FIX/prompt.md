# M7B T1-FIX：按 astra r1 修 T1（不进入 T2）

你是 T1 修复 worker。`dispatch/M7B/T1/review/codex-r1.md` 判 **P0=0 / P1=5 / P2=3**；本轮逐条修复，不注册、不碰账本/PRD/ARCH/图纸/评审/REGISTRY/Git，不调用 codex。T2 worker 可能同时在跑，**不要碰 T2 文件**（`slice_digest.py`、`prd_revision.py`、`review_checks.py`、`arch_evidence.py`、`drawing_arch_pin.py`、`tests/test_slice_digest*`、`tests/fixtures/slice-digest/**`）。

## 必读

- `dispatch/M7B/T1/review/codex-r1.md`
- `dispatch/M7B/T1/prompt.md`、`dispatch/M7B/T1/draft-report.md`
- 设计 §2.3、§3 T1
- 被点源码/测试：`src/codist/declarations.py`、`drawing_checks.py`、`drawing_registry.py`、`plan_inputs.py`、`closure.py`、`arch_register.py`、`debt_due.py`、`arch_clock.py`、`arch_layers.py`、`tests/test_gate_decoupling.py`

## 允许写

- 原 T1 写集（`src/codist/{codes,drawing_codes,debt_due,arch_model,arch,arch_register,arch_layers,arch_clock,arch_review,closure,plan_inputs,declarations,drawing_schema,drawing_checks}.py`、文档/基线/T1 测试）
- **额外**：`src/codist/drawing_registry.py`（仅 P1-1 父快照 schema）
- 必要旧测试：`tests/test_arch_clock_shape.py`、`tests/test_arch_layer_imports.py`、`tests/test_arch_review.py`（只改整数 `due` 夹具/期望，改成新格式或明确 legacy identity）
- `tests/test_capability_claim_binding.py` 已由督导把 399 改 402；不要回退，更新 T1 报告计数即可。
- `dispatch/M7B/T1-FIX/**`、`dispatch/M7B/T1/draft-report.md`

**禁区**：`prd/**`、`arch/**`、`drawings/**`、`ledger/**`、`reviews/**`、`OWNERS.json`、`arch/ratchet*`、T2 文件、Git。

## 逐条修复

### P1-1 父版本可冒报
- `drawing_registry.prior_revision` 返回父块必须带**已注册的父 `schema`**（从与登记 hash 匹配的父正文/归档取 `codist/drawing@<n>`，不是 artifact JSON 的 `codist/drawing-json@1`）。
- `declarations.effective_task_schema`：父 schema 缺失/与 `legacy_schema` 不符/父任务不存在时一律 `E_LEGACY_TASK_MODIFIED`，不得返回 legacy 版本放行。
- `drawing_checks` 必须把真实父 schema 注入，不允许只读探针在父版本缺失时返回 1。
- 补真实 `amend` 反例：父任务字节相同但父 schema 缺失 → 拒；父 schema 与声明不符 → 拒；断言不生成新 revision。

### P1-2 旧任务没有按父版规则验
- `drawing_checks.py:172` 的 `check_deliverable_trace` 仍按顶层 `@7` 对所有任务跑；改为按 `task_versions[position]` 只对 `>=7` 的任务跑（旧任务按父版规则），同时保留图级 @7 规则。
- 补一个 `@2` 历史任务（交付物无 `req_refs`/`infrastructure`）与一个新增 @7 任务同图的用例：旧任务不判 `E_DELIVERABLE_NO_REQ`，新增任务必须判。

### P1-3 收口拿未注册 ARCH 草稿
- `plan_inputs.load_arch` 不再“第一个可解析 `ARCH-*.md`”；改为从**已验证账本**的 `arch.registered` 事件取最新已注册 revision + 快照 hash，并核对 `arch/ARCH-0001.rev<n>.md` 字节；读不到/哈希不符返回 `None` 或明确错误。
- `closure.py` 在存在 `src/codist` 时，ARCH 读不到/快照不可核必须产生阻断，不得静默跳过严格完备性。
- 补用例：`arch/ARCH-0001.md` 草稿 rev26、账本最新 rev25、快照哈希不符 → 收口阻断；已注册快照与账本一致 → 通过（可用临时根/夹具，不写真实账本）。

### P1-4 整数 `due` 身份判错
- 不得用“当前 ARCH revision < 26”推断存量；以**冻结存量记录的显式身份**（表 + 条目路径 + 原值）兼容，当前三张表为空则**新增整数一律 `E_DEBT_DUE_BINDS_REV`**。
- 三表检查与 `closure.check_debt_tables` 共用同一判据；旧测试里的整数 `due` 夹具改成双锚，或明确登记为 legacy identity（不能靠版本数字）。
- 补反例：ARCH rev25 下新增 `due: 25` 仍报 `E_DEBT_DUE_BINDS_REV`。

### P2-1 畸形 ratchet 行
- `arch_register.py:223` 的 `{"path": p, **r}` 不允许行内 `path` 覆盖表键；先验行形状；`closure.py:846` 只有缺 `due` 才免检，显式 `null`/非法值返回 `E_ARCH_RATCHET`。补两条临时根反例。

### P2-2 旧图测试 CLI 接缝
- `tests/test_gate_decoupling.py` 的正例/`rev1` 反例从 `drawing` CLI 进入，分别断言退出码、具体 finding、是否生成新 revision；不要直接调 `amend_file`/`run_checks` 冒充 CLI。

### P2-3 迁移测试不能发现旧码丢失
- `tests/test_gate_decoupling.py:555` 固定迁移前集合或排序摘要；断言当前集合只增加合同列出的 3 个新码，删一个旧码必红。

### 报告
- 更新 `dispatch/M7B/T1/draft-report.md`：P1/P2 逐条落点；全量失败数按实数（39 failures + 19 errors = 58 总计，扣除 `test_capability_claim_binding` 后 57，不是“其余 58”）；明确 `tests/test_capability_claim_binding.py` 由督导授权改 402。
- 跑定向：`test_gate_decoupling`、`test_arch_clock_shape`、`test_arch_layer_imports`、`test_arch_review`、`test_drawing_amend`、`test_arch_register`；再跑 `unittest discover`（记录真实失败归因）。
- 不改 Git，不写 `report.md`；完成写 `dispatch/M7B/T1-FIX/fix-report.md`，回复 `T1FIX_DONE` 或 `BLOCKED`。
