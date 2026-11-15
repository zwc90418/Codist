尚未全部修完。W-01/W-07 的 P0、requested 字段归属及 Events 顺序已修；真实 once 验收增强了判据。引用集合未超出 scope，handover 未发现冲突。换 pin 可接受：实比 PRD/ARCH 机器块，需求、验收及架构内容均未改变。

已有输出的 10 条 block 均来自无权写入的评审／影响面记录；本轮两条检查因 `py` 找不到 Python 未能复跑，不能确认当前数量。

- [P1] [T02/D-04 → T03/D-01、D-04、D-05](/F:/codist/drawings/DRW-0020.md:1087) — 施工顺序仍倒置：T02 要让真实 `once` 写 started、接预算，但事件闭集、payload 和预算实现到 T03 才交付，T03 又依赖 T02。T02 的真实派发成功路径无法独立验收。— 将所需基础能力提前，或把成功路径接线及验收一起移到 T03，统一 §5.2、交付物与步骤。

- [P1] [§5.3、T04/C-02](/F:/codist/drawings/DRW-0020.md:1441) — `AC-173/c4` 原判据是“无收据不得提交”，现在仍挂同一 case，却只断言 `check_receipt` 拒绝空值；提交入口完全不调用它也能绿。`expected`、`done_when`、`must_not` 又继续要求提交门成立。— 将接口测试与完整 AC 验收分开；通过既有延期／分工机制安排真实提交入口验收，同步全部合同字段，不得用接口测试宣称该 case 通过。

- [P1] [T06/must_not 与 declarations.contracts](/F:/codist/drawings/DRW-0020.md:1948) — D-02 虽认领新增 Docs，但写权限仍限定“只写自己的收据与教学文档”，2042 行仍规定“不新增断言”。r2 指出的合同冲突尚在。— 明确允许修改契约测试文件、实现 Docs，仅禁止修改前五个任务的既有断言。

- [P2] [T01/D-02](/F:/codist/drawings/DRW-0020.md:821) — 交付物仍要求旧方法名 `test_unknown_type_shape_rejected`、`test_kind_mismatch_shape_rejected`，W-01/W-02 已绑定另外两个方法名。照交付物施工会漏掉 wiring 指定入口。— 与 `negative.cmd` 统一为 `test_worker_type_not_string_rejected`、`test_artifact_kind_not_string_rejected`。

- [P2] [W-11/negative_case](/F:/codist/drawings/DRW-0020.md:609) — §4.4 已区分“合法字符串摘要不一致”与“摘要非字符串”，机器块却仍把“两处事实互斥”绑定 `E_TYPE_MISMATCH`，未同步到形状负例合同。— 明确此处输入为非字符串 `config_digest`；合法字符串不一致继续由 `Receipt.test_c2` 独立断言。

- [P2] [§6 第 1 条](/F:/codist/drawings/DRW-0020.md:228) — 仍保留“登记后 rev2 收紧”，与 §4.4 新口径冲突；r2 的码表债问题只改了一处。— 删除该承诺，统一为登记机制变更另行审批、本图不承诺自动收紧。

VERDICT: changes-requested