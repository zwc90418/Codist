# 自评审提示词（REVIEW-BASIS r2 复审）

你是独立只读代码评审者（不要修改文件，也不要运行测试套件）。

## 本轮复审目标

逐条复核上一轮（`dispatch/M9/REVIEW-BASIS/review-r1.md`）提出的 5 条 P1 + 3 条 P2 是否全部彻底修复、且未引入新缺陷：

1. **P1 #1（实际运行通道取 `dispatch.started`）**：`review_schema.worker_channel_from_context` 改为只取 `dispatch.started.payload["runner"]`（关联同一 `dispatch_id` 的 `dispatch.requested` 核对 `kind == "worker"` 与 `target == task_id`），`dispatch.started` 缺失或缺 `runner` 一律返回 `None`（fail-closed）；并补测「请求 A、实际启动 B、评审 B → False」「缺 started / 缺 runner → False」。
2. **P1 #2（不按任务名借用其他派发）**：显式 `dispatch_id` 命中账本但 `target` 不符 / 非 worker / 缺 `started.runner` / 与 `code_facts` `run_id` 冲突时一律返回 `None`；当 `dispatch_id` 是非账本评审/探针 ID（如 `RELEASE-PROBE`）时，不再按任务名猜最近一次，而是仅当 `bundle.code_facts` 的 `arch_check.output` / `tests.gates[*].output` 指向**唯一** `run/workers/<run_id>/...` 且账本中**唯一**一条同 `task_id` 的 worker `dispatch.started.runner.run_id == run_id` 匹配时才采纳；多 `run_id` 冲突或无绑定一律 `None`。
3. **P1 #3（限定三栏 + 仅采纳经 PRD 核实锚点）**：`review_schema.coverage_from_lenses` 仅遍历 `_LENS_NAMES = ("biz", "break", "arch")` 且仅提取 `req/req_refs/ac/ac_refs`；忽略未登记 section 及行内 `anchor/anchors/task/tasks`；`review_inputs.trace_anchors` 不再采纳 `traces.anchors`。
4. **P1 #4（重算 `prd_hash` 绑定正文）**：`review_inputs._read_prd_block` 要求图纸 `prd` pin 具备合法 64 位 `hash`，对 JSON 与 Markdown 两条路径都重算 `canonical.prd_hash(block)` 并核对相等；不匹配时仅清空 anchors，不清空其余三面。
5. **P1 #5（签字副本校验全部不可变运行字段）**：`review_report._same_run_receipt` 统一校验 `schema/type/stage/input/mode/rubric/findings` 与 `reviewer.channel` 严格相等，并同时复用于 `verify_run_evidence` 与 `latest_completed_round`；`tests/test_review_schema.py` 补测合法签字副本放行与篡改 `findings` 独立副本报 `E_REVIEW_RECORD_STALE`。
6. **P2 #6（结构损坏 fail-closed）**：`review_inputs.trace_anchors` 严格校验 `req_refs`、`requirements`、`req_id`、`source_refs` 为 `list`/`str`；`requirements: 1` 或字符串型 `source_refs` 返回 `()` 不抛异常、不拆字符。
7. **P2 #7（逐级 reparse-point 检查）**：`review_inputs._safe_repo_file` 对 `root` 下所有祖先目录及目标文件逐级校验 symlink 与 Windows `FILE_ATTRIBUTE_REPARSE_POINT`，拒绝 `prd/` junction 等非权威路径。
8. **P2 #8（brief 短版保留独立性缺失原因）**：`independence_from_proof` 缺失项采用固定短语，`run_brief` 在 REQ/AC 超长触发计数回退时原样保留完整 `independence_note`，且严守 `<= MAX_BRIEF_CHARS`（600）。

## 最新验证收据

- 行数：`review.py` 2099/2102、`review_schema.py` 965/976、`review_inputs.py` 139/400、`review_report.py` 399/400。
- `C-01`（`DRW-0027/T01` `RELEASE-PROBE` 已重跑且清理探针文件）、`C-02`（61 OK）、`C-03`（49 OK）、Targeted（106 OK）、`C-04`（13 gates `ALL GREEN`）。

## 复审要求

请只读查看最新 `git diff`、`tests/test_review_schema.py` 与 `dispatch/M9/REVIEW-BASIS/run/C-01.out`（不要修改文件，不要运行测试套件）：
- 逐条核对 r1 的 5 P1 + 3 P2 是否已关闭；
- 检查本次修复是否引入新的 P0/P1/P2 问题；
- 输出格式：findings 表格（如有）+ 末行 `SUMMARY: P0=<n> P1=<n> P2=<n> P3=<n> VERDICT=<pass|pass-with-notes|fail>`。
