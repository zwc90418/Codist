# 独立评审：DRW-0001 rev21 / T03

你是独立评审者。仓库根。只读审查，不要修改文件、不要 git 写操作、不要 commit、不要碰真实 DSH。

## 输入

- `drawings/DRW-0001.md` rev21 T03 段 / `dispatch/DRW-0001/T03/r1/prompt.md`、`r2/prompt.md`
- worker 回执：`dispatch/DRW-0001/T03/r2/worker.md`（不要相信，自己跑）
- 改动：新增 `tests/test_ledger_e2e.py`；`tests/test_plan_segments.py` 仅一行白名单 `"tests/test_ledger_e2e.py"`

## 合同

- D-01 `tests/test_ledger_e2e.py`：临时副本按序跑 `rotate --force`、`verify --full`、`recover`、`plan --check`，断言退出码与拒绝码；篡改副本 2 + `E_SEGMENT_TAMPERED`；事件数只增不减、`system.recovered` 不增加。
- C-01..C-13：全部按 13 步跑；C-12 账本事件数不变；C-04 不改 `docs/PROGRESS.md`。
- X-01..X-07：e2e 四命令、事件数、DSH 离线、四条 CLI 出口、PRD/图纸/里程碑检查。

## 自跑（仓库根，`PYTHONPATH=src`）

- `python -m unittest discover -s tests -t .`（应 0，400 条左右）
- `python -m unittest tests.test_ledger_e2e`（0，2 条）
- `python -m unittest tests.test_plan_segments`（0，11 条）
- C-01..C-13 逐条：C-01/02/03/04/05/08/09/10/11/12/13 0；C-06 2（首行 `E_SEGMENT_TAMPERED`）；C-07 0。
- C-12 前后 `ledger` 事件数（当前 38）不变；C-04 前后 `docs/PROGRESS.md` 字节不变。
- 不要跑真实 DSH；C-09 只跑离线测试。

## 重点判断

1. e2e 测试是否真在临时副本跑，是否断言事件数/system.recovered/归档字节/篡改拒绝，而不是只断退出码。
2. `tests/test_plan_segments.py` 是否只加一行白名单，未改判定逻辑；T03 是否改产品代码/图纸/PRD/真实账本。
3. C-12 是否 38→38；C-04 是否不改 `docs/PROGRESS.md`；C-08 是否 0；C-09 是否离线。
4. 全量 400 是否包含 T03 2 条；是否有 `.lock`/临时文件残留。
5. 已知 T01/T02/T04/T05/T06/T07 债务不重复当阻断；p2/p3 只记录。
6. 如果发现干净检出（无 `ledger/HEAD.json`）下 T03 测试失败，给出证据与级别。

## 输出

- 结论：**能收** 或 **不能收**（只有 p0/p1 阻断）。
- 表格：位置 / 现象 / 依据（文件行或命令输出）/ 建议 / 级别；每条指到具体文件行或命令输出。
- 最后一行 `REVIEW-END`。中文，结论先行。
