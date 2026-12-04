STATUS: done

# DRW-0056/T03 r4 修复回执

R2 的三条 P1 均有接缝用例覆盖。C-1 至 C-8 全部通过，E1 至 E4 共四条用例通过。E1 至 E3 的必验变异 3/3 命中预期断言，E4 的附加变异也命中，测试执行错误为 0。 [证据哈希](../../../run/t03-r4/SHA256SUMS)

## 策略解析与调用点

```python
resolve_document_policy(
    events, artifact, object_at, caller_trusted_exec=None, caller_author=None,
    *, claimed_exec=None, policy=None,
) -> DocumentReceiptPolicy
```

- `review_inputs.resolve_document_policy` 返回 `applies`、`required`、`require_native`、`need_exec`、`trusted_exec`、`author`。不变量写在 docstring 中：**生效与否只看对象时点；绑定来源只看生效与否。** `require_native` 与 `required` 同值。生效时按制品身份与对象时点核宿主事件，`claimed_exec` 仅用于匹配账本摘要。生效前保留显式摘要和作者，任一给出便要求执行复核。 [解析器](../../../src/codist/review_inputs.py#L107)
- 当前对象的 `_check_doc_receipt_gate` 与 legacy 拦截入口 `document_policy_findings` 使用同一解析器。正式评审启动也用它取当前候选作者。为通过架构层级检查，`EffectivePolicy` 和时间比较逻辑一并归入 `review_inputs`，`doc_review` 保留原导入接口。 [注册门](../../../src/codist/review_checks.py#L988) · [正式启动](../../../src/codist/review_record_gate.py#L53) · [兼容导入](../../../src/codist/doc_review.py#L14)
- `prior_document_loader` 与 `_verify_prior_node` 都经 `prior_document_policy`，用已核前版注册事件的时间作为前版对象时点，并按前版身份匹配宿主摘要。显式传入前报时仍查找前版链，并可复用同版读取器。生效前自动查找没有账本绑定可用，调用方仍可凭显式摘要与作者复核历史收据。原 r3 正例覆盖了这两种结果。 [前版解析](../../../src/codist/review_inputs.py#L142) · [前报核验](../../../src/codist/review_checks.py#L1570) · [前报归并](../../../src/codist/review_checks.py#L1747) · [r3 正例](../../../tests/test_doc_review_run.py#L391)

## 反例与变异

先在 r3 生产代码上运行新增用例，E1 的两个子例、E2、E3 均命中预期失败，E4 通过。修复后用变异脚本逐个替换测试进程中的生产函数体并重跑目标用例。 [修复前日志](../../../run/t03-r4/before.out) · [脚本](../../../run/t03-r4/mutations.py) · [变异总表](../../../run/t03-r4/mutations.out)

| 用例 | 构造与断言 | 生产变异后的断言失败 |
|---|---|---|
| E1 | 前报生成于 12:00，策略 12:01 生效，前版 12:03 注册。分别去掉成功行 `receipt_hash`、换成 `custom-cli` + `declared` 并重绑摘要。自动和显式（自带读取器、复用 loader 读取器）三个路径各调用 loader 一次，均在 `E_REVIEW_RECORD_STALE /input/doc_receipt/exits/0` 拒绝，原文读取为零，`receipt_verified=False`，无继承。 [用例](../../../tests/test_doc_review_run.py#L477) | 只为携带显式摘要的前报关闭原生判据，两个子例都错误得到 `receipt_verified=True`。 [日志](../../../run/t03-r4/e1-explicit-prior-skips-native.out) |
| E2 | 对象时点 12:00，成功行省略旧格式允许省略的 `receipt_hash`，11:00 有匹配宿主绑定，调用方摘要与作者匹配。加入 13:00 的生效事件前后均为 `pass`。 [用例](../../../tests/test_doc_review_run.py#L514) | 让已有账本执行摘要提前触发原生检查，注册在 `/input/doc_receipt/exits/0` 误拒。 [日志](../../../run/t03-r4/e2-ledger-exec-forces-native.out) |
| E3 | 完整原生收据、12:00 对象及错误显式摘要保持相同。仅加入 13:00 生效事件，完整注册裁决仍与基线相同，stale 位于 `/input/doc_receipt/exec`。 [用例](../../../tests/test_doc_review_run.py#L522) | 只要存在生效事件就覆盖显式值，注册错误变为 `pass`。 [日志](../../../run/t03-r4/e3-future-policy-replaces-explicit-exec.out) |
| E4 | 13:00 生效、13:30 账本绑定匹配，14:00 对象使用完整原生收据。即使显式摘要和作者与可信绑定不同，注册仍为 `pass` 且 findings 为空。 [用例](../../../tests/test_doc_review_run.py#L532) | 跳过生效后的账本绑定切换，注册在 `/input/doc_receipt/exec` 误拒。 [日志](../../../run/t03-r4/e4-active-policy-ignores-ledger-binding.out) |

## 验收记录

Python 命令使用启动器规则解析出的 `python -X utf8`。日志末行记录退出码。

| 门禁 | 命令或核对项 | 结果 |
|---|---|---|
| C-1 | `-m unittest tests.test_doc_review_run` | 78 项通过，exit 0。 [日志](../../../run/t03-r4/c1.out) |
| C-2 | `-m unittest tests.test_m6_review tests.test_m8_review_formal_guard` | 69 项通过，exit 0。 [日志](../../../run/t03-r4/c2.out) |
| C-3 | `-m unittest tests.test_review_channel tests.test_review_run_path tests.test_milestones tests.test_review_model tests.test_milestones_confirm` | 93 项通过，exit 0。 [日志](../../../run/t03-r4/c3.out) |
| C-4 | `-m unittest -v -k test_r4_e tests.test_doc_review_run` 及 `run/t03-r4/mutations.py` | 四条用例通过，必验变异 3/3，含 E4 共 4/4 为 `expected_red=True`，两命令 exit 0。 [绿测](../../../run/t03-r4/c4.out) · [红测](../../../run/t03-r4/mutations.out) |
| C-5 | `-m codist.arch check arch/ARCH-0001.md --root .` | exit 0，输出 `W_ARCH_BUDGET_UNCALIBRATED`。 [日志](../../../run/t03-r4/c5.out) |
| C-6 | `-m codist.drawing check drawings/DRW-0056.md --stage full --root .` | pass，exit 0。 [日志](../../../run/t03-r4/c6.out) |
| C-7 | `git diff --check` | exit 0，Git 输出 CRLF 转换提示。 [日志](../../../run/t03-r4/c7.out) |
| C-8 | 逐文件计行并比较上限 | 四项达标，exit 0。 [日志](../../../run/t03-r4/c8.out) |

| 文件 | 轮前 | 最终 | 上限 |
|---|---:|---:|---:|
| `src/codist/review_checks.py` | 1807 | 1804 | 1817 |
| `src/codist/review.py` | 2089 | 2089 | 2105 |
| `src/codist/review_inputs.py` | 312 | 371 | 400 |
| `src/codist/review_record_gate.py` | 279 | 279 | 400 |

## 未做项

- 新一轮外部评审及受理由督导处理。R2 中单列给 `toolfix-b9` 的已知注册端 P0 未纳入本轮。
- Git 操作限只读检查。三个真实账本文件的 SHA-256 在验收前后逐项一致，保护路径的 Git 状态为空。 [守护检查](../../../run/t03-r4/protected-paths.out) · [轮前](../../../run/t03-r4/ledger-before.json) · [轮后](../../../run/t03-r4/ledger-after.json)
