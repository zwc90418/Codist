# FIX-P2A 第 1 轮只读评审题面

你是本轮施工的**只读**评审者。只读本仓文件、不跑测试套件（全量套件会挂死）、不修改任何文件；
结论直接写到 stdout（由 `codex exec -o dispatch/FIX-P2A/codex-r1.md` 落盘）。

## 评审对象

本轮合同：`dispatch/FIX-P2A/prompt.md`。实现与证据：

- `src/codist/review_schema.py`：`TYPES` 五类（顺序 prd/arch/milestones/drawing/code）、
  `TYPE_CHOICES` 仍留 `custom` 字段位、`ARTIFACT_KINDS` 加 `code`、`CODE_ARTIFACT_NOTE`。
- `src/codist/review_model.py`：`code` 的三轴语义（无注册版本轴 → `mode=baseline`、
  `rev=1`、id 取文件 stem）。
- `src/codist/review_channel.py`、`src/codist/review_rubric.py`：文档口径同步。
- `src/codist/prd_revision.py`：已收口图不追溯（显式 `drawing.closed` 或所属
  `milestone.closed` + 注册时 `drawing.validated` 的 prd pin 精确相等）与 `scan --json`
  的 `findings`/`gaps`/`stale_drawings`/`historical`。
- `tests/test_worker_contract.py`：AC-152 `ReviewEntry.test_c1`…`test_c5`。
- `tests/test_prd_revision_closed.py`：收口图不追溯 / 未收口照报 / 收口 hash 对不上照报。
- `tests/test_m6_review.py`、`tests/test_contract_e2e.py`、
  `tests/test_capability_claim_binding.py`、`tests/test_code_capability_trace.py`、
  `docs/capability-baseline.json`：旧四类断言与能力基线的同步。
- `skills/codist-flow/SKILL.md`、`docs/M6-REVIEW-REQUIREMENTS.md`：文案同步。
- 证据：`run/01-ac152.out` … `run/06-ledger.out`、`run/gates.log`。

## 必须逐条核的判据

1. **AC-152 c1–c5 是真测试**：不空断言、不 `assertTrue(True)`、不只测 mock。
   - c1：`custom` 明确拒绝且非零退出，含「不支持」文案；
   - c2：五个合法 type 都进入检查（`check_type` 放行 + 最小合法 `@2` + `review check`）；
   - c3：向 `artifact` 写入返回拒绝码；
   - c4：`skills/codist-flow/SKILL.md` 列出的 `codist.review` 子命令在真实 CLI 存在；
   - c5：完整 `@2` + `type="code"` 通过，缺 `mode`/`stage`/`coverage`/`pins` 被拒。
2. **code 走同一份 @2 契约**：`check_type("code")` 放行；`review check`/`review run`
   的 code 语义自洽；没有为了旧断言把 `TYPES` 改回四类；`code` 的 artifact/pins
   语义是否写清（不引入注册表）。
3. **已收口图不追溯的判据**：是否要求 `(id, rev, drawing_hash)` 在
   `drawing.validated` 精确命中、`prd` pin 与注册时 pin 逐项相等、并有收口事实；
   没收口 / 收口 hash 对不上 / pin 被改写是否仍报 `E_PRD_HASH_MISMATCH` 且 exit 2；
   `--json` 的 `historical` 是否只含被豁免的收口图，`findings`/`gaps`/`stale_drawings`
   里不再出现；`tests/fixtures/prd-revision/{stale,early,unknown}` 退出码未改、
   `close-bootstrap` 仍 0。
4. **证据可复核**：`run/03-scan-real.out` exit 0 且 6 张收口图在 historical；
   `run/04-unittest-all.out` 除已知 `test_t12fix2_write_isolation` 那条 P2 债外
   0 failures / 0 errors；`run/gates.log` 只追加、非 `ANNOTATION` 行带 `out=` 与
   64 位 sha256、无精确时刻；`report.md` 只在评审落盘后出现。
5. **硬规矩**：范围（未碰 `prd/`、`arch/`、`drawings/`、`ledger/`、`reviews/`，不 Git）；
   不伪造证据；新增能力 `cli:codist.prd_revision#opt:--json` 的 `claimed_by`（AC-54）
   真实可解析；旧测试没有被删除或放宽断言。

## 输出格式

先给结论行：`P0=<n> P1=<n> P2=<n> P3=<n>`。
每条 finding 写成 `[P0|P1|P2|P3] file:line 一句话`，并给可执行修法；
没有 finding 就写 0。P3 只需记录、不阻塞。
