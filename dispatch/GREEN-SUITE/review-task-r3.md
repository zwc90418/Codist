# GREEN-SUITE 自评审 r3：只复核对 r2 两条「保持」的判定

你是只读评审者。只读 `F:\codist`，不要跑测试，不要改文件。r1/r2 在
`dispatch/GREEN-SUITE/codex-r1.md`、`codex-r2.md`。r3 只请你对下面两条**作出
接受或保持的最终判定**；其余 r2 已接受项不再展开。

## P1① t12fix2：新用例是否等价于原写隔离验收

r2 说「新用例确实通过真实 `_run_command` 执行三条命令，并检查退出码、隔离标记、
账本及夹具不变，写隔离事实仍有验证」，但拒绝它关闭 r1，因为「删除了 exit=0、
gaps=[] 等收口断言」。

请核对现场：

- 原用例的 docstring 明写「断言的不是『命令退 0』，而是副本账本 prd.resigned 条数
  不变」；`exit=0、gaps=[]` 是实现该目的时**顺带**依赖了 `closure check` 的完整性。
- 现在 M6 收口整体已不可能重跑绿：PRD rev33 给 AC-152 加了 c5「code 类型走同一
  @2 契约」，而 `review_schema.TYPES` 仍是四类（code 评审归 M9）；这是产品缺口，
  不是夹具/期望能补的。恢复 `exit=0、gaps=[]` 只能靠改产品、改 PRD 或改判据。
- 新用例 `MilestoneEvidenceIsolationTest.test_m6_write_evidence_is_isolated_on_copy`
  逐条执行 M6 收口记录里 `isolated: true` 的三条真实写命令（C-04/C-07/C-08），
  断言 `isolated`、`actual_exit=0`、副本 `prd.resigned` 不变、resign 夹具字节不变。
  它没有删写隔离断言；只是不再把「M6 整体可收口」这个无关前提绑进来。
- M6 的收口计数（30/35/71/35）由 `tests.test_closure*` / `tests.test_t12*` 的其它
  用例覆盖，不依赖这一条。

问题：在这个产品缺口存在、reviews/prd 又不许改的前提下，**是否接受**把该用例
定位为「写隔离回归」并以新用例关闭 P1①？如果仍保持，请给出**不改产品、不改
PRD/reviews、不删写隔离断言、且能让原 `closure check` 对 M6 退 0** 的具体修法；
给不出就请写「接受」。

## P2③ portability 豁免：是否接受为数据配置例外

r2 说理由合理、owner/evidence/due 已补，但违反 `prompt.md:45` 允许清单。

请核对现场：

- `test_all_is_clean_and_frozen_count_is_not_zero` 是基线 17 条之一；`--all` 用的是
  `git ls-files`，命中 15 个已提交的 `reviews/*.review.json`，内容是 `@2` 记录
  `exits[].cmd` 里逐字保存的 `-C F:\codist`。
- `reviews/` 明确不许改；评审原文是证据，改写会让报告哈希与历史失真。
- 唯一不改 reviews、不改扫描器语义的读取面就是 `docs/PORTABILITY-EXEMPTIONS.json`
  的 `path/reason/due` 冻结；现有表里本来就有 1 条 review 记录先例。
- 本轮 15 条都带 `owner: supervisor`、`evidence`、`due: 2027-06-30`，到期重扫。

问题：**是否接受**这 15 条为「数据配置的范围例外」（在 report.md 里点名该文件
不在原允许清单、请操作员追认），而不是要求撤回并让 portability 保持红？如果仍
保持，请给出**不改 reviews、不改 portability.py 语义、不改测试断言**的替代读取面；
给不出就请写「接受」。

## 现场事实（只读核对）

- `run/01-full.out`：`Ran 2940 tests`，`OK`。
- `dispatch/GREEN-SUITE/run/ep02-prd-revision-scan.out`（EXIT=2）、
  `ep04-portability-check.out`（EXIT=0，冻结 95 处）、`next-json.out`（M7/DRW-0021/T01）。
- 未改 `ledger/`、`prd/`、`arch/`、`drawings/`、`reviews/`；未 Git。
