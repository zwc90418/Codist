# DRW-0058/T03 r2 修复回执

`carbon-r1` 报告的 P1 已修复。当前派发的 `dispatch.requested.seq` 固定前报截点，候选报告所属派发仍须有 `started` 或 `ended` 记录。生产模块 197 行，符合 400 行上限。[截点和候选筛选](../../../src/codist/cross_dispatch_prior.py#L11) · [选择入口](../../../src/codist/cross_dispatch_prior.py#L155)

新增用例在隔离根写入 A、B、C 的派发事件以及 A、C 的正式报告。只追加 B 的 `started` 事件，两次均选 A，并逐字段核对 `path`、`report_sha256`、`dispatch_id`、`round`。测试也核对报告字节保持一致。[回归断言](../../../tests/test_m10_cross_dispatch.py#L129)

## 回归结果

四条命令均以 `TEMP=TMP=F:\codist\.tmp` 运行。

| 判据 | 命令 | 退出码 | 结果 |
|---|---|---:|---|
| C-06 | `E:\python\python.exe -X utf8 -m unittest tests.test_m10_cross_dispatch.CrossDispatch.test_accept_latest_persisted_same_task_report` | 0 | 1 条通过 |
| C-07 | `E:\python\python.exe -X utf8 -m unittest tests.test_m10_cross_dispatch.CrossDispatch.test_reject_explicit_older_report` | 0 | 1 条通过 |
| C-08 | `E:\python\python.exe -X utf8 -m unittest tests.test_m10_cross_dispatch.CrossDispatch.test_reject_skipped_intermediate_round` | 0 | 1 条通过 |
| 模块回归 | `E:\python\python.exe -X utf8 -m unittest tests.test_m10_cross_dispatch` | 0 | 4 条通过 |

图纸全量校验输出 `pass`，`git diff --check` 退出 0。Git 操作均为只读。用修复前后的 SHA-256 核对了 `dispatch.py`、`submit.py` 及 14 个 `review*.py`，16 个文件字节均一致。

## 变异证据

修复前先以新增用例跑红。修复后在独立 Python 进程内，把选择函数的 `requested.get(dispatch_id)` 换回 `order.get(dispatch_id)`，交给相同的生产选择入口，然后运行 `test_selects_same_prior_before_and_after_dispatch_started`。进程退出 1，失败落在四元组断言。原始失败输出中的路径差异如下，第二个四元组仍对应 A。

```text
FAIL: test_selects_same_prior_before_and_after_dispatch_started
First differing element 0:
- (('reviews/D-late.json',
+ (('reviews/D-early.json',
Ran 1 test
FAILED (failures=1)
```

本回执记录修复和本地验证结果。`carbon-r1` 的评审计数为 P0=0、P1=1、P2=0，r2 独立复评待办。

STATUS: done
