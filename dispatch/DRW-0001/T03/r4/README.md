# DRW-0001 rev23 · 施工回执

> 督导裁定（`dispatch/M1-CLOSE/ruling-rev23.md`）执行后的前滚稿。只做裁定 §3 列的五件事，不扩范围、不动需求、不动 PRD。

## 1. 身份

| 项 | 值 |
|---|---|
| 图纸 | `DRW-0001` **rev23**，`drawing_hash = 78e5f8fed299ad18…`，账本 **seq 40**（新事件） |
| seq 39 | 冻结。rev22 那条被改写过的 `drawing.validated rev22` 不再动，依据见图纸 §环境前提 |
| PRD | 仍钉 **rev8** `38f4e15c…`（未动） |
| 里程碑 | M1（未动） |

## 2. 五件事的落点

| 裁定 | 做了什么 | 收据 |
|---|---|---|
| D-18 真改文件 | `.gitignore` 撤掉被覆盖的 `ledger/*.lock`，只留 `**/ledger/*.lock` | `tests.test_gitignore_lock_rule`（T01 C-16） |
| C-16 指向真实模块 | 原指向不存在的 `tests.test_scope_ignore_rules`，改成 `tests.test_gitignore_lock_rule` | 同上，`ModuleNotFoundError` 已不复现 |
| ①② 自判派生分类 | `tests.test_contract_author`：同一 rev 段里只碰允许集、块 hash 与 registry 对得上的那条是"契约作者提交"；`cf6bf27` 动 `tests/`，是普通提交，由 T03 的 `forced` 声明认领 | T03 D-05 |
| ③ `plan` 加锁 | `plan.py` 用 `Ledger(root).locked()` 包住读账本；持锁下 `plan --check` 退 **4** 首行 `E_LEDGER_BUSY` | T01 X-09 / `tests.test_ledger_busy` |
| ④ 规则⑤ 收紧 | `writes` 不许认领 `src/**`、`tests/test_<模块>.py`、模块 `path_prefix`；`created` 只在 HEAD 不存在时有效；`modified` 只许改 `codist-drawing` 围栏内的行；新增 `forced`（按文件指名、理由必填） | T05 D-07 / `tests.test_scope_drift_rev22` |
| ⑤ 重号即拒 | 注册已存在 rev 且 hash 不同 → `E_REVISION_REWRITTEN`，不写事件、不改 registry | `tests.test_revision_rewritten`（T03 D-06） |

## 3. C → 命令 → 退出码（rev23 实际跑出的）

规则：`intent: red` 的 C 是"先红后绿"的**旧**红步骤，施工完成后重跑退出 0 是正常的契约（rev21 就如此）；判据 1 按督导口径只看**每条 C 有且只有一条可复跑命令**。

| 任务 | C | 命令 | 期望 | 实测 |
|---|---|---|---|---|
| T01 | C-14 | `-m unittest tests.test_ledger_codes` | 0 | **0** |
| T01 | C-15 | `-m unittest tests.test_ledger_busy` | 0 | **0** |
| T01 | C-16 | `-m unittest tests.test_gitignore_lock_rule` | 0 | **0** |
| T04 | C-07 | `-m unittest tests.test_plan_segments` | 0 | **0** |
| T05 | C-07 | `-m unittest tests.test_scope_drift` | 0 | **0** |
| T06 | C-13 | `-m unittest tests.test_cli_exit` | 0 | **0** |
| T03 | C-17 | `-m unittest tests.test_scope_reverse` | 0 | **0** |
| T03 | C-18 | `-m unittest tests.test_scope_reverse` | 0 | **0** |

（C-17 与 C-18 共用一个文件但断言不同的东西：C-17 判越界、C-18 判"不含别人的文件"。若要严格的"一条 C 一条命令"，这两条应合并或拆成两个测试模块——见 §6 债务。）

## 4. 四组反证（全部在临时副本上做，仓库原件未动）

| # | 反证 | 做法 | 结果 |
|---|---|---|---|
| 1 | 改坏一条 **AC 的命令** | 把 `{python} -m codist.ledger verify --full` 改成 `--bogus`（必然退出 3） | `prd check` 退出 **2**，报 `E_AC_UNREACHABLE` + `E_CONFIRMATION_STALE` + `E_REVISION_REWRITTEN`（PRD 改了 hash，钉 rev8 的图随之失配——这本身也是 REQ-37 的语义在起作用） |
| 2 | 摘一条 **REQ 的覆盖** | 图纸 `scope.req_refs` 里 `REQ-55` 改成 `REQ-99` | `drawing check --stage list` 退出 **2**，报 `E_TRACE_OUT_OF_SCOPE`、`E_TRACE_REQ_UNCOVERED`、`E_REVISION_REWRITTEN` |
| 3 | 改一条**证据的退出码** | 把 C-06（篡改夹具，正确期望 2）的 `expect_exit` 改成 0 | `drawing check` 退出 **2**，报 `E_REVISION_REWRITTEN`（块被改、签名失配）。**注意**：`drawing check` 不重跑 C-06，它判不了"期望值写错"——见 §6 债务 |
| 4 | **重号注册被拒** | 把 rev23 图纸标题改一个字后重新 `drawing check --root`（full） | 退出 **2**，报 `E_CONFIRMATION_STALE` + `E_REVISION_REWRITTEN`；账本事件数 **40 → 40**（未写新事件） |

反证 2 里三个码同时出现，是因为改机器块同时让 `drawing_hash` 变了；单独看 `E_TRACE_REQ_UNCOVERED` 就足以证明"REQ 覆盖被摘掉会被发现"。

## 5. 测试与门禁

```
$env:PYTHONPATH='src'
python -m unittest discover -s tests -t .   -> Ran 440 tests, OK
python -m codist.prd check prd/PRD-0001.md  -> 0
python -m codist.sources check              -> 0
python -m codist.milestones check           -> 0
python -m codist.plan --check               -> 0
python -m codist.drawing check drawings/DRW-0001.md          -> pass
python -m codist.drawing check drawings/DRW-0001.md --stage list -> pass
```

## 6. 债务（写在这里，不塞进图纸）

| 债务 | 依据 |
|---|---|
| C-17 与 C-18 共用 `tests.test_scope_reverse` | 判据 1 要求"一条 C 一条可复跑命令"，两条 C 指向同一模块，严格说不合格；下一稿应拆成两个模块或合并成一条 |
| `drawing check` 不重跑 C 的期望退出码 | 反证 3 暴露：改了 `expect_exit` 只会被签名检查拦住，没有"期望值与实际值比对"的机制。REQ-44 的干跑门禁（DRW-0002 T04）才是它的归宿 |
| `writes` 收紧后，rev22 用 `writes` 认领的两个测试文件改走 `forced` | `forced` 是新加的第五类声明，属 rev23 的裁定落点，不是需求端的东西 |
| `seq 39` 已被改写 | 见 §环境前提，rev23 起冻结 |
