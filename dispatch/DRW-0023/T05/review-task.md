# DRW-0023 rev4 / T05 独立自评审

只读审阅，不写工作区、不运行测试套件、不写 Git。代码范围：src/codist/ledger_view.py、src/codist/ledger.py、tests/test_ledger_view.py；可只读查其依赖与原合同。不要依据 git diff 漏掉新文件，不读无关派工或用户配置。输出单个 JSON 对象，不要代码围栏：{"verdict":"pass|fail","findings":[{"severity":"P0|P1|P2","path":"...","line":1,"rule":"...","issue":"...","fix":"..."}],"summary":"..."}。有 P0/P1/P2 即 fail；没有时 findings 为空。

依据 drawings/DRW-0023.md 的 T05 机器块、prd/PRD-0001.md 的 REQ-164 / AC-190、dispatch/DRW-0023/T05/prompt.md 最后的督导裁定。C-04 本任务只验提供方，生产 prompt 接线由 T07 验收；REQ-165 的恢复判定归 T06，本任务审视只读投影如何消费该提示，不重写恢复状态机。L3/L4 留 M9。重点核对正确性、生命周期（尤其已关闭、恢复、过期项）、现有 producer/consumer 契约、只读/确定性、R1–R22 相关纪律、真实 CLI 的两层证据及 0 字节空 L2。按实际代码独立判断，不仅复述测试。

已跑离线证据在同目录 C-01.out 至 C-04.out、ledger-view-tests.out、cli-help.out、arch-after.out。C-01 是创建测试与实现前真失败（图纸允许 ImportError），C-02/03/04 逐条从临时账本验证。架构检查应仅新增 ledger_view 的 W_ARCH_PLANNED_MATERIALIZED；之前存在的 ratchet 批准与预算告警不在本任务范围。

## r2 复审

请读同目录 review-r1.json 并逐条复核：三种撤销引用（真实 record_grant）；同图多修订收口及授权重开；完成→评审及解阻原状态；解阻后无新尝试也回收失败摘要；通过评审不提前撤销豁免；用真实 requested_payload 生成小写图号；CLI 显式注入当前自审轮次；C-04 真实非法 tier 的 W-06 带码拒绝；受管债务表单次读取及 validate_p2 严格检查。新增回归测试在 LedgerView 类中，账本与配置均为离线临时夹具。

## r3 复审

请同时复核 review-r2.json：真实 ARCH pin 形状及其授权和豁免；复用授权作用域判定过滤图号与里程碑不匹配；晚到且显式属于旧 rev 的任务转移与评审不得影响当前任务；AC 授权依任务 traces 和已注册 PRD rev 匹配、到期滚出。另有完成事件回收旧失败摘要的回归。当前证据仍以各 out 文件和本轮复审落盘为准。

## r4 复审

请逐条复核 review-r3.json：旧图纸封套晚到不能改变新修订任务；裸任务号授权/豁免绑定登记当时激活图纸而非读取时的同名任务；计划授权和评审制品按可核计划确认事件及 PRD/ARCH pin 版本匹配；并发派发按启动次序配对收尾、迟到的旧失败不复活。新增离线回归对应这四条发现。
