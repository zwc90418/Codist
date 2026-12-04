STATUS: done

# DRW-0056/T03 r5 修复回执

已修复 R3 的时点不可判定放行路径。F1–F4 均在注册门返回 `E_REVIEW_RECORD_STALE /input/doc_receipt/exec`，三项指定回归通过，四条生产代码变异均命中预期失败。C-1 至 C-9 全部通过。 [证据 SHA-256 清单](../../../run/t03-r5/SHA256SUMS)

## 判定式

| 版本 | 位置 | 判定式 |
|---|---|---|
| r4 | `src/codist/review_inputs.py:118` | `applies = ledger_required and review_schema.is_offset_time(object_at)` |
| r5 | `src/codist/review_inputs.py:121` | `applies = ledger_required` |

账本策略要求收据时，`applies` 和 `need_exec` 为真。绑定先置空，只有时点能解析为带时区的时间才按该时点查账本。时点不可判定时，`trusted_exec` 和 `author` 保持 `None`，注册门返回 stale。可判定的生效前对象仍使用调用方绑定。解析器 docstring 的第三句已写明「时点不可判定时按‘已生效但无法证明’处理：一律 stale，绝不采信调用方绑定。」 [解析器](../../../src/codist/review_inputs.py#L107)

## 反例与变异

四条用例通过正式注册门，使用完整原生收据、匹配的调用方摘要及作者。离线夹具含 `2026-11-14T10:00:00+08:00` 生效事件，缺 `doc_review_host@1` 绑定。修复前 F1–F3 错误返回 `pass`，F4 已返回 stale。修复后四条均断言注册裁决为 `fail`，且唯一 finding 为 `E_REVIEW_RECORD_STALE /input/doc_receipt/exec`。 [修复前](../../../run/t03-r5/before.out) · [修复后](../../../run/t03-r5/counterexamples.out) · [用例](../../../tests/test_doc_review_run.py#L541)

| 用例 | 对象时点 | 进程内生产代码变异 | 结果 |
|---|---|---|---|
| F1 | 省略 `now`，取默认 `None` | 令 `applies` 额外要求 `object_at is not None` | `expected_red=True`。 [日志](../../../run/t03-r5/f1-omitted-time-uses-caller.out) |
| F2 | `"bad"` | 恢复 `ledger_required and review_schema.is_offset_time(object_at)` | `expected_red=True`。 [日志](../../../run/t03-r5/f2-invalid-time-uses-caller.out) |
| F3 | `"2026-11-14T12:00:00"` | `applies` 额外要求时点省略或带时区，使无时区值落入调用方分支 | `expected_red=True`。 [日志](../../../run/t03-r5/f3-naive-time-uses-caller.out) |
| F4 | `"2030-01-01T00:00:00+08:00"` | 对可解析的生效后时点跳过账本绑定分支 | `expected_red=True`。 [日志](../../../run/t03-r5/f4-active-time-skips-ledger.out) |

每次变异只替换测试进程中的生产函数，各运行一个原用例，均在裁决断言中得到 `pass != fail`，执行错误为 0。 [变异脚本](../../../run/t03-r5/mutations.py) · [汇总](../../../run/t03-r5/c4.out)

## 回归正例

- E2 的 12:00 对象配 13:00 生效事件，历史收据仍 `pass`。 [用例](../../../tests/test_doc_review_run.py#L514)
- E4 在 13:00 生效、13:30 有匹配账本绑定，14:00 对象的完整原生收据仍 `pass`，findings 为空。 [用例](../../../tests/test_doc_review_run.py#L532)
- E1 的两种前报变体中，自动发现和两种显式路径均得到 `E_REVIEW_RECORD_STALE /input/doc_receipt/exits/0`，每条路径的 loader 均调用一次，前版原文均未读取。 [用例](../../../tests/test_doc_review_run.py#L477) · [三项复跑日志](../../../run/t03-r5/regression-positive.out)

## 验收与行数

Python 命令使用启动器选出的 `python -X utf8`。各日志末行记录退出码。

| 门禁 | 命令或核对项 | 结果 |
|---|---|---|
| C-1 | `-m unittest tests.test_doc_review_run` | 82 项通过，含原有 78 项和新增 4 项，exit 0。 [日志](../../../run/t03-r5/c1.out) |
| C-2 | `-m unittest tests.test_m6_review tests.test_m8_review_formal_guard` | 69 项通过，exit 0。 [日志](../../../run/t03-r5/c2.out) |
| C-3 | `-m unittest tests.test_review_channel tests.test_review_run_path tests.test_milestones tests.test_review_model tests.test_milestones_confirm` | 93 项通过，exit 0。 [日志](../../../run/t03-r5/c3.out) |
| C-4 | `run/t03-r5/mutations.py` | 4/4 `expected_red=True`，执行错误 0，exit 0。 [日志](../../../run/t03-r5/c4.out) |
| C-5 | `-m codist.arch check arch/ARCH-0001.md --root .` | exit 0，仍报告 `W_ARCH_BUDGET_UNCALIBRATED`。 [日志](../../../run/t03-r5/c5.out) |
| C-6 | `-m codist.drawing check drawings/DRW-0056.md --stage full --root .` | `pass`，exit 0。 [日志](../../../run/t03-r5/c6.out) |
| C-7 | `git diff --check` | exit 0，Git 提示 CRLF 转换。 [日志](../../../run/t03-r5/c7.out) |
| C-8 | 按实际文件计行 | 四项低于上限，exit 0。 [日志](../../../run/t03-r5/c8.out) |
| C-9 | 禁写路径 `git status --porcelain=v1 --untracked-files=all` 与真实账本 SHA-256 比对 | 状态输出 0 字节，三个账本文件前后哈希一致，exit 0。 [日志](../../../run/t03-r5/c9.out) · [轮前](../../../run/t03-r5/ledger-before.json) · [轮后](../../../run/t03-r5/ledger-after.json) |

| 文件 | 轮前 | 轮后 | 净增 | 上限 |
|---|---:|---:|---:|---:|
| `src/codist/review_checks.py` | 1804 | 1804 | 0 | 1817 |
| `src/codist/review.py` | 2089 | 2089 | 0 | 2105 |
| `src/codist/review_inputs.py` | 371 | 377 | +6 | 400 |
| `src/codist/doc_review.py` | 386 | 386 | 0 | 400 |

## 未做项

- R3 原报告为 `fail`，P0=0 / P1=1 / P2=0。本回执记录修复及离线证据，独立复审与任务受理由督导推进。本轮未调用真实外部评审通道。 [R3 原报告](carbon-r3.md)
- 本轮范围为该时点判定缺口。已知注册端 P0 仍归 `toolfix-b9`。
- Git 仅用于只读核对。`ledger/**`、`**/REGISTRY.json`、`drawings/**`、`arch/ARCH-*`、`prd/**`、`reviews/**`、`OWNERS.json` 和 `.codist/agents.json` 均无本轮写入。证据留在本地 Git 忽略的 `run/t03-r5/`。
