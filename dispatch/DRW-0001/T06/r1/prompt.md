# T06 派工提示（DRW-0001 rev21，主路径实现）

你是本任务的 worker。**直接在仓库根实现**，不要复制到隔离目录，不要另起 dry-run 副本。只做 T06，不要顺手做 T03。

## 0. 开工前

1. `python -V` 3.12.x；`PYTHONPATH=src`；所有命令在仓库根执行。
2. 基线：`python -m unittest discover -s tests -t .` 应为 **392 条通过**、退出 0。
3. 合同以本提示为准；与 `drawings/DRW-0001.md` rev21 / `.rev21.json` 的 T06 段冲突时按第 8 节 `propose(repair)`。
4. 不跑 `git`、不 commit、不联网、不安装依赖。

## 1. 任务身份

- 图纸 `DRW-0001` **rev21**，`drawing_hash = 9b893d82…`；PRD `PRD-0001` **rev8**，`prd_hash = 38f4e15c…`
- 任务 `T06`「drawing 与 milestones 的结构损坏出口」，`kind = build`，`depends_on = [T01, T04]`
- traces：REQ-54；AC-70
- 入口 `EP-08` `python -m codist.drawing check`、`EP-09` `python -m codist.milestones confirm`（e2e 用只读 `milestones check`，`confirm` 的拒绝由测试在临时副本上断言）

## 2. 权限与边界

- `authority_of`：`drawing#main`、`milestones#main`。
- 可改：`src/codist/drawing.py`、`src/codist/milestones.py` 的 `main` 出口与 `milestones confirm` 的落盘顺序；新增 `tests/test_cli_exit.py`。
- **不改**：`plan.py`、`prd.py`（归 T04/T01）、`ledger*.py`、`plan_model.py`、`scope_drift.py`、`dsh_bridge.py`、`_ledger_recover.py`；不改图纸/PRD/docs/真实账本。
- 不在 `except` 里重建/修复账本；结构损坏是拒绝，不是恢复。
- 不跑 `git`；不写账本/图纸（测试用临时副本）；不保留临时文件/`.lock`。

## 3. 交付物（rev21 原样）

| id | 路径 / 名称 | 要求 |
|---|---|---|
| `D-01` | `drawing#main` 与 `milestones#main` 的拒绝出口 | `milestones` 只有 `confirm` 会 append，`check` 全程不读账本，所以出口在 `confirm` 路径；两条命令的 `main` 各包一层，把带码的账本拒绝转成退出 **2** 与首行 `{code}: {detail}`；`confirm` 必须**先过读取面再落盘**，拒绝时不许留下新的 `docs/plan.milestones.json`（或半个产物） |
| `D-02` | `tests/test_cli_exit.py` | 四条命令（`prd check`、`drawing check`、`milestones confirm`、`plan --check`）在临时副本的半账本上各跑一次子进程：退出 2、首行含自己的码、stderr 无 Traceback；干净副本上四条仍退出 0；不碰仓库里的账本 |

## 4. 步骤

| n | id | 动作 | 命令 | 期望退出 |
|---|---|---|---|---|
| 1 | `C-01` | 先写四条命令的出口测试（先红） | `python -m unittest tests.test_cli_exit` | 1 |
| 2 | `C-02` | 给两个 CLI 补拒绝出口 | `python -m codist.drawing check drawings/DRW-0001.md` | 0 |
| 3 | `C-03` | 复跑第 1 步那份测试，必须转绿 | `python -m unittest tests.test_cli_exit` | 0 |
| 4 | `C-04` | 全量回归 | `python -m unittest discover -s tests -t .` | 0 |

补充：
- `C-01` 红必须来自“drawing/milestones 还在把结构损坏打成 3 或 traceback”，不是测试自身写错。
- `milestones confirm` 的 `check` 分支**不得**读账本；只在 `confirm` 分支先 `Ledger(root).events()`（或等价读面）再写 `docs/plan.milestones.json`。
- `drawing.main` 的 `except LedgerError` 要在通用 `(OSError, RuntimeError)` 之前；`milestones.main` 同理。
- 错误详情用 `{code}: {detail}`，不要 Traceback、不要吞成 3。

## 5. 测试要求

- `tests/test_cli_exit.py`：
  - 复制最小仓库根到 temp（至少 `prd/`、`drawings/`、`docs/`、`ledger/`；不要 `.git`、`dispatch/`、`tests/`、`__pycache__`）。
  - 干净副本四条命令各 0；`milestones confirm` 可以写临时副本的 plan/ledger。
  - 半账本副本：删 `ledger/current.jsonl`、保留 `HEAD.json`；四条命令各 2、首行 `E_SEGMENT_TAMPERED:`、stderr 无 `Traceback`。
  - `milestones confirm` 被拒前后 `docs/plan.milestones.json` 字节相同；不得出现新文件。
  - 用子进程 + `PYTHONPATH=src`；不碰真实仓库账本；不要只断退出码，必须断言首行码。
- 测试不要依赖真实 `tests/fixtures/replay` 的可变状态；用 `tempfile`/`shutil.copytree`。
- 不修改 `prd.py`/`plan.py` 的出口；若测试失败是因为它们，说明 T01/T04 未覆盖，按第 8 节 propose，不要改它们。

## 6. 收尾

1. 清除临时文件/`.lock`。
2. 跑并记录：
   - `python -m unittest discover -s tests -t .`（0，条数）
   - `python -m unittest tests.test_cli_exit`（0）
   - `python -m codist.drawing check drawings/DRW-0001.md`（0）
   - `python -m codist.milestones check docs/MILESTONES.draft.md`（0，只读）
3. 回执写到执行器 `-o` 文件：结论、步骤表、D-01/D-02、X-01、改动清单、测试条数、风险；最后一行 `T06 回执结束。`

## 7. 出现下列即任务未完成

- `C-01` 红的原因是导入失败或文件不存在。
- `C-03` 通过但只断言退出码，没断言首行码。
- 任何一条命令的 stderr 出现 Traceback。
- `milestones confirm` 在拒绝路径上先写文件再读账本，或留下新的 `plan.milestones.json`。
- 改了 `plan.py`/`prd.py` 的出口来让测试变绿。

## 8. 纪律

遇合同缺口/歧义：只写 `propose(repair | fix-only | continue)` + 证据，然后停；不要改图纸/PRD 绕过。完成后不要自评 accepted。
