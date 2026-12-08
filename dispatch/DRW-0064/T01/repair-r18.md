# DRW-0064/T01 rev3 r18 修补记录

派工 D-ea318c512ab34623b3461b8a10d14cf4，运行 a9161411654f4dbb937fa651ddd360a8。REQ-210 / AC-236。

| 发现 | 实现与行为 | 回归 | 修复前 / 修复后退出码 |
|---|---|---|---|
| F-01 | [ledger_core.py:56](../../../src/codist/ledger_core.py#L56)。授权查询与裁决按可见前缀中的 seq 判断先后。同刻定向撤销生效，倒序历史的歧义候选保留，提前撤销命令零追加。 | [test_ledger_time_view.py:2242](../../../tests/test_ledger_time_view.py#L2242) · [test_ledger_time_view.py:2466](../../../tests/test_ledger_time_view.py#L2466) | [baseline-F-01.out](../../../run/workers/a9161411654f4dbb937fa651ddd360a8/baseline-F-01.out) 1 / [F-01.out](../../../run/workers/a9161411654f4dbb937fa651ddd360a8/F-01.out) 0 |
| F-02 | [supervisor_wake.py:249](../../../src/codist/supervisor_wake.py#L249)。常驻重新读取可见的请求与终态。历史屏障前无终态唤醒，等时发布一次。两条旧恢复夹具将未来事件安排在终态之后，保留风险阻断与放行断言。 | [test_ledger_time_view.py:2498](../../../tests/test_ledger_time_view.py#L2498) · [test_supervisor_resume.py:1293](../../../tests/test_supervisor_resume.py#L1293) | [baseline-F-02.out](../../../run/workers/a9161411654f4dbb937fa651ddd360a8/baseline-F-02.out) 1 / [F-02.out](../../../run/workers/a9161411654f4dbb937fa651ddd360a8/F-02.out) 0 |
| F-03 | [supervisor_adhoc.py:248](../../../src/codist/supervisor_adhoc.py#L248) · [supervisor_lease.py:240](../../../src/codist/supervisor_lease.py#L240)。锁内有效时刻决定当前任务与写权。墙钟回拨到激活前仍可凭有效权限派工，探测后的锁内复核仍拦住已切换的任务。 | [test_ledger_time_view.py:2531](../../../tests/test_ledger_time_view.py#L2531) | [baseline-F-03.out](../../../run/workers/a9161411654f4dbb937fa651ddd360a8/baseline-F-03.out) 1 / [F-03.out](../../../run/workers/a9161411654f4dbb937fa651ddd360a8/F-03.out) 0 |
| F-04 | [closure.py:1450](../../../src/codist/closure.py#L1450)。收口确认在证据收集前检查 hold 和评审债务，提交时锁内复核。有效 hold 返回 2，证据收集未调用，账本与 HEAD 字节一致。 | [test_ledger_time_view.py:2568](../../../tests/test_ledger_time_view.py#L2568) | [baseline-F-04.out](../../../run/workers/a9161411654f4dbb937fa651ddd360a8/baseline-F-04.out) 1 / [F-04.out](../../../run/workers/a9161411654f4dbb937fa651ddd360a8/F-04.out) 0 |
| F-05 | [supervisor_adhoc.py:183](../../../src/codist/supervisor_adhoc.py#L183) · [activation.py:176](../../../src/codist/activation.py#L176)。移交前记录预期文件指纹，完成移交后才写 STARTED。分别注入在途元数据写失败和状态投影失败，保留原 requested，重试沿用原 run ID，只启动一次。 | [test_ledger_time_view.py:2583](../../../tests/test_ledger_time_view.py#L2583) | [baseline-F-05.out](../../../run/workers/a9161411654f4dbb937fa651ddd360a8/baseline-F-05.out) 1 / [F-05.out](../../../run/workers/a9161411654f4dbb937fa651ddd360a8/F-05.out) 0 |
| F-06 | [test_ledger_time_view.py:51](../../../tests/test_ledger_time_view.py#L51)。AST 门识别前缀时间二元组的下标读取、局部别名与循环绑定，同时保留合法 seq 比较和独立变量反例。 | [test_ledger_time_view.py:2645](../../../tests/test_ledger_time_view.py#L2645) | [baseline-F-06.out](../../../run/workers/a9161411654f4dbb937fa651ddd360a8/baseline-F-06.out) 1 / [F-06.out](../../../run/workers/a9161411654f4dbb937fa651ddd360a8/F-06.out) 0 |

## 兼容验证

定向兼容 30 项通过。架构检查退出 0，保留 planned 模块和未校准预算两项原有告警。[compat-focused.out](../../../run/workers/a9161411654f4dbb937fa651ddd360a8/compat-focused.out) · [arch-check.out](../../../run/workers/a9161411654f4dbb937fa651ddd360a8/arch-check.out)

常驻、临时派工、收口、账本四组的失败清单与 r17 一致。授权与裁决组保留三处原有失败，另有以下三处旧断言仍按原始时间判断撤销。该测试文件在本轮声明写集之外。

- `test_decimal_revoke_cannot_precede_its_grant` 在有效时间已到时仍期望旧定向撤销无效。
- `test_expiry_listed_and_allocation_invalid` 的 `grant_id` 子用例在有效时间已到时仍期望旧引用只命中较早授权。
- `test_revoke_targets_recorded_grant_id` 的 `capability_ref` 子用例在有效时间已到时仍期望旧引用只命中较早授权。

新回归覆盖等时定向撤销、提前撤销零追加和旧引用的前缀歧义。[F-01.out](../../../run/workers/a9161411654f4dbb937fa651ddd360a8/F-01.out) · [compat-grants.out](../../../run/workers/a9161411654f4dbb937fa651ddd360a8/compat-grants.out) · [分组退出码与逐项对照](../../../run/workers/a9161411654f4dbb937fa651ddd360a8/r18-compatibility.json)

## 官方复审

r17 官方 HostReview 结论 fail，P0=0、P1=5、P2=1。 督导接续重建代码包并运行官方 HostReview。 [r17 官方报告](../../../reviews/D-d213ef86790f4c76a84a739194888f22.json)
