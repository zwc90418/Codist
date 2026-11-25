STATUS: blocked
PROPOSE: repair

**卡点：DRW-0025/T05，REQ-174 / AC-200 c1、c4。** `ready_to_accept` 不是可验收凭据，且现有进程树接口不支持按静默状态回收。两处涉及施工白名单外的生产者，不能在消费者里猜测或绕过。

1. **c1：缺门禁、提交门和同轮评审的绑定。** `src/codist/worker.py:195` 生成独立 `run_id`，默认写入 `.codist/runs/<run_id>/inbox/`；`:121` 写的是禁写集差异审计，`:222` 发布信封时将 `report_path` 固定为 `None`。该入口既不写 `dispatch.*` 事件，也不调用 `src/codist/supervisor_loop.py:317` 的在途映射写入接口。已有消费者 `src/codist/submit.py:693` 要求按 dispatch 和制品绑定校验提交收据及同一份 `@2` 报告。现有信封不能证明这些事实，扫描最近的报告也不能证明是同一轮。
2. **c4：缺在途回收与切组接缝。** `src/codist/process_tree.py:142` 只提供同步、启动时给定固定 `timeout` 的入口，Windows Job / Linux owner 未向调用方提供运行期取消能力。`src/codist/worker.py:148` 负责流式输出，`:194` 负责组选择，但没有将 `stall_exceeded` 的结果传给进程树 owner 的接缝，也没有接收切组指令的入口。把静默阈值当墙钟超时会误杀仍在输出的任务；按未绑定的 PID 强杀也不能证明回收的是本轮进程树。

**复核：** 直接调用 Python 3.12.9（`py` 启动器找不到解释器），`-X utf8 -m codist.next --json` 返回 `target=DRW-0025/T05`；只读核对到 PRD rev40、ARCH rev38 注册 seq 437（`6bb6bd13…`）及 T05 激活 seq 439。复用 `tests/test_worker_entry.py:31` 的离线假通道与临时账本，真实 worker 输出 `terminal_state=ready_to_accept`，但 `report_path=null`，`receipt_path=denylist.json`（仅 `changes/checked/errors`），`dispatch_events=[]`。此探针不是 C-01 红测。

**请督导决策：** 扩权并明确 `worker.py`、`channel_adapter.py`、`process_tree.py` 及接缝测试的属主，或先派前置 repair。前置交付应把 `dispatch_id ↔ run_id`、门禁和提交收据、同轮 `@2` 报告路径及哈希交给终态消费者，并提供可核实进程归属的取消/切组接口。接缝就绪后再按 C-01→C-06 验证；不新增错误码，不新增评审通道调用。

**未做：** 未改生产代码或测试；未生成 C-01～C-06、定向套件、ARCH 验收收据或 `STATUS: done` 报告；未写 Git、仓库账本或禁写文件，也未发起评审。

## R1 复核：授权范围仍不能完成 AC-200/c1

1. **发布端不在写集。** `src/codist/worker.py:222` 是实际终态发布调用，直接构造 `DoneEnvelope` 并将 `report_path` 写成 `None`。`src/codist/worker_receipt.py:215` 序列化的是提交收据，不参与该调用。只在 `worker_receipt.py` 增加函数不会改变实际 worker 的产物；用假 worker 代写非空路径也不能证明生产接缝。
2. **信封键闭集冲突。** `src/codist/worker_notifier.py:28` 的 `DoneEnvelope` 没有 `notes`，并且冷启动对账的 `src/codist/supervisor_reconcile.py:164` 拒绝额外键。真实离线 worker 信封可正常解析；只加 `notes` 就返回 `E_TYPE_MISMATCH`。不能在热路径单独绕过冷启动使用的严格解析器。
3. **事件字段需明确落位。** `src/codist/ledger_shapes.py:205` 的三种 `dispatch.*` 形状都拒绝顶层 `run_id`，不是写序问题。现有 `ended.excerpt.run_id` 只证明终态归属，不能充当已验证的启动绑定。请求批准 `requested`/`started` 的明确存放位置，并保留既有 `requested → started → ended` 门禁；若要求一等字段，请扩权 `ledger_shapes.py`，不改 `ledger_core.py`。

**PROPOSE: repair。** 请扩权 `src/codist/worker.py`、`src/codist/worker_notifier.py`、`src/codist/supervisor_reconcile.py` 及相应合同测试，明确兼容现有六键旧信封的 `notes` 表示，并裁定第 3 条启动绑定字段。随后由督导写事件，worker 只发布真实收据与同轮报告；先复核无事件时拒绝，再完成 c4 的进程树所有权和静默回收/切组测试。c4 本轮未施工，不判为可跳过。

**R1 实跑：** `run/r1-contract-probe.out` 使用临时根、真实 worker 入口和离线假通道；实际输出 `report_path=None`、`dispatch_events=[]`，只对候选字节调用现有校验器，没有在测试里伪造派发事实。使用 Python 3.12.9 `-X utf8` 等价替代找不到解释器的 `py`。`run/01-C-01.out` 至 `run/06-C-06.out` 均为模块缺失；C-01 虽退出 1，但不是要求的 `AssertionError`，不算红测。`run/07-targeted.out` 另有两条既有配置写入失败；`run/08-arch-check.out` 退出 0。

**未完成：** 未改生产代码、测试、Git 或仓库账本；未写 `STATUS: done`，未发起评审。
