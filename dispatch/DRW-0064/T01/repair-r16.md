# DRW-0064/T01 rev3 r16 修补记录

派工 D-993d32c5e3fc4576b8b9f9c42784d226，运行 1ad1442b69304ee884ad7b04edd933f6。REQ-210 / AC-236。

| Finding | 实现 | 修法 | 回归 |
|---|---|---|---|
| F-01 | [closure.py:1403](../../../src/codist/closure.py#L1403) | 证据命令和豁免复跑在锁外准备。校验账本头和输入快照后，在写锁内用同一有效时刻重判债务、影响门、豁免和收口。覆盖锁外过期而锁内仍有效的回拨，也覆盖锁内已过期时零追加。 | [test_ledger_time_view.py:2085](../../../tests/test_ledger_time_view.py#L2085) · [F-01.out](../../../run/workers/1ad1442b69304ee884ad7b04edd933f6/F-01.out) · 退出 0 |
| F-02 | [supervisor_adhoc.py:306](../../../src/codist/supervisor_adhoc.py#L306) · [activation.py:105](../../../src/codist/activation.py#L105) | 探针后按锁内可见前缀复核活动图 pin、current_task、注册写集和显式写路径。探针期间 T01 切到 T02 时恢复 drained，拒绝旧写集，worker 启动次数为零。原有待办任务预览读取迁到激活服务。 | [test_ledger_time_view.py:2145](../../../tests/test_ledger_time_view.py#L2145) · [F-02.out](../../../run/workers/1ad1442b69304ee884ad7b04edd933f6/F-02.out) · 退出 0 |
| F-03 | [supervisor_adhoc.py:320](../../../src/codist/supervisor_adhoc.py#L320) | 启动报错后根据已验证的物理账本判断 started 是否落盘。HEAD 写入失败且 started 已存在时，保留 running 状态、inflight 和审计基线。同一派工 ID 重试不会追加第二个 started。 | [test_ledger_time_view.py:2186](../../../tests/test_ledger_time_view.py#L2186) · [F-03.out](../../../run/workers/1ad1442b69304ee884ad7b04edd933f6/F-03.out) · 退出 0 |
| F-04 | [ledger_core.py:58](../../../src/codist/ledger_core.py#L58) · [grant.py:49](../../../src/codist/grant.py#L49) · [supervisor_authority.py:147](../../../src/codist/supervisor_authority.py#L147) | 授权查询与裁决复用撤销时间谓词，并继续按 seq 隔离授权。较早时间的历史撤销无效，同刻撤销仍有效。 | [test_ledger_time_view.py:2227](../../../tests/test_ledger_time_view.py#L2227) · [F-04.out](../../../run/workers/1ad1442b69304ee884ad7b04edd933f6/F-04.out) · 退出 0 |
| F-05 | [test_ledger_time_view.py:111](../../../tests/test_ledger_time_view.py#L111) | AST 门在各作用域追踪前缀时间迭代器的局部绑定和别名，检查循环和推导式中解包出的有效时间。seq 比较和委托给时间模块的判断通过。 | [test_ledger_time_view.py:2249](../../../tests/test_ledger_time_view.py#L2249) · [F-05.out](../../../run/workers/1ad1442b69304ee884ad7b04edd933f6/F-05.out) · 退出 0 |

## 兼容回归

收口、影响门、授权、裁决和临时派工的 46 项定向兼容通过。架构检查退出 0，仍报告 ledger_time_view 已落盘但架构登记为 planned，以及预算尚未校准。 [compat-focused.out](../../../run/workers/1ad1442b69304ee884ad7b04edd933f6/compat-focused.out) · [arch-check.out](../../../run/workers/1ad1442b69304ee884ad7b04edd933f6/arch-check.out)

扩展兼容三组中的四项失败在恢复派工前源码后复现。三组分别涉及第二条 R1 豁免缺有效授权、两种旧授权引用的可见性断言、临时派工在恢复协调后仍拒绝再次排空。

- 收口三栏报告。 [compat-closure.out](../../../run/workers/1ad1442b69304ee884ad7b04edd933f6/compat-closure.out) · [baseline-closure.out](../../../run/workers/1ad1442b69304ee884ad7b04edd933f6/baseline-closure.out)
- 旧授权引用。 [compat-grant-authority.out](../../../run/workers/1ad1442b69304ee884ad7b04edd933f6/compat-grant-authority.out) · [baseline-grant.out](../../../run/workers/1ad1442b69304ee884ad7b04edd933f6/baseline-grant.out)
- 临时派工再次排空。 [compat-adhoc.out](../../../run/workers/1ad1442b69304ee884ad7b04edd933f6/compat-adhoc.out) · [baseline-adhoc.out](../../../run/workers/1ad1442b69304ee884ad7b04edd933f6/baseline-adhoc.out)

C-08 首次运行中临时快照的 ResourceWarning 混入 CLI stderr。夹具显式清理快照后，原命令通过，stderr 断言保持原样。 [C-08-unittest-first.out](../../../run/workers/1ad1442b69304ee884ad7b04edd933f6/C-08-unittest-first.out) · [C-08-unittest.out](../../../run/workers/1ad1442b69304ee884ad7b04edd933f6/C-08-unittest.out)

## 复审

上一轮官方 HostReview 结论 fail，P0=0、P1=4、P2=1。当前修补版交督导重建代码包并发起官方复审。 [上一轮官方 HostReview](../../../reviews/D-559138bde6304c938b821546d806b8eb.json)
