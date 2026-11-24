# M9-FIX-A1：修 3 处「新事件名后遗症」（只改 3 个测试文件，不碰 src）

你是本仓施工 worker。这一轮**只改 3 个测试文件**，让 5 条红转绿。不跑全量套件，不 Git，不碰 `src/`。

## 事实（督导已实测）

把 `supervisor.handover` 登记进 `ledger_core.EVENT_TYPES` 后，有 3 处测试把它当成"未知事件名"的样本，
于是从"应当报错"变成"合法"，红。另 1 条是新测试自己 import 了账本 CLI，违反层边界断言。

| # | 测试 | 现状 | 修法 |
|---|---|---|---|
| 1 | `tests/test_prd_consistency.py::RequirementRefsTest::test_unknown_event_name_is_reported` | fixture 写 `` 派工前写 `supervisor.handover`。 ``，期望 `E_REQ_REF_UNKNOWN` | 把 fixture 换成**永远不会登记**的名字，例如 `` 派工前写 `supervisor.improvised`。 ``；断言不动 |
| 2 | `tests/test_prd_register.py::RegisterTest::test_register_surfaces_requirement_warnings`（约 line 82） | 同上，`block["requirements"][0]["statement"] += " 派工前写 `supervisor.handover`。"` | 同上换成 `supervisor.improvised`；断言不动 |
| 3 | `tests/test_ledger_handover_event.py`（line 19） | `from codist import ledger as ledger_cli` 违反 `tests/test_layers.py::test_no_module_imports_ledger_cli`（tests 目录也不许 import 账本 CLI） | 删掉这行 import 与所有 CLI 用法；改用 `codist.ledger_store.Ledger` / `codist.ledger_core` 的 API 表达同一件事（追加事件、跑 `Ledger.verified_events()` 等价校验）。**三条断言一条都不许删** |

> 注意：`tests/test_prd_consistency.py` 里若还有 `test_known_event_name_passes` 之类用真名做正向样本的，
> 可以顺带把 `supervisor.handover` 加进正向样本（可选，不强制）。

## 不许

- 不许改 `src/codist/`（事件闭集与形状已经对了，别动）。
- 不许删测试、加 `skip`/`expectedFailure`、放宽断言、把 `assertIn` 改成 `assertTrue(True)`。
- 不许改别的测试文件；不许跑全量套件；不许 `codex exec`。

## 验收（你跑，贴真实输出；5 条必须全绿）

```powershell
cd F:\codist; $env:PYTHONPATH="F:\codist\src"; $env:PYTHONIOENCODING="utf-8"
py -X utf8 -m unittest tests.test_prd_consistency -v
py -X utf8 -m unittest tests.test_prd_register -v
py -X utf8 -m unittest tests.test_ledger_handover_event -v
py -X utf8 -m unittest tests.test_layers -v
py -X utf8 -m unittest tests.test_baseline_gate -v
```

`git status --porcelain` 里应只有这 3 个测试文件 + 你的 dispatch 产物。

## 产物

`dispatch/M9/FIX-A1/{receipt.md, report.md, gates.log}`（`prompt.md` 只读）。
`report.md` 首行 `STATUS: done`，含 5 条命令的 `Ran N tests / OK` 行与 `git status` 输出。
