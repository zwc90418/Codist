# 独立只读评审：DRW-0003 / T04

你是独立评审者，只读。仓库根：`F:\codist`。不要改文件、不要跑写命令。

对象：冻结门（`drawings/DRW-0003.md` T04）：`src/codist/drawing.py` 的 `_milestone_frozen` +
`tests/test_milestone_frozen.py`；另有一批**测试侧 fix-only**（M1 已收口后，旧夹具假设失效）。

## 判据

1. 冻结门：里程碑已收口时，新 revision 是否被 `E_MILESTONE_NOT_READY` / `/milestone` 拒；
   message 是否写明“已收口（冻结），要改先 operator.override 并重新收口”。
2. 精确重放：账本已有完全相同 `(drawing_id, revision, drawing_hash)` 时是否放行（否则 M1 的
   `drawing check drawings/DRW-0002.md` 证据会红）；这是否利用了 `_check_ledger_revision` 的兜底。
3. `operator.override`：`reason`/`capability_ref` 非空、`scope.drawing_id` 匹配、`scope.revision`
   可选且匹配；缺字段/不匹配是否拒。
4. 只对 full 生效，`--stage list` 不受影响。
5. 测试侧 fix-only（`tests/support.py` 的 `drop_closed_milestone` / `copy_unclosed_root`，以及
   7 个测试文件）是否只是把夹具世界恢复成“M1 未收口”，有没有放宽断言/删掉检查；
   `support.py` 里是否出现了 `current.jsonl` 字面量（会被 `test_plan_segments` 的 allowlist 抓）。
6. 产品改动是否只有 `drawing.py`；行数是否 ≤ 400；有没有新增错误码；真账本/图纸/PRD 是否未改。

## 输出

P0/P1/P2 + `文件:行` + 最后一句 **能收** 或 **不能收**。
