P0: 0  P1: 0  P2: 5  P3: 2

P0、P1：无。

- [P2] [drawings/DRW-0019.md:634](F:/codist/drawings/DRW-0019.md:634) — **负例使用了闭集码名，但语义不对应。** W-12 把命令漂移绑到 `E_TRACE_UNKNOWN`，码表定义却是未知 REQ/AC 引用；W-02 把未清 P2 绑到债务记录形状错误；W-03/W-08 把提示词、规则版本漂移绑到图纸签名过期。`gates.log:23` 的换码理由不足以证明真实返回。— 按领域错误合同绑定真实拒绝码；缺码走正式登记，并要求负例断言具体返回码，不能仅选一个闭集成员。

- [P2] [drawings/DRW-0019.md:596](F:/codist/drawings/DRW-0019.md:596) — **AC-42 的过期拒绝反例被换成 BOM 拒绝。** T03/C-06～C-08 只要求一致输入、正常报告通过；BOM 反例不能排除“所有无 BOM 报告都放行”的错误实现。正文第 100 行已明确这次替换。— 保留 BOM 检查，同时补“合法编码、内容过期”的拒绝步骤及真实错误码。

- [P2] [drawings/DRW-0019.md:1680](F:/codist/drawings/DRW-0019.md:1680) — **人工记录交付合同不可执行。** T03/D-10 要创建 `dispatch/M6/manual.jsonl`，但 `declarations.created` 没有该路径，且 `forbidden` 第 718 行禁止整个 `dispatch/**`。正文和干跑记录却称已声明创建。— 补精确创建范围并解决禁写冲突；同时统一图纸的 `status=open` 与收据的 `status=unverified`。

- [P2] [drawings/DRW-0019.md:1434](F:/codist/drawings/DRW-0019.md:1434) — **AC-47 有检查步骤，却没有五片 skill 与路由的交付责任。** T03 只列 doctor、测试和夹具，没有六份真实技能文件的交付物、修改范围或上游生产者引用。夹具齐全不能证明实际技能齐全。— 明确六份文件的生产者和路径；若消费已有制品，绑定来源并要求检查实际文件。

- [P2] [drawings/DRW-0019.md:898](F:/codist/drawings/DRW-0019.md:898) — **收口判定与 DRW-0016 的接缝未定义。** 本图新增 `review_debt#closure_gate`；DRW-0016:3674、3713 则要求真实收口入口消费 `review_checks#gates`。两图没有说明委托关系、共享债务输入或接缝验证，可能各自测试通过而真实收口不消费本图判定。— 明确唯一判定归属及调用链，补真实收口入口消费该判定的证据合同。

- [P3] [drawings/DRW-0019.md:67](F:/codist/drawings/DRW-0019.md:67) — **“case 命令逐字来自 PRD”不符合机器块。** 八条命令中仅 AC-27/c1、AC-28/c1 原样出现在 red；green 全部使用类级命令。类级运行本身不代表漏测，但不能称逐字一致。— 修正文案并明确逐方法收集证据，或增加八条原样 green 命令。

- [P3] [drawings/DRW-0019.md:1346](F:/codist/drawings/DRW-0019.md:1346) — **两条 green 的入口引用未随门禁修复更新。** T03/C-04 执行 `RuleCheck` 却写 EP-09，应为 EP-14；C-10 第 1418 行执行 `ReportShape` 却写 EP-11，应为 EP-15。— 同步修改生成源和图纸对应字段。

四个问题逐条结论：

1. **12 条均有任务及步骤认领，但完整实现面仍有上述缺口。** T01 覆盖 AC-22/26/73；T02 覆盖 AC-27/28；T03 覆盖其余七条。八个 case 全部点名：T02/C-02 点名五个，C-04 两个，C-05 一个。命令不全逐字一致，见 P3。**未发现把尚未实现的 green 声称为已通过**，图纸第 109 行及收据第 65 行明确保留未验证状态。

2. **10 个 red 的形式及调用边：无问题。** 均为 `-m unittest`、退出码 1，并点名 `AssertionError`、测试方法及对应入口。负例码名属于闭集，但部分语义错配，不能据此认定真实返回，见 P2。

3. **当前制品未发现删 AC/case、manual 改 machine、拒绝改 warning。** 四条 manual 仍保留 `expected.kind=manual`。不过，过期负例换成 BOM 确实削弱了该判据的证明，见 P2；所读记录不足以还原全部历史步骤变化。

4. **三任务的总体分工合理，细节未闭合。** `findings → review_debt`、`rules → doctor` 的薄 CLI 归属写法成立；`review_channel` 的 `argue_event` 与 `probe/backoff/reuse` 符号边界明确。缺口在技能实体交付、人工记录写入范围及收口判定接缝。AC-40/43/46/47 的人工半均明确未验证，**冒充人工通过：无**。

已核对 `block.json` 与图纸机器块除 `confirmation` 外一致。全程只读，未运行测试、case 或修改文件。