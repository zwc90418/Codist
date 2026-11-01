# T11 收据：把 ledger_core 的写权移交给 DRW-0003/T01

> 对象：`dispatch/DRW-0002/T11`，合同 `drawings/DRW-0002.md` rev16（`drawing_hash = b8b0a4b6…`，账本 seq 67），任务 T11「把 ledger_core 的写权移交给 DRW-0003/T01」。
> 基线：开工时工作区已有 rev16 注册留下的改动（`drawings/DRW-0002.md`、`drawings/REGISTRY.json`、`drawings/DRW-0002.rev16.json`、`ledger/current.jsonl`、`dispatch/DRW-0002/dry-run.md`）。这些**不是本任务写的**；本任务只新增下面两处代码改动 + 本收据。
> 未提交 git、未改 `drawings/**`、未改账本、未联网、未重启 DSH。

## 1. 改了什么

| 文件 | 行号（改后） | 内容 | 行数变化 |
|---|---|---|---|
| `src/codist/ownership.py` | 47（表在 42–49 行） | `HANDOVER["ledger_core"]` 从 `("DRW-0002", "T09")` 改为 `("DRW-0003", "T01")` | +1 −1 |
| `tests/test_ownership.py` | 416–435（文件末尾新增 `LedgerCoreHandoverTest`） | 两条断言：`ledger_core` → rule ① / `DRW-0003` / `T01`；`ledger` 仍是 rule ① / `DRW-0002` / `T09` | +22 −0 |

- `HANDOVER` 表另外五条（`drawing` / `scope_drift` / `prd` / `ledger` / `dsh_bridge`）与表外任何逻辑**未动**；`ownership.py` 的改动只有这一行。
- 新 TestCase 照抄文件既有风格：复用 `make_block` / `make_task` / `owner_of`，用合成块（不读真图）保证离线可复跑；未改既有夹具、未新增声明键、未加模块、未重构。
- `git diff --numstat`：`src/codist/ownership.py` 1/1，`tests/test_ownership.py` 22/0，其余文件与本任务无关。

## 2. 跑的哪几条命令与结果

`{python}` = `py -3.12`，`PYTHONPATH=F:\codist\src`，cwd = `F:\codist`。

| C | 命令（T11 机器块原文） | 退出码 | 输出摘要 |
|---|---|---|---|
| C-01 | `{python} -m unittest tests.test_ownership` | **0** | `Ran 37 tests … OK`（改前 35 条） |
| C-02 | `{python} -m unittest tests.test_ownership tests.test_scope_drift tests.test_declaration_model` | **0** | `Ran 75 tests … OK` |
| C-03 | `{python} -m codist.drawing check drawings/DRW-0002.md` | **0** | `pass` |

只读证据（C-03 前后）：

- `OWNERS.json` 未被重写：`sha256 = A9C29CFC…E9D4A`，mtime 仍是 `2026-10-26T22:24:09`（同内容不重写，DEC-20）。
- `ledger/current.jsonl` 事件数仍是 **67**，`git diff --numstat` 仍只有 rev16 注册那 1 行新增；校验没有追加事件（注册幂等）。
- `drawings/DRW-0002.md` 的 mtime `2026-11-01T23:11:26` 早于本轮开工，图纸字节未动。

## 3. 哪些断言证明移交生效

1. `tests/test_ownership.py::LedgerCoreHandoverTest::test_ledger_core_write_power_moves_to_0003_t01`
   → `owner_of("DRW-0002", "src/codist/ledger_core.py", blocks=[block])` 得 `(rule, drawing, name) == (1, "DRW-0003", "T01")`。
   构造块里 T09 同时引用 `ledger#main` 与 `ledger_core#verify_chain`，因此这条同时证明：**`authority_of` 的符号引用夺不回写权**，rule ① 的显式移交表优先（DEC-01 顺序不变）。
   非常真：把 `HANDOVER["ledger_core"]` 临时还原成旧值再跑，该断言确实退 `(1, 'DRW-0002', 'T09') != (1, 'DRW-0003', 'T01')`（1 failure）。
2. `tests/test_ownership.py::LedgerCoreHandoverTest::test_ledger_module_keeps_its_owner`
   → 同一块里的 `src/codist/ledger.py` 仍是 `(1, "DRW-0002", "T09")`，证明只动了 `ledger_core` 一条、其余模块去向不变。
3. 既有断言未失效、仍绿：`test_handover_table_wins_over_two_declarations`（`HANDOVER["ledger"] == ("DRW-0002", "T09")`、rule ① 优先于双声明）、`DerivationTest` 其余用例，共 37 条全绿。
4. C-03 `pass`：rev16 的本图自校验仍过（T02 不再声明 `ownership`、T11 是唯一声明者、无 `E_OWNER_DUPLICATE`），说明改表没有打破注册面。

## 4. 遗留风险

1. **`tests/test_owner_handover.py` 出现 3 条红（本次移交导致，未修）**。该文件是 DRW-0002/T02 的收据：`EXPECTED["ledger_core"] = "T09"`，并断言 `HANDOVER[module] == ("DRW-0002", task)`、`owner_of` 得 `(1, "DRW-0002", "T09")`。失败用例：`test_six_shared_modules_resolve_to_0002`（module=ledger_core）、`test_no_module_is_owned_by_both_drawings`、`test_simulated_rev24_keeps_write_power_in_0002`。
   未修的理由：它在 `OWNERS.json` 里属主是 `DRW-0002/T02`（`judge_file` 会判「该路径在 OWNERS 表里属于别的任务」），且 T11 的 `modified` 只声明了 `tests/test_ownership.py`，改它就是本轮明令禁止的扩散。**下一步（建议 fix-only 任务）**：把 `EXPECTED` 从 `module → task` 改成 `module → (drawing, task)`，同步三处期望与两个用例名（「六个模块都归 0002」的前提已不成立）。
2. **`tests/test_scope_drift_owners.py` 2 条红，但与本任务无关（开工前就红）**。失败用例：`test_module_path_is_owned_by_module_declaration`、`test_module_test_follows_the_module_and_not_the_name`；它们默认用 T02 判 `src/codist/ownership.py` 与 `tests/test_ownership.py`，而 **rev16 已把 `ownership` 模块的声明从 T02 移到 T11**。
   证据：把 `HANDOVER["ledger_core"]` 在内存里还原成旧值后跑这两条，仍然 2 failures。**下一步（建议 fix-only）**：把这两条的判定任务从 T02 换成 T11。
3. **`DRW-0003` 尚未注册**。rule ① 直接按表返回 `("DRW-0003", "T01")`，不等目标图存在（收尾时 `drawings/DRW-0003.md` 已有他人在起草，但不在 `REGISTRY.json` 里，故不进 `_latest_blocks`，`owner_of` 不读它；本任务未碰它）；在 DRW-0003 注册并在 `modules` 里声明 `ledger_core` 之前，该模块的写权指向一个尚无任务声明的位置（T09 改它会红，别人也拿不到）。注册时需核对：DRW-0003 必须把 `ledger_core` 派给 **T01**，否则表与图不一致（`check_registration` 因表里有移交条目不会报 `E_OWNER_DUPLICATE`，只会静默按表走）。
4. **本收据路径未在 T11 的声明里**：`dispatch/DRW-0002/T11/receipt.md` 不在 T11 的 `created`（T11 只声明 `modified tests/test_ownership.py`）。按现有 `judge_file`，该路径既非模块前缀、不在 OWNERS、也没有 `created` 认领，过 `scope_drift` 会是「未认领」（`E_OWNER_UNKNOWN`）。派工书要求写这份收据，故按派工书写；**建议 rev17 给 T11 补一条 `created`，或由督导在验收时按派工书收下**。
5. **只跑了 C-01/C-02/C-03 加两个相关文件**（`tests.test_owner_handover`、`tests.test_scope_drift_owners`），未跑全量 `discover`。已用 `grep` 核过 `tests/` 里其余 `T09` 引用（`test_ledger_schema` 的码表 owner、`test_owner_handover` 的 `EP-06 created_by`、`test_review_fixes` 的 `ledger` 移交提示），都不指向 `ledger_core` 的属主派生；但全量回归的最终判据仍应由收口轮给出。
6. **语义边界**：移交只改派生表；DRW-0002/T09 的 `authority_of` 仍引用 `ledger_core#verify_chain` / `#allowed_roles` 作 wiring 端点，这是 rev16 明确保留的（第 499 行）。若后续有实现把 `authority_of` 当写权来源，`test_ledger_core_write_power_moves_to_0003_t01` 会红。
