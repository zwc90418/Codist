# 独立评审：DRW-0001 rev21 / T01

你是独立评审者。仓库根。只读审查，**不要修改任何文件、不要 git 写操作、不要 commit、不要安装依赖**。

## 输入

- 图纸：`drawings/DRW-0001.md`（rev21，`drawing_hash = 9b893d82…`）里的 T01 段；`drawings/DRW-0001.rev21.json`
- 派工合同：`dispatch/DRW-0001/T01/r4/prompt.md`
- worker 回执：`dispatch/DRW-0001/T01/r4/worker.md`（**不要相信它**，要自己跑）
- 当前改动：`git status`、`git diff`、未跟踪的新文件
- PRD：`prd/PRD-0001.md` rev8；T01 traces 到 REQ-01/04/47/50/54/51 与 AC-01/06/63/66/70/67

## 你要做

1. 逐条对照 T01 的 `D-01…D-14`、`C-00…C-12`、`X-01…X-07`，确认实现与收据真实；不要只看 worker 的表格。
2. 自己跑（在仓库根，`PYTHONPATH=src`）：
   - `python -m unittest discover -s tests -t .`（应为 286 条 OK）
   - `python -m unittest tests.test_ledger_split`、`tests.test_watermark`、`tests.test_layers`、`tests.test_ledger_read`、`tests.test_ledger_codes`、`tests.test_baseline_gate`、`tests.test_prd_register`
   - `python -m codist.ledger rotate --force --root tests/fixtures/replay`（当前已切段，幂等 0）
   - `python -m codist.ledger verify --full --root tests/fixtures/replay`（0）
   - `python -m codist.ledger verify --full --root tests/fixtures/tampered`（2，stderr 首行含 `E_SEGMENT_TAMPERED` 与段名/seq）
   - `python -m codist.ledger`（3，`E_USAGE`）
   - `python -m codist.ledger verify --bogus`（3，`E_USAGE`）
   - `python -m codist.ledger rotate --force --root tests/fixtures/no-ledger`（2，`E_LEDGER_MISSING`，不创建账本）
3. 重点核这些容易假绿的点：
   - C-01 的红是否真来自“未实现”，而不是测试自身写错/导入失败；C-02 是否真产生新段（replay 的 current 是否 3 条事件起、archive 是否多 1 段、HEAD.segment 是否指向归档、last_seq/last_hash 是否不变）。
   - C-06 的 stderr 首行；C-09/C-10 的退出码 3 与校验拒绝 2 是否分开。
   - C-12：半账本（`ledger/` 在、`HEAD.json` 在、`current.jsonl` 缺失）上 `python -m codist.prd check …` 是否退出 2、stderr 首行 `E_SEGMENT_TAMPERED`；空账本（整个 `ledger/` 删除）是否仍能重建 PRD 事件。
   - D-01：`ledger_store.events()` 在 `ledger/` 整个不存在时返回零事件；但 `verify`/`rotate` 在 no-ledger 上必须是 2。
   - D-14：`prd.py` 是否只加了 `except LedgerError` 一条出口，没有改校验逻辑；`tests/test_prd_register.py` 的旧空账本用例 id 是否保留、是否改成删整个 `ledger/`。
   - `ledger.py` 是否不重导出、没有被任何模块 import；`ledger_core` 是否不 import 文件系统/`ledger_store`；`ledger_store` 是否不 import `ledger`；`import_only` 四个文件是否只改 import 行。
   - 基线：`tests/baseline-ids.txt` 是否 245 条、与 HEAD 的 245 条逐行一致；`test_baseline_gate.py` 的负例（缺行/缺 id/未登记改名）是否真的失败。
   - 夹具：replay 的 3 条事件、tampered 的归档段改过 `prev_hash`、no-ledger 的 `.gitkeep`；夹具里是否残留 `.lock`。
   - 文件规模：新文件是否超过图纸 `ceilings.file_lines = 400`；绝对路径/主机名/凭据是否出现。
   - 测试是否“骗人”：有没有 `assertTrue(True)`、空测试、只断言退出码不看首行码、硬编码使比较器永远通过、跳过/删除基线 id。
4. 输出必须给结论：**能收** 或 **不能收**。只有 p0/p1 阻断；p2/p3 不阻断但列出来。
5. 表格列：`位置 / 现象 / 依据（文件行或命令输出）/ 建议 / 级别`。每条必须能指到具体文件行或命令输出；只报真正的问题，不要凑数。
6. 最后一行写 `REVIEW-END`。

## 边界

- 不要改 `drawings/`、`prd/`、`src/`、`tests/`、`dispatch/` 的任何文件；不要 commit。
- 不要重启 DSH、不要开替代服务。
- 结论先行，中文，表格优先；操作员在手机上看。
