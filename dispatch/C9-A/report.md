# C9-A 三轮报告

第 3 轮同步了 393 项基线的计数和冻结摘要。指定的两个测试模块共 22 项全绿。只读复审被本会话的 PowerShell 执行策略拦截，等督导按 [blocked.md](blocked.md) 运行外层复审。

## 四条根因与第 1 轮改动

| 根因 | 改动与验证 |
| --- | --- |
| C8-C 新增两个 `--now`，基线与测试仍按 391 项计算。 | 登记 `portability`、`prd` 的 `--now`，并同步认领测试的预期计数。两个开关都直接承接 REQ-84 的入口时钟注入，现有 AC 未单独指向这两个入口。`tests.test_capability_claim_binding` 从 2 项失败变为 4 项通过。见 `run/01-capability-before.out`、`run/01-capability-after.out`。 |
| EP-02 仍预期没有历史记录。 | 按 REQ-37 / A5 D4 锁定唯一历史记录 DRW-0007 rev3（钉 PRD rev17，最新 rev34），保留首行 `pass` 和无哈希不匹配诊断的断言。`EightEntrypointsE2ETest.test_first_line_matches_entrypoint` 由失败变为通过。见 `run/02-ep02-before.out`、`run/02-ep02-after.out`、`run/07-prd-scan.out`。 |
| AC-138/c3 要求历史图 DRW-0015 的 PRD pin 等于最新 PRD。 | 校验当前 PRD pin 已注册，保留历史样本的哈希链和 CLI 成功断言。原 c3 失败，修复后 `tests.test_audit_fixes.UpstreamPin` 6 项通过。见 `run/03-upstream-pin-before.out`、`run/03-upstream-pin-after.out`。 |
| OWNERS 测试把 DRW-0002 单图的 32 条投影与仓库级合并表比较，漏掉 DRW-0008 的一条。 | 在临时目录按注册顺序物化全表，再逐字节比对并验证幂等，单图仍断言 32 条。`OwnerHandoverTest.test_materialized_table_matches_the_drawing` 由失败变为通过。见 `run/04-owners-before.out`、`run/04-owners-after.out`。 |

此前的五模块测试 96 项通过，M6 副本检查通过（REQ 30、AC 35、任务证据 84），两张图纸的 full 检查均通过。见 `run/05-m6-copy.out`、`run/06-five-modules.out`、`run/08-drw-0002-full.out`、`run/09-drw-0015-full.out`。`codex-r1.md` 指出当前图纸回退到已注册 rev2 时仍可通过 c3 的问题。

## 第 2 轮

当前 DRW-0015 的图纸 revision 和完整 PRD pin 必须等于账本最后一条对应的 `drawing.validated`。独立核对 rev2 的历史样本及其哈希链。`UpstreamPin` 前后各 6 项通过，注入 rev2 回退后，旧断言通过，新断言以 `2 != 3` 拒绝。见 `run/14-c3-r2-before.out`、`run/14-c3-r2-after.out`、`run/14-c3-r2-rollback-before.out`、`run/14-c3-r2-rollback-after.out`。外层复审 `codex-r2.md` 为 `pass`。

## 第 3 轮

`items` 已有 393 条。将 `ratchet.total` 更新为 393，并将测试的硬编码冻结摘要更新为当前 `content_hash(data["items"])`，补记 C8-C 来源。冻结测试仍检查原始列表摘要相等，以及注入 `code:E_SNEAKED` 后摘要不等。

`python -m unittest tests.test_code_capability_trace tests.test_capability_claim_binding -v` 改前有 2 项失败（退出 1），改后 22 项通过（退出 0）。见 `run/15-trace-before.out` 和 `run/15-trace-after.out`。`run/20-full-suite.out` 是改前的全量记录。复审请求见 `review-task-r3.md`，结论待写入 `codex-r3.md`。

## 差异范围

本轮只改动两个受跟踪文件。全工作区的 `git diff --stat` 累计包含前两轮的改动和第 3 轮的两处镜像。`git diff --check` 通过。

```text
 docs/capability-baseline.json          | 16 +++++++++++++++-
 tests/test_audit_fixes.py              | 20 ++++++++++++++------
 tests/test_capability_claim_binding.py |  7 ++++---
 tests/test_code_capability_trace.py    |  3 ++-
 tests/test_contract_e2e.py             | 20 ++++++++++++--------
 tests/test_owner_handover.py           | 13 ++++++++-----
 6 files changed, 55 insertions(+), 24 deletions(-)
```

`git diff --stat -- docs/capability-baseline.json tests/test_code_capability_trace.py` 只列出两个文件，合计 17 行增加、2 行删除，其中 14 行是第 1 轮已加入的两个能力条目。

STATUS: blocked
