# 独立评审：DRW-0001 rev21 / T06

你是独立评审者。仓库根。只读审查，不要修改文件、不要 git 写操作、不要 commit。

## 输入

- `drawings/DRW-0001.md` rev21 T06 段 / `dispatch/DRW-0001/T06/r1/prompt.md`
- worker 回执：`dispatch/DRW-0001/T06/r1/worker.md`（不要相信，自己跑）
- 改动：`src/codist/drawing.py`、`src/codist/milestones.py`、`tests/test_cli_exit.py`

## 合同

- D-01 `drawing#main` 与 `milestones#main` 各包一层：带码账本拒绝 → 退出 2、首行 `{code}: {detail}`；`milestones` 只有 `confirm` 会 append，`check` 全程不读账本；`confirm` 必须先过读取面再落盘，拒绝时不许留下新 `docs/plan.milestones.json`。
- D-02 `tests/test_cli_exit.py`：四条命令（`prd check`、`drawing check`、`milestones confirm`、`plan --check`）在临时副本半账本上各跑子进程：2、首行自己的码、stderr 无 Traceback；干净副本四条 0；不碰仓库账本。
- X-01：半账本 `drawing check`/`milestones confirm` 都 2 且首行 `E_SEGMENT_TAMPERED`；confirm 被拒后 `plan.milestones.json` 未改写；干净副本四条 0。

## 自跑（仓库根，`PYTHONPATH=src`）

- `python -m unittest discover -s tests -t .`（应 0，397 条左右）
- `python -m unittest tests.test_cli_exit`（0，5 条左右）
- `python -m codist.drawing check drawings/DRW-0001.md`（0）
- `python -m codist.milestones check docs/MILESTONES.draft.md`（0，只读）
- 若要手工验证半账本：复制 `prd/drawings/docs/ledger` 到 temp，删 `ledger/current.jsonl` 留 `HEAD.json`，四条命令各跑一次；不要动仓库 `ledger/`。

## 重点判断

1. `drawing.main` 是否在通用 `(OSError, RuntimeError)` 前捕获 `LedgerError` → 2 + 首行码；`milestones.main` 是否只在 `confirm` 路径、且在写产物前过读取面。
2. `milestones confirm` 是否按“读面 → append → 写产物”执行；半账本拒绝时 `plan.milestones.json` 字节不变、不新建；`check` 是否全程不读账本。
3. 四条命令在干净副本上是否 0；半账本上是否 2、首行码、无 Traceback；`prd`/`plan` 的出口是否未被 T06 改动（它们归 T01/T04）。
4. `tests/test_cli_exit.py` 是否真用临时副本、子进程、断言首行码，不是只断退出码；是否碰仓库账本；是否覆盖 `confirm` 产物保护。
5. 是否在 except 里重建/修复账本；是否改 `plan.py`/`prd.py`；是否改图纸/PRD/docs/真实账本。
6. 已知 T01/T02/T04/T05/T07 债务不重复当阻断。

## 输出

- 结论：**能收** 或 **不能收**（只有 p0/p1 阻断）。
- 表格：位置 / 现象 / 依据（文件行或命令输出）/ 建议 / 级别；每条指到具体文件行或命令输出。
- 最后一行 `REVIEW-END`。中文，结论先行。
