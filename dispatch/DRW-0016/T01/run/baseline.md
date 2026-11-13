# 派工基线（督导写，worker 只读）

- 派工时刻：2026-11-14T00:2x+08:00（本文件由督导在投递 prompt 前写；不写秒级精确时刻，避免与命令日志混淆）
- 图纸：`drawings/DRW-0016.md` rev4（`17433b5f…`，seq236），任务 T01
- prompt：`dispatch/DRW-0016/T01/prompt.md`（本轮重写；旧的同名文件与 `result.md`/`receipt.md` 是 11-08 历史）

## 派工时**不存在**的文件（worker 产生前应保持不存在）

- `dispatch/DRW-0016/T01/report.md`：不存在
- `dispatch/DRW-0016/T01/blocked.md`：不存在
- `dispatch/DRW-0016/T01/propose.md`：不存在
- `dispatch/DRW-0016/T01/codex-r*.md`：不存在
- `dispatch/DRW-0016/T01/run/gates.log`：不存在（0 行）

## 派工时已存在的文件（历史，不是本轮产物）

- `dispatch/DRW-0016/T01/prompt.md`（本轮已重写）
- `dispatch/DRW-0016/T01/result.md`、`receipt.md`、`demo_receipt.py`、`demo_receipt.out.txt`、
  `make_cases_static_fixture.py`：11-08 旧一轮（PRD rev28），只读

## 派工时的事实（督导实测，见交接回执 §2）

- C-02 绿、C-03 绿（5 tests）、C-04 绿（8 tests）、C-05 红（ManualPolicy 不存在）
- 全量套件基线：`Ran 2586 tests OK`（2026-11-13 23:58 复跑，exit 0）
- `prd check prd/PRD-0001.md` 派工时 exit 0（AC-141 判定接进去后**预期变红**，见 prompt「预期冲突」）

基线能证明"派工时这些文件不存在"，**不能**证明"之后没有短暂写过"。
