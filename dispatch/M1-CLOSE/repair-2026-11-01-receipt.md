# 收口前置修复轮回执（P1-2 / P1-4）

> 任务书：`dispatch/M1-CLOSE/repair-2026-11-01.md`；依据：`dispatch/M1-CLOSE/closure-review-2026-11-01.md` §2 的 P1-2、P1-4。
> 起点：`2e074a2`（任务书提交）。本轮提交：`159a2f4`（P1-2）、`e2a3cdf`（P1-4），本收据为第三个提交；未 push。
> 结论：R-01…R-04 全 0；干净 clone 副本里全量 847 OK（同一副本回到起点只有 1 error）；`scope_drift` 只点名授权的四个文件。
> 环境：Windows / PowerShell、`py -3.12`、`PYTHONPATH=<repo>/src`、`PYTHONIOENCODING=utf-8`；不联网、不装包。

## A. P1-2 干净 clone 里 `discover` = 1 error

改法（只改 `tests/test_declaration_at2.py`；不动 `ledger_store`、不动 `.gitignore`、不把 `ledger/HEAD.json` 提交进 git）：

- 新增常量 `ABSENT_DIGEST = "<absent>"`：非 64 位十六进制，不会与真实摘要撞值。
- 新增 `file_digest(path)`：`sha256(read_bytes())`，**只**捕 `FileNotFoundError` → `ABSENT_DIGEST`；别的 `OSError` 不吞。
- `digest_files` 改为按 `REAL_FILES` 逐条调 `file_digest`，于是“文件不存在”本身进入快照：删掉文件与改内容得到不同摘要，快照不再依赖文件是否在盘上。
- 新增 `test_digest_files_tolerates_absent_file_and_records_it`：临时目录里铺真实文件集，唯独缺 `ledger/HEAD.json`；断言 6 个键都在、缺的那个是 `<absent>`、同一目录两次调用完全相同、补上内容后该键的摘要变化（缺失与内容变化可区分）。

证据（同一个 `git clone --no-hardlinks` 副本，只是 HEAD 不同）：

| 命令（副本内，`PYTHONPATH=<副本>/src`） | 起点 `2e074a2` | 本轮 `e2a3cdf` |
|---|---|---|
| `{python} -m unittest tests.test_declaration_at2` | **exit 1**，`Ran 4 tests`，`FAILED (errors=1)`，`FileNotFoundError: …/ledger/HEAD.json` | **exit 0**，`Ran 5 tests`，`OK` |
| `{python} -m unittest discover -s tests -t .` | （改前已知 1 error；收口复查 §2 P1-2 记录同一现象） | **exit 0**，`Ran 847 tests`，`OK` |

改前的 `FileNotFoundError` 就是 P1-2 的根因；改后同一副本、同一 `HEAD.json` 缺失前提下全量绿。

## B. P1-4 manual AC 到期日与消费方

1. **续期**：`dispatch/M1/manual.jsonl` 12 条记录的 `due` 从 `2026-11-06` 改为 `2026-12-31`，**只改这一个字段**。逐条复核（对 `2e074a2` 版本与工作树逐行 `json.loads` 后比对）：除 `due` 外 `ac_id/owner/by/at/evidence/status` 全部相等，12/12；`due` 新值集合 `{"2026-12-31"}`。
2. **到期反例**：`tests/test_contract_checklist.py` 只加两处——
   - golden `GOLDEN_MANUAL_DUE = "2026-12-31"`（沿用本文件 F12 的“测试侧字面量”惯例，due 被退回 11-06 会先红）；
   - `test_real_records_due_date_expires_on_2027_01_01`：**临时目录里的 manual 文件**（不动真仓库字节），`today=2026-12-31` 时 0 条，`today=2027-01-01` 时 12 条 `E_FIELD_OUT_OF_RANGE`、全部落在 `/due` 且消息含“过期”，`manual_status(AC-02, today=2027-01-01)` 退化为 `unverified`。
   - 实现口径是 `due < today` 才拒（到期日当天仍有效），所以“到期即拒”的准确读法是**过期次日即拒**；测试按实现口径断言，没有改 `src/`。
3. **`check_manual` 仍没有生产调用方**（本轮明确不接线）：`src/**` 里 `check_manual` / `manual_status` / `pending_manual` 只有 `src/codist/checklist.py` 的定义与内部互调，没有任何 CLI、校验器或收口脚本调用；唯一消费方是 `tests/test_contract_checklist.py`。**接线归 DRW-0003 / M2**，本轮回填不了。

续期与到期后果（真仓库，`check_manual(root=".", today=…)`）：

| today | findings | `pending_manual` |
|---|---|---|
| 2026-11-01（今天） | 0 | AC-02、AC-61 |
| 2026-12-31 | 0 | AC-02、AC-61 |
| 2027-01-01 | 12 × `E_FIELD_OUT_OF_RANGE`（12 条全过期） | 全部 12 条（带 verified 的也判未验证） |

## R 表

| R | 命令 | 退出码 | 关键输出 |
|---|---|---|---|
| R-01 | `{python} -m unittest tests.test_declaration_at2` | 0 | `Ran 5 tests`，`OK` |
| R-02 | `{python} -m unittest tests.test_contract_checklist` | 0 | `Ran 37 tests`，`OK` |
| R-03 | `{python} -m unittest discover -s tests -t .`（工作树，含本收据） | 0 | `Ran 847 tests`，`OK`（845 + 2 条新测试） |
| R-04 | 干净 clone 副本里 `{python} -m unittest discover -s tests -t .` | 0 | `Ran 847 tests`，`OK`；副本无 `ledger/HEAD.json` |

R-04 做法：`git clone --no-hardlinks <仓库根> <临时目录>`（本地克隆，不联网、不装包），副本 HEAD `e2a3cdf`（本轮两个修复提交；最终提交只多这份收据，`dispatch/` 下的 Markdown 不参与导入，含收据的工作树同样 847 OK —— 就是上表 R-03 那次），`PYTHONPATH=<副本>/src`，在副本根跑 `-m unittest discover -s tests -t .`。运行前后都确认 `<副本>/ledger/HEAD.json` 不存在（`Test-Path` = `False`），即这是真正的干净 checkout。副本路径（仓库外）：`C:\Users\cui\AppData\Local\Temp\codist-repair-clone-59ab9bdb`；复核完成后已 `Remove-Item -Recurse -Force` 删除，`Test-Path` 变为 `False`。

## scope_drift

本轮 diff = `2e074a2..HEAD`（含本收据，共 4 个文件）：

```
git diff 2e074a2 HEAD --output=<临时>/repair-round.diff
{python} -m codist.scope_drift check --diff <临时>/repair-round.diff --drawing drawings/DRW-0002.md --task T01 --root .
{python} -m codist.scope_drift check --diff <临时>/repair-round.diff --drawing drawings/DRW-0002.md --task T04 --root .
```

结论：两次都退出 **2**，但 findings **只点名授权的四个文件**，没有第五个路径（这正是本轮要证明的“只含四个文件”）：

`git diff --name-only 2e074a2` 恰好输出这四个文件，没有别的路径。

| 路径 | `--task T01` 视角 | `--task T04` 视角 |
|---|---|---|
| `dispatch/M1/manual.jsonl` | `E_SCOPE_DRIFT`：该路径的全局属主是 DRW-0002/T04，不是本任务 | `E_SCOPE_DRIFT`：文件未被本任务声明或派生属主认领 |
| `tests/test_contract_checklist.py` | `E_SCOPE_DRIFT`：该路径的全局属主是 DRW-0002/T04，不是本任务 | `E_SCOPE_DRIFT`：OWNERS 路径的改动必须用 writes 或 modified 声明 |
| `tests/test_declaration_at2.py` | `E_SCOPE_DRIFT`：OWNERS 路径的改动必须用 writes 或 modified 声明 | `E_SCOPE_DRIFT`：该路径的全局属主是 DRW-0002/T01，不是本任务 |
| `dispatch/M1-CLOSE/repair-2026-11-01-receipt.md` | 无 finding（新增文件，放行） | 无 finding（新增文件，放行） |

为什么不是 0：本轮**不是图纸任务**，是任务书授权的跨任务小修（T01 的测试 + T04 的 manual 与其测试）。`scope_drift` 按单任务声明判，任何一个 `--task` 都必然把另一个任务的文件判红——这是工具口径，不是越界。工具能证的实质结论成立：diff 的路径集合**恰好等于**四个授权文件，两个视角的 findings 一条都没指向第五个文件；`src/**`、`ledger/**`、`prd/**`、`drawings/**`、`reqdiscuss/**` 与别的测试一个都没动（见 `git diff --stat`）。

## 本轮改动的文件

| 文件 | 改动 |
|---|---|
| `tests/test_declaration_at2.py` | 加 `ABSENT_DIGEST` / `file_digest`，`digest_files` 走它；加 1 条缺文件快照测试 |
| `dispatch/M1/manual.jsonl` | 12 条 `due`：`2026-11-06` → `2026-12-31`（只改 due） |
| `tests/test_contract_checklist.py` | 加 `GOLDEN_MANUAL_DUE` 与到期即拒反例（1 条测试） |
| `dispatch/M1-CLOSE/repair-2026-11-01-receipt.md` | 本收据 |

## 剩余风险

1. **`check_manual` 仍无生产调用方**：到期规则现在有测试钉住，但没有任何门禁在收口脚本或 CI 里跑它；2026-12-31 之后 12 条会再次整体失效。区别只是失效时 `tests/test_contract_checklist.py` 的反例会红，不再“全量绿但证据静默作废”。接线属 M2（DRW-0003）。
2. **续期只是把日期推后**：12 条里 10 条是 supervisor 代签（`operator（代签：supervisor，…）`），没有一条 operator 本人签；这条债务不因续期消失，必须继续写在收口记录里。
3. **`ABSENT_DIGEST` 是新词汇**：目前只有 T01 这一个快照用；将来别的快照要表达“缺失”，应提升到共用夹具，不要复制字面量。
4. **R-04 只证明“本机干净 clone 全量绿”**：未覆盖换机、换 Python 小版本；`ledger/HEAD.json` 不在 git 里这个事实不变，AC-07 的恢复路径仍依赖仓库外脚本。
5. **工作树里 `ledger/HEAD.json` 仍被忽略、仍未入库**（按要求未动 `.gitignore`、未 `git add -f`）；干净 checkout 里它依旧不存在——本轮只是让测试不再依赖它存在。

repair 回执结束。
