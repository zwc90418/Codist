STATUS: done

# R1：补审字节绑定在「工作稿已升版」时改为按注册快照判定

## 0. 结论

- 三种绑定已落地：`verified`（工作稿未升版，字节强绑定）、`superseded`（工作稿已升版，
  注册快照 + 条目块哈希）、`unconsumed`（两条都不成立，仍 fail-closed）。
- `py -m codist.review_debt check --root .` → **exit 0**：25 条，未清 0；
  `verified 10 / superseded 3 / unconsumed 0`。
- 3 条目标债务：DRW-0018 rev3、DRW-0020 rev1、DRW-0021 rev1，全部转 `superseded`；
  其余 22 条判定不变。
- 目标测试：`tests.test_review_debt` + `tests.test_review_debt_retro` **52 tests OK**；
  新增 13 条测试，旧测试一条未删。
- 独立评审：codex r1 `fail / 0/0/3` → 修完后 r2 `pass / 0/0/0`
  （`codex-r1.md`、`codex-r2.md`，不覆盖）。
- 全量：3004 tests / 1 failure；唯一失败是**既有** root `run/` 文件的
  portability 检查（见 §6，非本轮代码，越权不可修）。
- 过程中的数据阻塞：items[23]/[24] 原 hash 与账本/快照不符，worker 按 fail-closed
  拒绝；督导侧 02:31 修正两行后转绿。worker 未写 `reviews/`。详见 `blocked.md`。

## 1. 三种状态的判据（`src/codist/review_debt.py`）

| 状态 | 何时使用 | 判据 |
|---|---|---|
| `verified` | drawing 工作稿 revision == 条目 rev；arch/prd 恒走此路 | 旧判据原样保留：记录 `input.artifact.sha256` / `bytes_len` == 注册工作稿（drawing）或注册快照（arch/prd）字节；drawing 的机器块 `drawing_hash` == 注册事件；pins 指向已注册上游且 hash 一致；coverage 覆盖注册事件 scope；结论在闭集 |
| `superseded` | drawing 工作稿 revision **更高** | ① `drawing.validated` 事件存在且 `(id,rev)` 对得上，`payload.drawing_hash == 条目 artifact.hash`；② 记录 `input.artifact.rev == 条目 rev`；③ coverage 覆盖注册快照 `drawings/<id>.rev<n>.json` 的全部 traces REQ/AC + 注册事件 `task_ids`；④ 结论合法（pass / pass-with-notes / fail）；⑤ 记录 `input.artifact.sha256` / `bytes_len` 存在且形状合法。**不再比当前工作稿字节**；pins 仍须指向已注册上游 |
| `unconsumed` | 上面两条都不成立 | 工作稿 revision 读不出、低于条目 rev、`drawing_id` 不符、块哈希不符、记录 rev 不符、coverage 缺项等，任一即报 `E_REVIEW_DEBT_UNCONSUMED`；没有“跳过”分支 |

实现要点：

- `_binding_mode` 只按工作稿 revision 分流；工作稿解析失败/身份不符/rev 非法一律
  `unconsumed`。
- `_superseded_binding_problems` 只比「条目块哈希 ↔ 注册事件」，并要求记录仍带
  sha256/bytes_len 形状凭据；快照存在性、`drawing_hash`、`json_hash` 由
  `_retro_scope` 核，coverage 仍走 `_coverage_problems`。
- `verified` 路径与旧实现逐字保留；`bytes_len=0`、非法 sha256、记录 rev 不符、
  工作稿身份不符等负例都仍拒。
- 新增 `binding_of` / `binding_report` 作为 JSON 输出的唯一来源，避免 `check` 与
  `list` 两套判定。

## 2. 3 条前后的绑定

| item | 图纸 / 版本 | 之前 | 现在 | 关键事实 |
|---|---|---|---|---|
| 20 | DRW-0018 rev3 | `E_REVIEW_DEBT_UNCONSUMED`（记录绑升版前字节，工作稿已 rev4） | `superseded` | 条目/账本/快照块哈希均 `48d897b7…`；记录 rev3，结论 pass-with-notes；coverage REQ-124/125/126、AC-149/150/151、T01–T03 |
| 23 | DRW-0020 rev1 | 同上（工作稿已 rev2）；先按判据 ① 仍拒，督导修正条目 hash 后放行 | `superseded` | 条目原记 `0d308b29…`，账本/快照 `89312655…`；修正后覆盖 7 REQ / 7 AC / T01–T06，结论 pass |
| 24 | DRW-0021 rev1 | 同上（工作稿已 rev2）；先按判据 ① 仍拒，督导修正条目 hash 后放行 | `superseded` | 条目原记 `a3a90d58…`，账本/快照 `b8846454…`；修正后覆盖 6 REQ / 6 AC / T01–T06，结论 pass |

其余 22 条：10 条 @2 记录仍 `verified`，12 条无 @2 记录仍走原占位/prose 证据类别；
判定结果与开工前一致。

## 3. `--json` 与人读输出

- `python -m codist.review_debt list --json`：每条债务多一个 `binding` 字段，
  值为 `verified` / `superseded` / `unconsumed`；没有 @2 记录的条目为 `null`
  （它们不参与字节绑定判定）。
- 人读 `list`：新增 `binding` 列；末尾一行摘要
  `补审绑定：verified 10 条、superseded 3 条、unconsumed 0 条`。
- `check` 人读也打印同一行摘要；`check --json` 仍保持原来的 findings 数组形状。

## 4. 测试计数

| 命令 | 结果 | 证据 |
|---|---|---|
| `py -m unittest tests.test_review_debt tests.test_review_debt_retro -v` | **52 tests OK** | `run/03-targeted-tests.out` |
| `py -m unittest tests.test_review_debt_retro.RetroDebtTest -v` | **40 tests OK**（新增 13 条都在这里） | `run/04-unit-tests.out` |
| `py -m codist.review_debt check --root .` | **exit 0** | `run/01-check-after.txt`、`run/02-check-after.json` |
| `py -m unittest discover -s tests -t .` | 3004 tests / **1 failure**（见 §6） | `run/09-post-change-full.out` |

新增测试覆盖题面五个负例，并加了四个出口一致性：

- 工作稿升版 + 事件/条目块哈希一致 + coverage 覆盖 → `superseded` 放行；
- 条目块哈希与注册事件不符 → 拒；
- 记录 `artifact.rev` 与条目不符 → 拒；
- coverage 缺项 → 拒；
- 工作稿未升版时仍 `verified`（字节不符 → 拒；字节一致 → 放行）；
- 工作稿缺失 / revision 更低 / `drawing_id` 不符 → `unconsumed`；
- `bytes_len=0`、非法 sha256 → 拒；
- `check` / `binding_of` / `binding_report` / `list --json` 同一结论。

## 5. 独立评审

| 轮 | 文件 | 结论 |
|---|---|---|
| r1 | `codex-r1.md` | `VERDICT: fail`，`P0=0 P1=0 P2=3 P3=0`（bytes_len=0、工作稿身份未核、负例不足） |
| r2 | `codex-r2.md` | `VERDICT: pass`，`P0=0 P1=0 P2=0 P3=0` |

题面：`review-task-r1.md`、`review-task-r2.md`。评审只读，未跑套件。

## 6. 全量套件的唯一残余（非本轮、越权不可修）

`tests.test_portability.PortabilityTest.test_all_is_clean_and_frozen_count_is_not_zero`
失败：`py -m codist.portability check --all` exit 2，命中 6 个 **root `run/`** 既有文件
（`00-check-0020-rev2.json`、`00-check-0021-rev2.json`、`01-check-0020-pre-dryrun.json`、
`02-check-0021-pre-dryrun.json`、`05-dryrun-results.json`、`10-codex-0021-r2.md`），
全部是 2026-11-17 01:04–01:42 的上一轮证据，早于本轮 02:20 派工；
`.git/index` mtime 02:20:10，说明它们在开工前已在 tracked set 里。

本轮的写权只有 `src/codist/review_debt.py`、`tests/test_review_debt*.py`、
`docs/PROGRESS.md`、`dispatch/R1-RETRO/**`；root `run/` 与
`docs/PORTABILITY-EXEMPTIONS.json` 都不在写权内，所以没有修这条。
证据：`run/10-portability-check.txt`。本轮所有 review-debt 测试均绿。

`docs/PROGRESS.md` 已按允许范围用 `py -m codist.plan --write` 重生成，
`py -m codist.plan --check` 现在 exit 0。

## 7. 没碰的目录

- `prd/`、`arch/`、`drawings/`、`ledger/`：开工后 **0 个文件** mtime 变化。
- `reviews/`：只有 `REVIEW-DEBT.json` 在 02:31 被**督导侧**更新（两行 hash）；
  worker 没有写该目录。mtime 扫描与 `blocked.md` 可复核。
- 没有 Git add/commit/reset/checkout/clean；没有改 `docs/` 其他文件。
- `run/gates.log` 未由 worker 追加。

## 8. 改动文件

- `src/codist/review_debt.py`
- `tests/test_review_debt_retro.py`
- `docs/PROGRESS.md`（`codist.plan --write` 生成物）
- `dispatch/R1-RETRO/**`（题面、评审、证据、报告）

## 9. 建议下一步

R1 的 review-debt 目标已达成。全量套件剩余 1 条既有 portability 失败，建议督导二选一：
把 6 个 root `run/` 证据移出 tracked set，或在
`docs/PORTABILITY-EXEMPTIONS.json` 登记带 owner/到期的豁免；两条都不在本 worker 写权内。
