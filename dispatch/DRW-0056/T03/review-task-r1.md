# DRW-0056/T03 · R1 独立评审（有界判据，代码交付）

只读评审。**不要修改任何文件、不要跑测试套件、不要写 Git、不要碰账本**。允许 `git diff`、`git show`、读文件、
用纯内存输入调用函数（不落盘）。

## 对象

当前工作树（`git status` 全在 `src/`、`tests/`，共 11 个文件）：

```
 M src/codist/doc_receipt_binding.py    |   7 +-
 M src/codist/prd_registration.py       |   2 +-
 M src/codist/review.py                 | 107 +++----
 M src/codist/review_checks.py          |  36 +++--
 M src/codist/review_inputs.py          | 120 +++++++++
 M src/codist/review_record_gate.py     |  41 +++-
 M tests/test_doc_review_run.py         | 297 ++++++++++++++
 M tests/test_m6_review.py              |  16 +-
 M tests/test_m8_review_formal_guard.py |   9 +-
 M tests/test_review_channel.py         |  45 ++--
 M tests/test_review_model.py           |  24 +--
```

看 `git diff -- src/codist tests`。任务书：`dispatch/DRW-0056/T03/prompt.md`；施工回执：`dispatch/DRW-0056/T03/blocked-r2.md`。
图纸：`drawings/DRW-0056.md` 的 T03 段（`AC-233/c1..c4`、`AC-235/c1..c4`、`REQ-207`、`REQ-209`）。

**督导已自己复跑（不必重跑，但可抽查）**：`tests.test_doc_review_run` 69 OK、`tests.test_m6_review` 66 OK、
`tests.test_review_channel + test_review_run_path + test_milestones + test_review_model + test_milestones_confirm` 93 OK、
`tests.test_m8_review_formal_guard` 3 OK、`arch check` exit 0、`drawing check --stage full` pass、
`git diff --check` exit 0、`review.py` 2089 行、`review_checks.py` 1817 行；
图纸 C-01/C-06/C-07 三条命令我单独实跑均 1 项 OK（worker 自报 C-01 卡住，是它两次尝试在补夹具之前，随后未再复跑）。

## 判据闭集（G1–G6，只判这六条，不扩张）

**G1 退役闭环（AC-233/c2、REQ-209）**：`review run --type <非 code>` 已不存在“只探针即可放行”的路径；
搜索旧分支/开关/兼容放行，确认**没有可退回旧放行逻辑的开关**（有则 P1）。探针只能用于诊断。

**G2 失败落点（AC-233/c3、c4）**：逐次失败写独立可回读的 fail 报告；耗尽非零；
回退成功时保留前次失败且 `reviewer` 指实际成功组；正式报告路径不被失败覆盖。

**G3 共享消费门（AC-235/c1、c2、c3、c4）**：注册门按时点与候选**重放核对**，不信报告自报；
作者不明/同 worker/只读自报/生产 `fake`/缺受信执行摘要，一律不得声明独立；
篡改收据、答卷或候选字节要报 stale。重点看 `src/codist/review_inputs.py`、
`src/codist/review_checks.py`、`src/codist/doc_receipt_binding.py` 的判据是否**在签发读取凭据之前**。

**G4 八条迁移未放宽（最重要）**：`blocked-r2.md` §八条用例迁移给出旧断言 → 新断言。逐条核对
`git diff` 里那 8 个用例的真实改动：**允许**改断言方向（旧行为已退役），
**不允许**删用例、降覆盖、`skipTest`/`expectedFailure`/`assertTrue(True)`、把断言挪到不执行的分支、
或只改注释不改断言却宣称迁移（有则 P0/P1，按影响定级）。

**G5 禁写集与预算**：`ledger/**`、`**/REGISTRY.json`、`drawings/**`、`arch/ARCH-*`、`prd/PRD-*`、`reviews/**`、
`OWNERS.json`、`.codist/agents.json` 未被改动（`git status` 自证）；`review.py` ≤2105（现 2089）、
`review_checks.py` ≤1817（现 1817）；本轮改动行里**没有**为凑行数压成一行多语句、没有删解释性注释/文档串。

**G6 生效点机制不可伪造（AC-235/c3、REQ-208）**：`review_inputs.py` 从已校验账本读 `operator.override` 承载的
`doc_review_effective@1` / `doc_review_host@1`。判：① 非督导角色/伪造 scope 能否生效；② 生效点**之后**旧占位或
旧报告是否还能放行；③ legacy 兼容分支是否留了“生效后仍走旧路径”的口子；④ 仓库当前**尚未**写生效事件这一点
是否会让注册门在生效前误拒合法路径（反误杀）。

## 输出

首行 `pass` / `fail`；随后 `P0 / P1 / P2` 清单（`file:line` + 触发路径 + 影响 + 最小修法）；
末尾给 `G1`–`G6` 逐条打勾表。判 `pass` 时明确写一句：
“G1–G6 全过；八条迁移未放宽；禁写集与预算未见问题”。
