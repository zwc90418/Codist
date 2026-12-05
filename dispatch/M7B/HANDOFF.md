# M7B 无人化值守交接（2026-11-22 04:10 +08:00）

## 结论

- **已落地并提交**：T1（`11e531f`，24 files）。`test_gate_decoupling` 8/8、定向 82 tests OK、T1-FIX astra r4 `P0=0/P1=0/P2=0`。
- **未完成、未提交**：T2、T3 代码在共享工作树；T0 契约未注册；T4–T6 未开工。**当前工作树不是可收口状态。**
- 阻塞根因不是 worker 通道，而是 T0 的跨图属主（DRW-0008/0016）与注册前评审/账本门；已记录绕过，未伪造注册。

## 当前工作树（未提交）

- T0 草稿：`prd/PRD-0001.md` rev35、`arch/ARCH-0001.md` rev26、`docs/MILESTONES.draft.md`、`drawings/DRW-0022.md`、`arch/impacts/PRD-0001.rev35__ARCH-0001.rev26.json`、`reqdiscuss/codist/2026-11-21-m7b-impact-alignment.md`、coverage/claims/anchors。
- T0 绕过：`arch/grants/GRANT-M7B-T0-T01..T06-2026-11-22.json`、`dispatch/M7B/BYPASSES.md`。
- T2：`src/codist/slice_digest.py`、`prd_revision.py`、`review_checks.py`、`arch_evidence.py`、`drawing_arch_pin.py`、`tests/test_slice_digest*`、`tests/fixtures/slice-digest/`。
- T3：`src/codist/impact_cone.py`、`impact_cone_inputs.py`、`impact_points.py`、`arch_impact.py`、`tests/test_impact_cone.py`；T3-P0 已修 `arch_impact` 四点位前置 `@2`、封新 `@1`、输入基线完整性；`tests.test_impact_cone` 现 **7/7 OK**（含 P0/P1-1 回归）。T3-P0 r3 复审 **P0=0**：`impact.py --revert-of` 已不能写适用新对 `@1`；`tests.test_impact_cone` **7/7 OK**。但仍有 **P1=4/P2=2**：`ledger_seq` 可选、旧图 scope 退化、二阶同组件未定点、`record --write` 里程碑/自检；报告未单列 `423 != 402` 的 21 个 CLI 能力。
- 证据：`dispatch/M7B/T0*`、`T1*`、`T2*`、`T3*` 各目录；`dispatch/M7B/OPS-LOG.md`。

## 测试事实

- `T1`：`tests.test_gate_decoupling` 8/8；定向 82 OK；`doctor` 0；`arch check` 因 PRD35 未注册 exit 2。
- `T2`：`test_slice_digest` 7/7 OK；`02-targeted` 189 tests / 5 failures（3 条 M6 pin/快照、1 条债务、1 条 T0）；全量 3405 / 57 failures + 19 errors（主要 T0/T1 树）。
- `T3`：`test_impact_cone` 5/5（P0 修复前）；T3-P0 新用例 7 tests 当前 2 fail/1 error，未验证。
- 真实仓 `impact_cone check --pair PRD-0001.rev35__ARCH-0001.rev26` 因 rev35/26 未注册报 `E_IMPACT_CONE_MISMATCH`；这是 T0 未注册的事实，不是 T3 伪造。
- T0 `drawing check` 仍 4 条 `E_OWNER_DUPLICATE`：`arch_clock`/`arch_evidence`/`arch_register` vs DRW-0008，`review_checks` vs DRW-0016。

## 评审状态

- T1 r4 pass（`dispatch/M7B/T1-FIX/review/codex-r4.md`）。
- T2 r1 **P1=5/P2=3**（`dispatch/M7B/T2/review/codex-r1.md`）；T2-FIX 后 r1 仍 **P1=4/P2=2**（`dispatch/M7B/T2-FIX/review/codex-r1.md`）；T2-FIX2 已尝试但未复审。
- T3 r1 **P0=1/P1=5/P2=3**（`dispatch/M7B/T3/review/codex-r1.md`）；T3-P0 只修到一半，未复审。
- T0 r1 **P1=7/P2=5**；T0-FIX 已修，但未复审 r2；T0 仍 blocked。

## 下一步（按优先级）

1. **先修 T3-P0 的测试 fixture**：`test_p0_four_points_old_cli_and_grants` 的 milestones 草稿缺 `from_state/to_state/req_refs`、`scale_hint.mode`；修好后再复查 P0 强门。
2. **T3 复审**：P0 必须 0；未被强门绕过的 `@1` 写入要真实封住。
3. **T2-FIX2 复审**：4 P1 未关（drawing_arch_pin 同版短路、slice 缺 statement/criterion/ADR、必需 pin 丢 rev/hash、milestone object.kind）。
4. **T0 注册**：在 DRW-0008/0016 做正式 handover，或由操作员续期 B-02；不要伪造 ledger/REGISTRY。
5. T4/T5/T6 未开工；不要从当前失败树直接收口。

## 用户决策点（阻塞）

T0 正式注册需要修改两张已收口图 DRW-0008 / DRW-0016，把 `arch_clock` / `arch_evidence` / `arch_register` / `review_checks` 的属主移交给 DRW-0022，并追加 `drawing.reopened` / `drawing.amended` / `drawing.validated` 事件；这是改已收口契约与账本的结构性动作，不属于开发期“随手绕过”的范围。另一条路是继续 B-02 的永久性开发绕过，但 T6 无法诚实收口。需要操作员选择：

- **A**：授权对 DRW-0008 / DRW-0016 做正式 handover（会新增账本事件、需要改两张旧图）；
- **B**：继续 B-02 绕过，T0 不注册、T6 不能按设计收口，后续只做代码/测试；
- **C**：暂停 M7B，保留当前 WIP。

在得到选择前不再启动 T4–T6。

## 运行通道

- agy：`gemini-4-neon --effort high`，需 `HTTP(S)_PROXY=http://127.0.0.1:7897`，worker 需 `--dangerously-skip-permissions`（headless 无法交互授权）。
- reviewer：`codex gpt-6.2-astra` high；只读；不要全量套件。
- 当前无后台 worker 在跑；所有 agy 进程已停。
