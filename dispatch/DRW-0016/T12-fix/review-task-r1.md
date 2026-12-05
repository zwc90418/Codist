# DRW-0016/T12-fix 只读评审（r1）

你是评审者。**只读**审查本工作区的 T12-fix 改动，**不要运行测试套件**（会挂死；证据已在
`dispatch/DRW-0016/T12-fix/run/` 里，`run/gates.log` 是工具追加的 cmd/exit/sha256 记录）。
不要修改任何文件。按 P0/P1/P2 列出问题；没有就写「0/0/0」。每条问题给出文件:行号、
为什么是问题、最小修法。只报真问题，不要用「建议加注释」凑数；宁可少报，不要漏 P0/P1。

## 背景

上一轮 T12 把注册门接进了 `prd_registration.write_confirmation`，M6 收口预检因此出现
两条回归：

1. `DRW-0016/T02/C-04`：`py -m codist.prd confirm --resign tests/fixtures/audit/resign/PRD-0001.md`
   期望 0，实际退 2（`E_INPUT: E_FIELD_MISSING /review`）。原因：`--resign` 走同一条
   `write_confirmation`，被“review-aware 根缺本次评审记录”的注册门挡住；但 resign
   **不注册新版本**，它只重算摘要、写新签名，把旧签名送进 `prd.resigned` 历史（REQ-111）。
   AC-156 的对象是「注册」，用注册门挡 resign 是用错了门。
2. `DRW-0019/T01/C-07`：`py -m codist.closure check --milestone M6 --root tests/fixtures/review/p2-debt/closed`
   被 `closure._run_command` 判成“自指命令、未执行”。旧判据只看命令里有没有
   `codist.closure` 模块调用，把**夹具根**收口也跳过了，AC-73 的 CLI 面因此永远没有证据。

## 改动文件（审查范围）

- `src/codist/prd_registration.py:321-411`：`write_confirmation` 的注册门整段用
  `if not resign:` 包住；`resign=True` 显式跳过 `review_checks#gates`，注释写明
  “resign 不注册新版本，注册门不适用（AC-156 的对象是注册）”。函数入口的
  `signature_problems(by, authorization)`（身份/授权/越权）**未改**，仍在最前面执行。
  函数 docstring 追加了 `resign=True` 的说明。
- `src/codist/closure.py:272-347`：新增 `_resolve_root_argument(value, base)`（把
  `--root` 解析成真实路径）；`_under_fixtures` 改为复用这个解析器（行为不变）；
  新增 `_is_self_closure_run(argv, base)`：缺 `--root`、或 `--root` 解析后等于本次收口
  的根 → 自指；夹具根等其他根 → 不是自指。`--help` 仍不算证据复跑；解析失败按自指
  fail-closed。
- `src/codist/closure.py:466-485`：`_run_command` 的自指判断从 `_is_closure_run(argv)`
  换成 `_is_self_closure_run(argv, root)`。`_is_closure_run` 保留为纯模块调用识别。
- `tests/test_t12fix_resign_gate.py`（新建）：`resign=True` + review-aware 根无评审记录
  → 通过；**同一根** `resign=False` + 无记录 → 仍拒（`E_FIELD_MISSING`）；`resign=True`
  时 operator 无授权 / 越权身份仍抛 `IdentityError` 且不写盘、不先写账本。
- `tests/test_t12fix_self_closure.py`（新建）：同根 closure 命令仍被跳过；夹具根
  （相对/`--root=`/绝对）不是自指；`_run_command` 对夹具根命令真跑且 `actual_exit=0`；
  同一夹具根换成不存在的里程碑 `M9` 时按子进程退出码 3 判定。
- `dispatch/DRW-0016/T12-fix/run_gates.py`（新建，工具）：证据运行器，只追加
  `run/gates.log`；01 在 `%TEMP%\t12fix-copy` 整仓副本里跑，并把副本账本新增事件贴进
  `run/01-resign.out`。
- `dispatch/DRW-0016/T12-fix/run/`：证据产物（`01-resign.out`、`02-fixture-closure.out`、
  `90–96*.out`、`gates.log`）。

**没有动**：`prd/`、`arch/`、`drawings/`、`ledger/`（真实账本）、`reviews/`、`skills/`、
既有测试、既有夹具、图纸。若你发现任何一条与这句话不符，按 P0 报。

## 必须回答的四问

1. **resign 是否只跳注册门**：`write_confirmation` 里 `resign=True` 跳过的到底是哪一段？
   身份/授权/越权校验（`signature_problems`、`IdentityError`）是否仍在？`resign` 分支
   是否还可能因为别的门（债表、评审报告、`review_checks#gates` 的其他面）间接判门？
   有没有把 `resign=False` 的注册路径顺带放宽（例如 review-aware 缺项不再拒）？
2. **自指判准是否真的收窄**：`_is_self_closure_run` 的三种输入（缺 `--root`、
   `--root .`、`--root <夹具相对/绝对路径>`）分别判什么？`--root` 解析基准是否是本次
   收口的根（子进程 cwd），而不是评审进程的 cwd？`_under_fixtures` 重构后行为是否
   逐字不变？同根命令是否仍 `self_skipped=True`、`actual_exit=None`（缺口而不是通过）？
   夹具根命令是否真的执行、失败时是否按真实退出码判红（不是伪装 0）？
3. **有没有为了让 01/02 变绿而改夹具/夹具账本/既有测试**：`tests/fixtures/audit/resign/PRD-0001.md`
   是否仍是旧摘要 `defa5886…`；`tests/fixtures/review/p2-debt/closed/**`（含
   `ledger/current.jsonl`、`reviews/P2-DEBT.json`）是否未被改动；既有测试是否有任何
   编辑（新增文件不算）；有没有 `skipTest`/空断言/伪造 `actual_exit`。
4. **副本里跑 01 有没有污染真实仓库**：`run/01-resign.out` 是否明确注明取自
   `%TEMP%\t12fix-copy`；真实仓库 `ledger/` 是否**没有**新增
   `prd.resigned`（新摘要 `4c94442a…`）事件；真实 `prd/PRD-0001.md` 是否未变。
   注意 `run/01-resign.out` 里的账本事件必须来自副本账本，且是工具读出来贴进去的，
   不是手写。

## 已知边界（请判断是否可接受，不要重复报告成新问题）

- 本轮只允许改两个源码文件 + `tests/` 新用例/夹具 + 本 dispatch 目录；`prd.py` 的
  `confirm()` 服务入口未改：它仍然只把 `root` 传给账本重签历史，不传给
  `write_confirmation`（注册门在 `write_confirmation` 内部自行 `_discover_root`）。
  这是既有调用面，本轮不改。
- 自指判据对无法解析的 `--root` fail-closed（按自指跳过）。理由：判不清是不是自己的根时
  不递归复跑；这不会把夹具根命令误跳过，因为夹具路径可正常解析。
- 全量测试从 2847 增加到 2855（新增 8 条用例），`run/90-unittest-all.out` 记录实际数字。

## 输出格式

```
P0: <无 或 列表>
P1: ...
P2: ...
结论: 可以收口 / 不可收口
```
