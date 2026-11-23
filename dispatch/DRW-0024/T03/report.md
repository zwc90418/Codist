# DRW-0024/T03 施工回执

**AC-184/c1–c5 已交付，申请验收。** 新 ARCH 报告的五条题面接入既有 macro/micro 与注册门，判决仍归 `review_rubric`。49 份报告按原字节校验，旧判不变。三处旧夹具按裁定三迁移，48 项回归全绿；独立复审 R5 无 findings。

前置核对：`py -m codist.next --json` 派工 `DRW-0024/T03`；DRW-0024 rev1 注册 seq 381；T01/T02 分别在 seq 385/396 受理。未改 `review_lenses`、Git、账本、图纸或制品，未跑 `--stage full`。

## C-01 至 C-06

| 步骤 | 命令 | Exit / 证据 |
| --- | --- | --- |
| C-01 | `py -X utf8 -m unittest tests.test_arch_rubric.ArchRubric.test_arch_lenses_read_from_report_and_evidenced_p1` | **1**，实现前 `C-01.out` 原始红灯 |
| C-02 | `py -X utf8 -m unittest tests.test_arch_rubric.ArchRubric.test_arch_lenses_read_from_report_and_evidenced_p1` | **0**，`C-02.recheck.out` |
| C-03 | `py -X utf8 -m unittest tests.test_arch_rubric.ArchRubric.test_arch_rejects_unsupported_escalation` | **0**，`C-03.recheck.out` |
| C-04 | `py -X utf8 -m unittest tests.test_arch_rubric.ArchRubric.test_code_review_not_required_five_guards` | **0**，`C-04.recheck.out` |
| C-05 | `py -X utf8 -m unittest tests.test_arch_rubric.ArchRubric.test_overlapping_libraries_and_p1_triggers` | **0**，`C-05.recheck.out` |
| C-06 | `py -X utf8 -m unittest tests.test_arch_rubric.ArchRubric.test_unprotected_concurrent_write_is_p0_or_p1` | **0**，`C-06.recheck.out` |

C-01 的原始失败是 `AssertionError: Items in the first set but not the second`：真实 `arch_review` 返回了 `macro=pass`、`micro=pass`，但 `payload` 缺 `arch_guards`，五个键全未判，不是导入失败。没有以本轮绿色重跑替代原红灯。

## 搬迁与额度

- 旧 `review_rubric.py:58–59` 的 fundamental 码 → `src/codist/arch_rubric.py:14`；旧 `review_rubric.py:397–403` 的双线与关注点闭集 → `src/codist/arch_rubric.py:17`。
- 旧 `review_rubric.py:1017–1051` 的 `_check_line` → `src/codist/arch_rubric.py:166`；旧 `review_rubric.py:1107–1150` 的 `_check_fundamental` → `src/codist/arch_rubric.py:203`。
- 新五条题面、证据下限和 finding 匹配在 `src/codist/arch_rubric.py:40`、`:69`、`:114`。`src/codist/review_rubric.py:1032` 起只接收 ARCH 判据输出、映射为原有 findings/payload，并保留既有综合判决。
- 旧 `review_checks.py:781` 的通用 `evidence_problems` 实现 → `src/codist/review_rubric.py:1015`，旧调用名保留转发；固定状态集合也从 `review_checks.py:1299` 移到 `src/codist/review_rubric.py:54`，由门与题面共享。
- `review_rubric.py` 相对基线删 97 行、增 64 行，1658 → 1625，**净减 33，余 33**；`review_checks.py` 1825 → 1817，**净减 8，余 14**；`review_record_gate.py` 229 → 236，余 164。差异行数与原始 LF 计数复核一致；未改 ratchet。

## 五条成对证据

- 真实入口冒烟：真实入口 E2E 且离线隔离外部依赖通过；缺任何一项，漏报、错引证据或只给 P2 都拒，同一观察的 P1 才满足题面。
- 集中配置与启动校验：两项齐备通过；分散配置或未在启动校验，拒无 finding/P2，接受同一观察的 P1。
- 窄口平铺：职责切片、I/O 分离且不预造框架通过；任一不成立必须有证据 P1。只凭假设要求加抽象即使是 P3 也拒；改成有模块或设计点及观察的现实证据，通过此项检查。
- 主流简洁栈：无重复依赖、无不必要自研或分布式组件通过；同职责重叠库、二十行内可解却自研、单机低并发却引入分布式组件分别要求带同一证据的 P1，漏报和 P2 都拒。
- 并发共享写：同有共享写但具备保护的正例通过；缺事务/锁/CAS 保护的反例只接受有同一观察的未关闭 P0/P1，P2、错引、已关闭或自报豁免都不能充数。

注册门另验证：新 ARCH 缺任一透镜或证据为空即拒；P1 无模块/设计点及观察拒，补证后证据门通过（未清 P1 仍可被既有注册门拒绝）。`type=code` 不要求五条；它也不能靠伪装 ARCH 制品的类型绕过门。

## 回放与字节校验

- `tests/fixtures/arch-history-45.json` 是裁定签发的静态清单，`ac_reference=45`、`count=47`、`source.seq=381`、截点 `2026-11-23T22:46:48+08:00`。相对 AC 的 45，按报告时间排序的新增两份是 `reviews/PRD-0001.rev37.review.json`（`2026-11-23T02:34:45+08:00`）与 `reviews/ARCH-0001.rev29.review.json`（`2026-11-23T08:45:59+08:00`）。
- AC 写 8 份缺 ARCH 题面的历史 ARCH 报告，截点实测 **9** 份，按时间第九份是 `reviews/ARCH-0001.rev29.review.json`。不筛除；9 份原字节回放均保持通过。
- 另外两份 `pre_gate` 是 `reviews/RV-0007.json`（`2026-11-24T02:00:00+08:00`）与 `reviews/ARCH-0001.rev30.review.json`（`2026-11-24T02:26:30+08:00`），不计入 47，也不追加新门禁。
- 摘要从原始 `read_bytes()` 做 SHA-256，不重排 JSON、不归一换行。注册门用同一份字节解析并计算摘要，通过 `review_checks.gates` 与检查器共用 `arch_rubric.history()`：必须相对路径和摘要同时等于签发清单，不认自填 `at` 或缺栏目。测试对 49 项分别重算 SHA-256，并与清单中的旧验证结果及原 `conclusion`、`findings` 逐条比对；`Get-FileHash -Algorithm SHA256` 独立复算 49 项，0 不符。清单本轮夹具迁移未编辑，不在运行时扫描或重收。

## 裁定三：真实夹具迁移

- `tests/test_review_record_gate.py:90`：`report_of` 的 ARCH 记录没三栏；只在 `kind=arch` 时补 `rubric.lenses`（题面数据在 `tests/test_review_record_gate.py:69`），原 scope、pins、报告 findings 及注册断言均保留。
- `tests/test_m6_review.py:1920`：`_arch_report` 原来只有 omissions 或调用者指定的裁决；复制原 rubric 后只在 `lenses` 键未提供时补默认，双线缺失、候选、裁决、fundamental 反例仍原样进入判定。
- `tests/review_rubric/arch_macro/probe.py:40`：`_report` 原只有 omissions；补三栏，但仍以缺 macro 的原双线触发原码和路径；等目标导入探测完成后才加载共享夹具。

迁移前后**完全相同的命令与 48 个测试名**：

```powershell
py -X utf8 -m unittest -v tests.test_m6_review.ArchReview tests.review_rubric.arch_macro.probe.Probe tests.test_review_record_gate tests.test_review_gate_roots
```

迁移前 `migration-before-48.out`：exit **1**，13 项失败（5 个双线、1 个 macro 探针、5 个 ARCH 注册、2 个 pin-only 注册）。迁移后 `migration-final-48.out`：exit **0**，48 项通过，未使用内存补丁、删除/跳过用例或放宽断言。

## 门禁与独立复审

- `py -X utf8 -m unittest tests.test_arch_rubric.ArchRubric`：exit **0**，6 项。
- `py -X utf8 -m codist.arch check arch/ARCH-0001.md`：exit **0**，无 `E_ARCH_RATCHET*`；`py -X utf8 dispatch/M8/tools/src_slack.py`：exit **0**。见 `arch-check-recheck.out`、`src-slack-recheck.out`。
- `py -X utf8 -m unittest tests.test_review_rubric tests.test_review_checks`：exit **1**，仓库没有这两个模块名。实际等价探针及相邻评审回归：`py -X utf8 -m unittest -v tests.review_rubric.prd_baseline.probe tests.review_rubric.arch_macro.probe tests.review_checks.bind_inputs.probe tests.test_review_lenses tests.test_review_record tests.test_review_gate_roots`，exit **0**，28 项（`review-real-suites.out`）。
- `py scripts/review.py --prompt-file dispatch/DRW-0024/T03/review-task-r5.md --out dispatch/DRW-0024/T03/review-r5.json --model gpt-6.2-astra --effort high --timeout 900 --retries 2`：exit **0**。R1 有 2 P1 / 3 P2，R2 有 1 P1 / 2 P2，R3 清零；R4 迁移复审仅 1 P3（显式 `lenses` 不应被覆盖），修后 R5 **pass，无 P0/P1/P2/P3**。

未做／不确定项：ARCH 模块仍由制品标为 `planned`，`arch check` 的施工期告警保留，不改制品。更宽的 `tests.test_m6_review` 仍有两项与本任务无关的旧失败（`ReviewAxes.test_c3`、`ReviewEntry.test_c3`，在 `baseline-regression.out` 已见；`m6-recheck.out` 重现），不改其语义。未替督导写受理事件。

STATUS: done
