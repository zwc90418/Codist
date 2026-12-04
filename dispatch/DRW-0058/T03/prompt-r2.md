# DRW-0058/T03 · r2：修评审 P1（前报选择在 `started` 前后不一致）

`dispatch/DRW-0058/T03/carbon-r1.md` 判 fail，**P0=0 / P1=1**。只修这一条，别动其它设计。

## P1 是什么（评审已给纯内存复现）

同一任务按 A、B、C 顺序 `dispatch.requested`，A、C 各有正式报告；**B 已 requested、尚未 started** 时：

- 工具为 B 选出 `reviews/C.json`（错：C 是 B 之后的派发）；
- 只补入 B 的 `started` 事件（报告集合完全不变），工具改选 `reviews/A.json`；
- 提交侧拿先前选出的 C 去复核 → `E_REVIEW_RECORD_STALE`。

根因就在 `src/codist/cross_dispatch_prior.py`：

- `_dispatch_order()`（第 11 行）只收集「`requested` 且 `dispatch_id` 已在 started/ended 里」的派发，
  于是**当前派发还没 started 时压根不在 `order` 里**；
- `_latest_before()`（第 59 行）因此 `limit = order.get(dispatch_id) = None` → 取消序号上限，
  退化成「全库最新」，把之后的派发也算进来。

## 修法（评审给的最小形态）

1. **截点用当前派发的 `requested.seq`**，而不是「它有没有 started」：
   - 当前派发的 `dispatch.requested` 事件一定在账本里（是它在发起派发），把它的事件序号作为上限；
   - 候选前报所属派发**仍要检查启动历史**（只有 started/ended 的派发才可能产报告），这条保留；
   - `started` 前后，同一派发选出的前报必须**完全相同**。
2. 补一条断言：**同一派发生成前后各选一次，两次都选 A**（即 `requested` 时点与 `started` 后时点一致），
   且两次返回的 `(path, report_sha256, dispatch_id, round)` 四元组逐字段相等。

## 判据

```powershell
E:\python\python.exe -X utf8 -m unittest tests.test_m10_cross_dispatch.CrossDispatch.test_accept_latest_persisted_same_task_report
E:\python\python.exe -X utf8 -m unittest tests.test_m10_cross_dispatch.CrossDispatch.test_reject_explicit_older_report
E:\python\python.exe -X utf8 -m unittest tests.test_m10_cross_dispatch.CrossDispatch.test_reject_skipped_intermediate_round
E:\python\python.exe -X utf8 -m unittest tests.test_m10_cross_dispatch
```

四条都必须 exit 0。**注意**：`TEMP/TMP` 必须指向可写目录（本机 `F:\codist\.tmp`），评审那边报的
`No usable temporary directory found` 是它的沙箱问题，不是你的事，但你要保证在本机能跑。

变异证据：把截点改回 `order.get(dispatch_id)`（即评审点的旧行为）→ 新增的「started 前后一致」断言必须变红。

## 纪律

- 只许改 `src/codist/cross_dispatch_prior.py` 与 `tests/test_m10_cross_dispatch.py`；`dispatch.py`/`submit.py` 保持现状。
- `src/codist/review*.py` 一个字节都不许动。
- 新模块 ≤400 行；不许削弱任何断言。
- 报告写 `dispatch/DRW-0058/T03/report-r2.md`。结尾 `STATUS: done | blocked`。
