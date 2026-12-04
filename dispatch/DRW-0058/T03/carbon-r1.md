**不通过。** 有一项 P1：同一派发在 `requested` 和 `started` 两个时点会选出不同前报，导致派发侧给出的绑定被提交侧拒绝。另外，三条指定命令本次均退出 1，未达到 F 的验收条件。

| 判据 | 结论 | 证据 |
|---|---|---|
| **A · c1 选最近报告** | **P1**。常规路径按派发序和轮次选择，绑定路径、报告 SHA-256、派发 ID、轮次及作答 SHA-256。测试逐字节比较报告，核对三栏与 `exits[]`，并在前报改动一个字节后要求提交拒绝。缺陷在当前派发尚未 `started` 时的排序截点，见下方复现。 | [选择与绑定](F:/codist/src/codist/cross_dispatch_prior.py:155) · [绑定和只读断言](F:/codist/tests/test_m10_cross_dispatch.py:99) · [单字节反例](F:/codist/tests/test_m10_cross_dispatch.py:118) |
| **B · c2 拒更早** | 常规历史下，显式指定旧报告会得到 `E_FIELD_OUT_OF_RANGE`，消息含工具选定的最近路径。测试也检查显式指定最新报告成功，以及调用前后全部报告字节相同。A 的截点缺陷会使该分支报错时指错最近路径。 | [拒绝分支](F:/codist/src/codist/cross_dispatch_prior.py:157) · [正反例与字节比较](F:/codist/tests/test_m10_cross_dispatch.py:129) |
| **C · c3 拒跳轮** | 两种跳轮均有对应拒绝分支。同派发 `1 → 3` 违反相邻轮次要求，跨派发跳过已落盘中间报告违反最近前报要求。两个子例均要求 `E_REVIEW_RECORD_STALE`，并比较拒绝前后的报告字节。 | [连续性检查](F:/codist/src/codist/cross_dispatch_prior.py:78) · [错误码断言](F:/codist/tests/test_m10_cross_dispatch.py:83) · [两个子例](F:/codist/tests/test_m10_cross_dispatch.py:146) |
| **D · 边界与行数** | 行数达标。新模块 **197** 行，`dispatch.py` **791 → 791**，`submit.py` **719 → 720**。工作树另有已修改的 `ledger/current.jsonl` 和五个未跟踪的 T03 文件，无法仅凭状态归因给本轮。14 个 `review*.py` 均无 Git diff；按原始字节与 HEAD 比较，11 个相同，`review.py`、`review_checks.py`、`review_store.py` 仅有 CRLF/LF 差异。缺少施工前字节快照，无法认证这三个文件施工前后逐字节相同。 | [行数预算](F:/codist/drawings/DRW-0058.md:1015) · [声明写集](F:/codist/drawings/DRW-0058.md:1120) · [禁写路径](F:/codist/drawings/DRW-0058.md:1537) |
| **E · 断言与夹具** | 三条 case 有实际断言。夹具写入临时根的正式报告、候选和真实派发事件，调用生产选择器与 `accept_code`。跨派发 delta 由夹具按生产格式构造，外部评审通道由假实现替代。新测试中 `skipTest`、`expectedFailure`、恒真断言均为 **0**。现有用例遗漏了 A 的 `requested` 截点。 | [事件写入](F:/codist/tests/test_worker_contract.py:2486) · [报告构造](F:/codist/tests/test_m10_cross_dispatch.py:31) · [真实受理入口](F:/codist/tests/test_m10_cross_dispatch.py:111) |
| **F · 三条命令实跑** | **未通过**。c1、c2、c3 逐条执行，退出码分别为 **1、1、1**。三次均在 `setUp` 创建 `TemporaryDirectory()` 时报告 `No usable temporary directory found`，均未执行到业务断言。复验只需给测试进程提供可写的隔离临时目录，仓库可继续保持只读。 | [夹具失败位置](F:/codist/tests/test_worker_contract.py:2394) · [PRD 的退出码要求](F:/codist/prd/PRD-0001.md:6934) |
| **G · 变异证据** | **通过输出核验**。C-06 红测记录单字节反例未抛 `SubmitError`；C-07 记录旧路径未抛 `LensError`；C-08 记录两个跳轮子例均未抛 `SubmitError`。三份对应绿测均以 `OK` 结束，六份文件的实算 SHA-256 全部匹配回执。 | [六份摘要](F:/codist/dispatch/DRW-0058/T03/report.md:35) · [C-06 红测](F:/codist/dispatch/DRW-0058/T03/run/C-06-red.out:11) · [C-07 红测](F:/codist/dispatch/DRW-0058/T03/run/C-07-red.out:9) · [C-08 红测](F:/codist/dispatch/DRW-0058/T03/run/C-08-red.out:14) |

**P1 最小复现与修法。** 我用生产排序和连续性函数做了纯内存复现。同一任务按 A、B、C 的顺序写入请求，A、C 各有正式报告。B 已 `requested`、尚未 `started` 时，工具为 B 选出 `reviews/C.json`。只补入 B 的 `started` 事件，报告集合完全相同，工具改选 `reviews/A.json`，提交侧随即以 `E_REVIEW_RECORD_STALE` 拒绝先前选出的 C。原因是 `_dispatch_order` 丢掉了 B 已知的请求序号，`_latest_before` 因此对 B 取消了序号上限。最小修法是保留当前派发的 `requested.seq` 作为截点，继续对候选前报所属派发检查启动历史，并补一条断言，要求 B 启动前后都选 A。[派发序过滤](F:/codist/src/codist/cross_dispatch_prior.py:11) · [截点计算](F:/codist/src/codist/cross_dispatch_prior.py:59) · [提交侧复核](F:/codist/src/codist/cross_dispatch_prior.py:85)

**P0** 无。**P1** 一项，派发与提交对同一前报的判定不一致。  
**P2** 无。

VERDICT: fail