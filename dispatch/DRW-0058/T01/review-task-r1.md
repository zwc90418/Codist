# 只读独立评审任务（R1）：DRW-0058 / T01「门禁一致性 A1+A2：受理钉 basis + 收口两栏」

你是一名只读评审者（`gpt-6.2-astra`，read-only）。**严禁修改任何文件、严禁运行测试套件（会挂死）**；只阅读源码、图纸、PRD 与测试代码做三遍静态评审，并给出明确结论。

## 评审范围（仅审查本任务写集）

请只审查以下 7 个本任务文件（工作树中若存在并行任务的未提交改动如 `review_channel.py`、`review_transport.py`、`test_doc_review_run.py`、`dispatch/M10/status.md`，请忽略，不在本任务写集内）：

1. `src/codist/closure_policy.py`（新建，domain 层，硬顶 ≤400 行，实测 391 行）
2. `src/codist/ledger_shapes.py`（修改，硬顶 ≤605 行，实测 605 行，+0）
3. `src/codist/ledger_core.py`（修改，硬顶 ≤1106 行，实测 1106 行，+4）
4. `src/codist/submit.py`（修改，硬顶 ≤720 / ≤726 行，实测 720 行，+8）
5. `src/codist/closure_model.py`（修改，硬顶 ≤933 / ≤936 行，实测 918 行，-12）
6. `src/codist/closure.py`（修改，硬顶 ≤1513 行，实测 1506 行，+6）
7. `tests/test_m10_gate_consistency.py`（新建，覆盖 C-01 / AC-221 c1 与 C-02 / AC-221 c2）

## 对照权威契约

- `drawings/DRW-0058.md` 的 T01 块（`D-01`…`D-07`、`C-01`/`C-02`、`W-01`…`W-03`、`must_not`、`done_when`）
- `prd/PRD-0001.md` 中的 `REQ-195` 与 `AC-221`（c1/c2 为本任务，c3/c4/c5 归 T02）
- `AGENTS.md` 中的四条硬规矩与架构纪律（M1 + R1–R22）

## 重点核查清单

1. **Pass 1（契约与需求）**：
   - A1：`task.accepted.basis` 是否严格为加性可选键 `{policy_id, drawing_rev, drawing_hash, dispatch_id, receipt_sha256, red_refs[]}`；历史无 `basis` 的 `task.accepted` 是否完全向后兼容；畸形/缺键/非 64 位小写十六进制/未知 `policy_id` 是否在 `ledger_core.validate_payload` 与 `submit` 入口以 `E_LEDGER_SCHEMA` 拒绝；顶层缺 `task_id` 是否仍保 `E_SEGMENT_TAMPERED`。
   - A2：`closure_policy` 是否维护 `legacy@1` / `gate-consistency@2` 闭集映射，未知 `policy_id` 是否按 fail-closed 抛 `E_FIELD_OUT_OF_RANGE`（不静默降级、即便全绿任务也不漏检）；`closure._collect_fixed` / `_public` / `_print_text` 是否并列输出「历史」与「当前」两栏且互不掩盖；既有三栏（verified / 性质豁免 / R1 限期例外）、`exits[]`、`legacy_evidence_digest`、`evidence_digest` 是否均未改变语义。
2. **Pass 2（边界、假绿假红与回归风险）**：
   - `submit.accept_code` 在无 `drawing.validated` 且未显式传 `basis`/`policy_id`/`red_refs` 的旧夹具中是否保持既有返回形状，而在已验证图纸/显式 `basis` 场景下是否严格钉入并校验 6 键及派发/收据/图纸一致性。
   - `closure_policy._eval_red_flip_legacy` 与 `_eval_red_flip_current` 是否正确处理 `expect_code` 永久负例（两栏均不可翻绿）、跨任务隔离、确定性排序与未执行步骤。
   - `tests/test_m10_gate_consistency.py` 是否离线、临时根、注入时钟、不读真仓 `ledger/`/`drawings/`、未 mock 判定本身、逐字覆盖 `test_acceptance_pins_basis` 与 `test_closure_two_columns`。
3. **Pass 3（架构纪律 M1 + R1–R22）**：
   - `closure_policy.py` 是否纯 domain 层（无盘读写、无事件写入、无墙钟、不依赖 `service`/`io`/`cli`/`closure_model`/`ledger_core`，无循环依赖 R2）。
   - 行数是否全部在硬顶之内；写集外/forbidden 路径是否均未触碰。

## 输出格式要求

请在答复开头给出清晰摘要块：
- `verdict: pass` 或 `verdict: fail`
- `counts: P0=<n>, P1=<n>, P2=<n>, P3=<n>`

然后逐条列出 finding（如有），每条含 severity（P0/P1/P2/P3）、`file:line`、规则编号（如 R2/R4/R6/AC-221）、具体问题描述与修复建议。若无 P0/P1/P2，请明确写 `P0=0, P1=0, P2=0`。
