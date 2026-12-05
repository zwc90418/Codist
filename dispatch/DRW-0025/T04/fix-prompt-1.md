<!-- preflight: task=DRW-0025/T04 drawing=DRW-0025 stage=build write=src/codist/supervisor_queue.py,src/codist/supervisor.py,tests/test_supervisor_queue.py,src/codist/codes.py,docs/DRAWING-CODES.md,tests/test_gate_decoupling.py,tests/fixtures/emitted-codes.json -->

# 裁定 R3（T04）：独立评审 4×P1 + 2×P2 + 1×P3，逐条修

督导侧已独立发起评审（`scripts/review.py`，gpt-6.2-astra，read-only），结论 **`fail`（P0=0/P1=4/P2=2/P3=1）**，
全文在 `dispatch/DRW-0025/T04/review-r1.md`。**这 7 条都引用了图纸或 PRD 原文，全部在契约内，全部要修。**

## 逐条要求

1. **P1-1 未注册图可入队**（`src/codist/supervisor.py:108`）：`queue add` 只查 `REGISTRY.json`，没核对账本的
   `drawing.validated`。修：写盘前用已验证事件核对 `(drawing_id, revision, drawing_hash)`，
   与索引不一致 → `E_DEPENDS_CYCLE`，并断言**队列字节不变**（加一条用例）。
2. **P1-2 队列文件可绕过阶段确认**（`supervisor.py:333`）：不能按「`queue.json` 是否存在」决定是否过确认门，
   要按**账本所处阶段**判断；补两条用例：已有 pending 但无委派 → 停 `BLOCK_CONFIRM_REQUIRED`；
   add 后 drop 留空队列 → 待命而不是静默跳过。
3. **P1-3 授权用途不分**（`supervisor_queue.py:149`）：阶段代签只认「同对象、同版本、**用途=阶段确认**」的
   `grant.recorded`；现在 `arch_ratchet.py:165` 的规模额度授权也会被当成代签。修：匹配授权用途，
   并加反例（同对象同版本但不同用途 → 仍停确认门）。
4. **P1-4 合法委派推不动未注册候选图**（`supervisor.py:201`）：匹配到委派后仍要求 `facts["drawing"]` 预先存在。
   修：走**正式注册入口**完成注册再激活；测试只提供候选正文 + 评审材料 + 委派，**不预写注册事实**。
5. **P2-1 `l4` 只是标签**（`supervisor.py:213`）：收口包要消费 REQ-169 的 L4 生成入口；若该入口尚未交付，
   在 `report.md` 与 `known-risks.md` 明确记为依赖缺口，**不许**拿包内 `tier: 4` 标签冒充。
6. **P2-2 repair 回归没证明恢复未完任务**（`tests/test_supervisor_queue.py:189`）：在夹具追加任何完成事件**之前**，
   先断言当前任务仍是主图的 `T01`，再让假 worker 继续它。
7. **P3 时区**（`supervisor.py:94` / `supervisor_queue.py:227,248`）：注入时刻保留，序列化边界统一转
   `Asia/Shanghai`，并同时断言 `updated_at` 与 `enqueued_at`。

## 纪律

- 只改上列写集；不新增错误码；`PRE_T1_*` 与摘要/哈希类断言不许动。
- 修完复跑：`run/10..16-*.out`（每条 finding 一条证据）+ `17-targeted.out`
  （`py -X utf8 -m unittest tests.test_supervisor_queue tests.test_supervisor_loop tests.test_supervisor_budget tests.test_gate_decoupling`）
  + `18-arch-check.out`。
- `report.md` 追加一节「评审 R1 处置」，**逐条**写 `已修 + 证据文件` 或 `未修 + 为什么`（未修只允许 P2/P3 且必须进 `known-risks.md`）。
- 不高自评审；督导会在你交付后再发一轮独立复审。
