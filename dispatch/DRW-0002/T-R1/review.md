# T-R1 复核：整体审查的 6 条修正

> 对象：`session-7052af05` 的修正轮（提交 `6989eb1` F1、`5dc1737` F2/F3、`135e2be` F4/F5、`4c8d94c` F6、`7710a78`/`d580f96` 收据）。
> 来源：`dispatch/DRW-0002/review-round2-codex.md`（codex 报 3 条 + 督导补 3 条）。
> **结论：6 条全部修好，我逐条独立复现过；560 tests OK、0 skip。整体审查从"不能收"转为"能收"，附 3 条挂账。**

## 1. 逐条核验（修前 → 修后）

| # | 我的复现方式 | 修前 | 修后 |
|---|---|---|---|
| F1 | `_check_ledger_revision` + `check_revision`，空 registry + 账本事件 | `E_REVISION_NOT_MONOTONIC` | **0 finding**（`ledger_confirms=True` 即放行） |
| F2 | `scope_drift check --diff <改 ledger.py> --drawing drawings/DRW-0001.md --task T01` | 空（放行） | **`E_SCOPE_DRIFT src/codist/ledger.py:10 该路径已移交，现属主是 DRW-0002/T09；旧图任务不能改`**，退 2 |
| F3 | `declaration_issues`：`writes:["docs/"]` vs 表里 `docs/PROGRESS.md` 属主 | 空（放行） | **`E_SCOPE_DECL_INVALID`**；本人写自己的文件仍 `无`（正反例都试了） |
| F4 | `decision.check` + `decisions: [1] / [None] / ['not a record']` | 全 0 finding | **`E_DECISION_INCOMPLETE`**（外加由缺记录导致的 `E_DECISION_MISSING` 级联，符合预期） |
| F5 | rev15 改写 `decision` 段，走 `decision.check(block, findings, root)` | 只有 `E_DECISION_MISSING` | **`E_DECISION_REOPENED`**（读上一版产物比对；无产物时跳过） |
| F6 | 在 `F:\codist-dryrun`（异 cwd）跑 `drawing check F:\codist\drawings\DRW-0002.md --root F:\codist` | 11 条假 `E_OWNER_UNKNOWN` | **`pass`**，退 0 |

## 2. 我另外复跑的门禁

| 项 | 结果 |
|---|---|
| `unittest discover` | **560 OK**（545 → 560，+15 条新收据），0 skip |
| `drawing check` DRW-0002 / DRW-0001 | pass / pass |
| `drawing check --stage list drawings/DRW-0002.md` | pass（不写盘） |
| `plan --check` / `ledger verify --full` / `prd check` | 0 / 0 / 0（23 warn 不变） |
| 异 cwd 回归 | pass（F6 的关键证据） |

## 3. 授权核对

改动 10 个文件，逐个对得上我的授权表：

| 文件 | 对哪条 |
|---|---|
| `drawing_schema.py` | F1 |
| `ownership.py`、`scope_drift.py` | F2 / F3 / F6 |
| `decision.py` | F4 / F5 |
| `drawing.py` | F6（检查器链传 root） |
| `declarations.py` | F6 连带（`check` 收第三个参数）—— 我在授权文里点名过 |
| `tests/test_review_fixes.py`（新，302 行）、`test_check_registry.py`、`test_drawing_contract.py`（2 行，桩签名跟着改） | 各条收据 |

没有授权表以外的文件。

## 4. 挂账（不影响本轮通过）

| # | 事项 | 处置 |
|---|---|---|
| 4.1 | `ownership.py` 779 → **871 行**，离 `ceilings.file_lines: 400` 更远 | R15-6 的拆分更紧迫；rev15 注册前必须拆（`ownership.py` + `owners_table.py` + 视情况 `declaration_rules.py`） |
| 4.2 | `declarations.check(block, findings, root: Any = ".")` 用 `Any` 收 root，类型不严 | p3，rev15 顺手改 `str | Path` |
| 4.3 | F5 的跨版本对比依赖上一版产物存在；产物被清（例如干净克隆）时跳过 | 可接受：干净克隆本来就没有"改写历史"可言；但要在 rev15 的合同文字里写清"比对的输入是产物目录" |

## 5. 结论

整体审查（T01–T03 + 修正）现在**能收**。三条挂账全部指向 rev15，不影响 T04 开工。
