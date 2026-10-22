**结论：能收。**未发现 p0/p1 阻断项；有 2 条 p2、3 条 p3，均不影响本轮验收。关于“干净检出”的限制，见第 1 行：如果 T03 要在干净克隆上运行 AC-70，建议先修。

自跑证据（仓库根目录，`PYTHONPATH=src`）：

- `python -m unittest discover -s tests -t .` → `Ran 397 tests in 4.951s / OK`
- `python -m unittest tests.test_cli_exit` → `Ran 5 tests in 0.727s / OK`
- `python -m codist.drawing check drawings/DRW-0001.md` → 输出 `pass`，退出码 0
- `python -m codist.milestones check docs/MILESTONES.draft.md` → 退出码 0；在半账本上同样退出码 0，因为 `check` 不读取账本
- 手工半账本（将 `prd`、`drawings`、`docs`、`ledger` 复制到 temp 目录，删除 `ledger/current.jsonl`，保留 `HEAD.json`）：四条命令均 `exit=2`，stderr 首行均为 `E_SEGMENT_TAMPERED: current.jsonl seq=1: 当前段缺失`，均无 Traceback；`docs/plan.milestones.json` 的 SHA-256 前后相同，也没有新增或改写的文件；干净副本上四条命令均 `exit=0`
- 红验证：把 `drawing.py`、`milestones.py` 换回 HEAD 版本后运行新测试 → `FAILED (failures=4)`，其中 `drawing` 退出码 3、`confirm` Traceback，C-01 失败的原因符合预期，不是导入失败
- `git status --porcelain -uall`：仅 `src/codist/drawing.py`、`src/codist/milestones.py` 改动 + 新增 [test_cli_exit.py](tests/test_cli_exit.py)；`ledger/current.jsonl` 无 diff；`plan.py`、`prd.py`、图纸、PRD、docs、真实账本均未改

| 位置 | 现象 | 依据 | 建议 | 级别 |
|---|---|---|---|---|
| [tests/test_cli_exit.py:45](tests/test_cli_exit.py#L45) | 半账本夹具硬断言工作区 `ledger/HEAD.json` 存在；该文件被 [.gitignore:8](.gitignore#L8) 忽略，干净检出没有它 → 新测试在干净克隆上 7 failures，C-01/C-03/C-04、AC-70 不可复现 | 去掉 HEAD/.lock 的 temp 克隆：`exit=1 ... FAILED (failures=7)`，断在 `assertTrue(ledger.head_path.is_file())`；当前工作区 `Ran 397 ... OK` | 在 `half_ledger()` 里先用复制来的 `current.jsonl` 调 `Ledger(root).last()` 生成 HEAD 再删 current（HEAD 缺失时重建），不要假设工作区缓存 | p2 |
| [milestones.py:292](src/codist/milestones.py#L292) | `except LedgerError` 吞掉 `LedgerBusy`（[ledger_core.py:117](src/codist/ledger_core.py#L117) 的 LedgerError 子类），锁占用被报成 `E_SEGMENT_TAMPERED` + 2；[drawing.py:274](src/codist/drawing.py#L274) 同情形是 4 | 持锁实测：`codist.milestones confirm` → `exit=2 stderr_first='E_SEGMENT_TAMPERED: 另一个写者正持有账本锁'`；`codist.drawing check` → `exit=4` | 在 `except LedgerError` 前加 `except LedgerBusy` → 4（与 prd/drawing 一致），或给 LedgerBusy 独立码 | p2 |
| [milestones.py:278-291](src/codist/milestones.py#L278-L291) | 按合同先 append 再写产物；若 `write_text` 抛 OSError，事件已落账、产物缺失，重跑会再追加一条 confirmed | 代码顺序 278-291；worker 已自述该风险 [worker.md:19](dispatch/DRW-0001/T06/r1/worker.md#L19) | 合同顺序不动；可先写临时文件/原子替换，或后续按 `find_event` 幂等补偿 | p3 |
| [tests/test_cli_exit.py:49-54](tests/test_cli_exit.py#L49-L54) | `snapshot` 排除 `.lock`，拒绝路径在临时 `ledger/` 建 `.lock` 不会被断言；未显式守卫仓库账本，但所有子进程都带 `--root <temp>` | 代码 49-54；实测拒绝后除 `.lock` 外无新增/改动文件；[test_cli_exit.py:67-75](tests/test_cli_exit.py#L67-L75) 确实断言了首行码 | 可加一条仓库 `ledger/current.jsonl` 前后哈希断言；现状可接受 | p3 |
| [ledger/.lock](ledger/.lock) | 回执称已清除，但本轮开始时仍在（1 字节，03:02:09，早于评审开始；任何 `drawing check`/C-02 都会重建） | `Get-ChildItem -Force ledger` 显示 `.lock 1 2026/10/23 3:02:09`；[.gitignore:6-7](.gitignore#L6-L7) 已忽略 | 不算账本内容、不影响验收；收口时勿当账本改动，也无需为此阻断 | p3 |
| [drawing.py:277-279](src/codist/drawing.py#L277-L279)、[milestones.py:264-297](src/codist/milestones.py#L264-L297) | 合同项通过：LedgerError 在通用 catch 前；confirm 只在写产物前过读取面，且按“读面 → append → 产物”执行；`check` 不读账本；四命令干净 0 / 半账本 2 首行码 / 无 Traceback；confirm 拒绝不改写、不新建产物 | 行号；`Ran 397 ... OK`、`Ran 5 ... OK`；手工半账本与干净副本输出；`git status` 仅两个 src 文件 + 新测试，未改 `plan.py`、`prd.py`、图纸、PRD、docs、账本 | 无 | 通过 |

阻断项：无。p2 两条建议在 T03 收口前顺手处理；其中第 1 条若要在干净检出上复跑 AC-70，必须先修。

REVIEW-END
