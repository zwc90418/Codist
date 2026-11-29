**作者侧图纸与回执：`fail`。** 不含外部账本，按根因计：**P0=0、P1=2、P2=1、P3=0**。两项 P1 分别是负例仍断言错误的返回层，以及查询入口缺少可验证的 SQL 输入通道。  
**整轮注册放行态：`blocked`，不可放行。** 加上外部账本后为 **P0=1、P1=2、P2=1、P3=0**。图纸仍未签 `confirmation`、未注册；仅修复账本不足以放行。

**四项 P1 复审**

| r1 项 | 结论 | 独立核验结果 |
|---|---|---|
| P1-1 写操作隔离根 | **闭环** | `EP-04`、`EP-05` 的 `invoke` 与 `C-07-10`、`C-07-11` 的命令逐字相同，分别指向空段夹具和干净账本夹具。T05 声明创建空段，T06 声明创建干净段及匹配的 HEAD。两条写命令均不再使用默认根 `.`。本次未执行轮转或恢复。 |
| P1-2 开发红灯冒充产品负例 | **闭环** | 全量复算 `W-01`–`W-25`：25 条不同命令，**0 条 `.probe`、0 条 unittest 预期退出 1**。21 条负例断言测试预期退出 0；4 条直接 CLI 拒绝命令分别预期退出 2、3、2、3。形式问题已修正，错误码语义另见下一项。 |
| P1-3 负例语义、错误码与夹具 | **部分闭环，保留 P1** | `W-07` 的链尾 HEAD 失配与 `W-11` 的链外序号现已对码；三组 `tests/fixtures/` 路径均有 T05/T06/T07 创建声明。`W-14` 也不再用不带写请求的裸 `query` 充当负例。但 `W-22` 等仍把底层诊断、上层错误码或测试期望混为一谈。 |
| P1-4 REQ-08 归属与六入口绑定 | **归属和编号闭环，入口证据仍有 P1** | T07 的 `D-02`、`C-07-04` 明确交付 `ledger#query_fold`；T08 的 `X-01`–`X-08` 分别绑定 `C-08-02`–`C-08-09`，前两项对应 AC-08 两个 case，后六项逐一对应六入口。剩余问题不在绑定数量，而在 EP-06 的绑定能否证明请求经过 CLI。 |

**仍须修正的三项**

1. **P1｜按被测函数的真实返回层重写负例。** 最明确的反证是 `drawings/DRW-0001.md:640`：对缺必填键的同一输入，只读调用 `ledger_shapes.violations` 得到**问题列表**，调用 `ledger_core.payload_report` 得到 **`E_LEDGER_SCHEMA`**，并非 W-22 声称的 `E_SEGMENT_TAMPERED`。中间的 `validate_payload` 才把问题转换为带码异常，且有事件类型例外。见 `tool/src/codist/ledger_shapes.py:366`、`tool/src/codist/ledger_core.py:305`、`tool/src/codist/ledger_core.py:925`。同类反例还有：
   - `W-12`：在内存中加入第二个 payload 时钟并重算合法封套哈希后，`envelope_report` **接受**该事件；不能用该函数证明时钟拒绝。`W-13` 的 4 KiB 检查也在 `envelope_report`，不是所标的 `payload_report`。见 `drawings/DRW-0001.md:490`、`drawings/DRW-0001.md:505`、`tool/src/codist/ledger_core.py:900`。
   - `W-18`、`W-19` 直接调用冻结函数分别得到 `CasConflict`、`PermissionError`，均无所声明的产品码；`W-25` 中未知事件的 `allowed_roles` 返回空集，未知码的 `spec` 抛 `KeyError`，不是 `E_LEDGER_SCHEMA`。若设计要求外层映射，就应点名该层，并通过它测试，而不是在测试中自行翻译。见 `tool/src/codist/arch_cas.py:14`、`tool/src/codist/ledger_core.py:969`、`tool/src/codist/ledger_codes.py:14`。
2. **P1｜EP-06 尚不能证明 SQL 请求从产品入口到达拒写守卫。** `drawings/DRW-0001.md:302` 只声明 `query [--task ID] [--root PATH]`；`drawings/DRW-0001.md:520` 的 W-14 则明确**直接调用** `query_fold`。冻结 CLI 的只读核验中，提交 `query --sql …` 得到退出 **3 / `E_USAGE`**，没有进入 SQL 拒写逻辑。T08 的红转绿又只描述补测试和夹具（`drawings/DRW-0001.md:2208`），所以即使内部函数正确，CLI 完全未接线也不能由这些证据排除。应在图纸中明确 SQL/格式的公开输入通道，让同一入口接受合法只读查询，并对实际写请求给出产品拒绝码及零副作用断言。
3. **P2｜worker 报告对负例证据仍有一处概括过度。** `F:\codist\dispatch\RUN12\worker-report.md:32` 已正确说明“实际运行时返回码留待实跑”，但同时把其余负例概括成临时目录内断言错误码、退出码和零副作用的 unittest。`W-06` 实为**无夹具的直接 CLI 参数校验**；我只读核验得到退出 **3 / `E_FIELD_OUT_OF_RANGE`**。而 `W-17` 本就要求拒绝留痕，不能笼统写成零副作用。应分开报告“4 条 CLI、21 条测试声明”，并逐项区别“目标事件未写入”和“允许留下拒绝证据”。

**四项 P2、两项 P3 的原问题**

- **P2-1 已闭环（图纸合同层）。** T02 写明 operator 扩权须有 `capability_ref`；T05 写明只支持本地文件系统、不支持网络盘；T07/T08 写明 **8 MiB 或全量查询超过 200 ms** 才考虑只读索引，且先分片再快照。不是实现已实跑的结论。
- **P2-2 已闭环（报告侧）。** `F:\codist\dispatch\RUN12\worker-report.md:37` 已区分 `e2e.covers` 与 `E_WIRING_UNWALKED`，正确说明是创建者或其 `depends_on` 下游走通 `invoke`；写入口也已有隔离根实例。
- **P2-3 已闭环（披露侧），独立干跑仍欠。** `dispatch/DRW-0001/dry-run.md:3` 明示是作者自核，哈希和带时区时间均已绑定；`reviews/DRW-0001.rev1.placeholder.json:9` 只是评审债务。`check_relations = []` 不证明执行者独立，首次注册前仍须取得真正的独立干跑记录。
- **P2-4 已闭环（回执侧）。** `F:\codist\dispatch\RUN12\receipt.md:51` 已区分作者操作说明和独立写入历史审计；恢复建议也不再指定删除第 5 条，而是要求从可信输入恢复配套段与 HEAD。
- **P3-1、P3-2 均已闭环。** 回执已区分 r1 已留存与 r2 待回填；worker 报告已改为“首轮错误码及计数一致”，不再声称原始文本与聚合 JSON 逐字相同。

**证据对账。** 现稿内容哈希复算为 `130b956f98165685fd7ec72cd57e487456e35d94a683aa5647517d0dc3cee7bb`，与 placeholder、自核记录、报告、回执一致。复算得到 **8 任务、55 步、11 交付物、10 REQ、13 AC、26 个原命令及预期退出码匹配**。独立复跑所列纯检查得到 **0 block、3 条 `W_E2E_COVERS_DECLARED`**（EP-04/05/06）；不可达 AC、关系检查、placeholder 检查均为空。**这些数字一致，但不能证明上述接线语义正确，也不是 26 个 case 的实跑结果。**

阶段：M1 图纸 r2 只读复审完成；作者侧 `fail`，整轮 `blocked`。  
最后一条正式命令：`ledger verify --full`，退出码 `2`。`run/gates.log:1` 共两次调用、两次退出 `2`；两份原始输出相同，`run/first-round.json:2` 只计首次图纸调用的 1 条 `E_SEGMENT_TAMPERED`，图纸 `full` 尝试 **0 次**。  
下一步：作者修正两项接线问题及报告；督导另行恢复可信账本段与 HEAD。现件为 3,621 字节、4 行，首行有 BOM，第 2、3 行仍不能解析，HEAD 指向 `last_seq: 5`。恢复后先补独立干跑，再复跑正式门禁；本次未写账本、未签名、未注册。