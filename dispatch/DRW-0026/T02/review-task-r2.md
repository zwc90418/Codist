# Code Review Request (Re-review #3 Final Confirmation): DRW-0026 T02 (r2) — L4 收口清债台账

你是只读独立代码评审者。**严禁修改任何文件，严禁运行测试套件（`unittest`/`pytest` 会挂死）**；只阅读源码、图纸与 PRD 并复核 Round 3 全部 8 条 finding（3 P1 + 5 P2）的修复情况与是否引入新缺陷。

## 1. 评审范围

- `src/codist/ledger_close.py`（387/400 行，`service` 层）
- `src/codist/ledger_view.py`（396/400 行，`service` 层）
- `src/codist/ledger.py`（140/400 行，`cli` 层）
- `src/codist/ledger_query.py`（392/400 行，未改动）
- `tests/test_ledger_query.py`
- 上轮评审记录：`dispatch/DRW-0026/T02/review-r2-round3.md`

## 2. Round 3 逐条修复对照（请逐项复核）

- **R3-P1-1（缺可验块的已闭图不再按 `ms != milestone` 提前跳过）**：`src/codist/ledger_close.py:147-153` 先判定 `if reg is None or not block: _reject_stage(...)`，确认已闭图块可验后再做 `ms != milestone` 分支过滤；补充已闭 M10 不可验图拒绝反例（`tests/test_ledger_query.py`）。
- **R3-P1-2（`milestones/PLAN` `@2` 补审字节核验）**：`src/codist/ledger_close.py:259-266` 在 `is_two and kind == "milestones"` 时核对 `docs/plan.milestones.json` 原始字节的 `sha256`、`bytes_len` 及 `content_hash(plan) == payload.get("plan_digest")`，摘要不符则保持 `unconsumed=True`；补充 `PLAN.rev1.review.json` 仅篡改 `sha256` 仍列欠账反例。
- **R3-P1-3（迟到旧版 `deferred` 不可复活新版已验收任务）**：`src/codist/ledger_close.py:339-352` 维护 `max_rev[(owner, task_id)]` 跨 `task.skipped`/`task.resumed`/`task.accepted` 跟踪最高版本，旧版事件（`rev < max_rev`）直接忽略；补充 rev2 `accepted` 后追加迟到 rev1 `deferred` 回归用例。
- **R3-P2-4（断链/目录队列文件 fail-closed）**：`src/codist/ledger_close.py:91` 在 `SupervisorQueue.read()` 之前调用 `_check_file_kind(root / supervisor_queue.QUEUE_PATH, supervisor_queue.INVALID)`，利用 `os.path.lexists(path) and not path.is_file()` 拦截断链符号链接与目录（退出 2）；补充目录型 `queue.json` 反例。
- **R3-P2-5（当前工作稿漂移时 `@2` drawing 历史补审可回退真实归档）**：`src/codist/ledger_close.py:249-256` 对 `is_two and kind == "drawing"` 走 `_retro_record_problems(..., binding=BINDING_SUPERSEDED)` + `_placeholder_problems`，并在截止时刻无更高版时经 `_verified_drawing`（工作稿优先、同版漂移回退 `drawings/archive/<id>.rev<rev>.md`）核验 `sha256`/`bytes_len`；补充工作稿漂移 + 真实归档仍消费补审正例。
- **R3-P2-6（`resume_hints` 按四元组匹配不串版）**：`src/codist/ledger_close.py:337,353` 将 `hints` 键从 `(drawing_id, task_id)` 收紧为 `(drawing_id, task_id, revision, skip_seq)`；补充迟到 rev1 `deferred(resume_after=T01)` 不污染 rev2 `T02`（`ready_to_resume=False`）回归用例。
- **R3-P2-7（篡改归档反例确保读取归档）**：`tests/test_ledger_query.py:1234-1275` 将 `DRW-0002.md` 写为 rev2，使 rev1 查找必然命中被篡改声称 `M8` 的 `drawings/archive/DRW-0002.rev1.md`，验证篡改归档验哈希失败后无法隐藏 rev1 延期债。
- **R3-P2-8（未来升版反例用完整 schema 合法 `@2` 报告隔离 `sha256` 判据）**：`tests/test_ledger_query.py:1171-1188,1284-1313` 构造 `make_at2` 并内置断言 `review_schema.validate_report(rep)[0] == []`；先验证匹配 `sha256` 确实被消费（不在 `review_debt`），再仅替换 `sha256` 验证升版前后均保持 `unconsumed=True`。
- **督导遗留 P2-14（W-05 退出码表述冲突）**：属督导侧图纸草稿遗留（写集外，禁写），本轮将在评审落盘后的 `report-r2.md` 遗留项单列上报督导（注意：按硬规矩 3，`report-r2.md` 只能在本次最终评审落盘后才写，因此当前尚未存在属合规流程）。

## 3. 输出要求

- 核对上述 8 条修复是否全部关闭、是否存在新引入的代码/测试缺陷。
- 每条剩余或新发现的代码/测试 finding 标明级别（`P0`/`P1`/`P2`/`P3`）、`file:line`、引用合同条目及复现路径。
- 明确说明 `P2-14`（督导侧图纸草稿 W-05 表述）单列为督导遗留，不计入代码/测试 finding。
- 末尾必须给出汇总计数：`P0=<n>, P1=<n>, P2=<n>, P3=<n>`。
