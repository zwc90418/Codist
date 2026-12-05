# 图纸起草合同：DRW-0058 rev1（M10B 门禁一致性与跨派发前报）

本班职责：起草**一张可注册的图纸候选**。你**只**写两个文件：

- `dispatch/DRW-0058/DRW-0058.rev1.md`（图纸候选：散文 + 完整 `codist-drawing` 机器块）
- `dispatch/DRW-0058/author-report.md`（回执）

**其余一律只读**：不改 `src/**`、`tests/**`、`drawings/**`（含 REGISTRY）、`prd/**`、`arch/**`、`ledger/**`、`reviews/**`、`dispatch/**` 下任何其它文件。不注册、不写账本、不签名、不跑全量 discover。

## 0. 先读（全部只读，按顺序）

1. `prd/PRD-0001.md` 机器块里 `REQ-195`、`AC-221`、`REQ-202`、`AC-228` 原文（**逐字读，判据只能来自它们**）。
2. `dispatch/M10/status.md` 里 2026-12-01～12-02 关于 A1/A2/A3/A4/A6、replay-basis、`task.accepted.basis`、收口两栏的历史段。
3. `drawings/DRW-0054.md`、`drawings/DRW-0057.md` —— **机器块格式模板**（任务键、`steps[].run`、`deliverables`、`traces`、`touches`、`declarations`、`architecture.entrypoints`/`wiring` 写法）。
4. `src/codist/closure.py`、`closure_model.py`、`drawing.py`、`submit.py`、`dispatch.py` —— 现状（只读）。
5. `arch/ARCH-0001.md` modules/layers 段、`arch/ratchet.json`（行数基线，注意：rev67 基线已等于实测，**任何净增都要在图纸里声明预算**）。

## 1. 图纸内容硬要求

- `schema:"codist/drawing@7"`、`drawing_id:"DRW-0058"`、`revision:1`、`milestone:"M10B"`、`entry:"T01"`。
- `prd` 钉：`{"id":"PRD-0001","rev":52,"hash":"8b10072bd2171fd01043e8e3a922247ba716b01545ec5fb5bbe186ac0dab97c7"}`；
  `architecture.arch` 钉：`{"arch_id":"ARCH-0001","revision":67,"hash":"9006e740ed1d41a857faa2bce5ce052db52104061e7a653adf8da5de0d106133"}`。
- `scope.req_refs`: `["REQ-195","REQ-202"]`；`scope.ac_refs`: `["AC-221","AC-228"]`。
- 任务按职责切分（**不要塞进一个任务**），建议 3 个：
  - `T01`（gate 一致性 A1+A2）：受理时把规则版本钉进 `task.accepted.basis`；收口按 `policy_id` 选纯判定函数并输出「历史 / 当前」两栏。
  - `T02`（gate 一致性 A3+A4+A6）：红绿配对单位 = 同任务同断言的一次修前红 + 一次修后绿；负例在编写期阻断；删除 replay-basis 过渡件后收口仍判得出。
  - `T03`（`kind:"fix"`）：跨派发 delta 前报 —— 新派发可用同任务最近一份已落盘报告作 delta 前报；工具判定最近报告；指定更早报告或跳过中间轮次必须拒绝。
- 8 条 case 的 `run.cmd` **逐字**照 PRD，`run.id` 从 `C-01` 连续编号，`expect_exit: 0`：
  - AC-221：`tests.test_m10_gate_consistency.GateConsistency.test_acceptance_pins_basis` / `test_closure_two_columns` / `test_pairing_unit` / `test_negative_blocks_at_authoring` / `test_replay_basis_retired`
  - AC-228：`tests.test_m10_cross_dispatch.CrossDispatch.test_accept_latest_persisted_same_task_report` / `test_reject_explicit_older_report` / `test_reject_skipped_intermediate_round`
- `writes`/`touches`/`deliverables` 精确到文件，交付物带 `req_refs`。新增文件优先（R16）：若某簇逻辑明显应独立成文件（例如收口两栏投影、基线对比、跨派发报告选择器），新起文件，不要继续堆 `closure.py`。
- **行数预算**：`arch/ratchet.json` 现等于实测（closure 1500、closure_model 930、drawing 1676、submit 712、dispatch 791）。图纸必须逐文件写「净增/净减」预算；净增合计尽量压到 ≤60 行，并说明每一行为什么不能放进新模块。**改基线/申请额度是督导的事，你不要在图纸里改 ARCH**。
- `forbidden` 写清：`prd/**`、`arch/**`、`drawings/**`、`ledger/**`、`reviews/**`、`dispatch/**`、`src/codist/review*.py`（并行图 DRW-0056 的写集）、`src/codist/supervisor_*.py`（并行图的写集）、`channel_adapter.py`、`worker.py`、`process_tree.py`。
- 边界写进 `must_not` 或 step 的 `expect`：① 不收窄任何既有验收、不删既有断言（删 replay-basis 过渡件只删过渡实现，不删判据）；② 不改 code 三栏与 `exits[]` 业务出口语义；③ 不改 `task.accepted` 既有字段语义（`basis` 是**加性**键）；④ 不动 `docs/closure/replay-basis/` 的历史记录，只删代码里的过渡判定；⑤ 跨派发只读已落盘报告，不改报告内容。
- 必须有一节写**回填/退役**：replay-basis 过渡件删除后，旧收口记录如何只读保留、新收口如何不依赖它。

## 2. 自证（把命令与退出码原样写进回执）

在仓根 `F:\codist`（`$env:PYTHONPATH='F:\codist\src'`）：

1. `py -X utf8 -m codist.drawing check dispatch/DRW-0058/DRW-0058.rev1.md --root . --stage list`
   目标：**只剩一条** `E_PLACEHOLDER_MISSING`（占位由督导注册前补），其余零 finding。
2. `py -X utf8 -m codist.arch check arch/ARCH-0001.md --root .` → exit 0。
3. 量 `closure.py`/`closure_model.py`/`drawing.py`/`submit.py`/`dispatch.py` 当前行数，回执里给出预算表。

## 3. 回执 `dispatch/DRW-0058/author-report.md`

结论先行 → 每个任务覆盖哪几条 AC/case（逐条）→ 8 条 case 命令与 PRD 原文一致性自查表 → 行数预算表（现状/目标/净增/为什么）→ `drawing check`/`arch check` 实际输出 → 回填/退役计划在哪一节 → `git status --porcelain` 只出现你写的两个文件。
