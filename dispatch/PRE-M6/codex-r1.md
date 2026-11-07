P0=0 P1=2 P2=3

结论：**需修**。两个 P1 均在 W1：无效影响记录可借回滚通道放行；通道③的版本参照固定在自举对。

本轮未改文件、未写 Git、未运行 closure/discover。`py -3` 不可用，实际使用现有 Python 3.12.9，开启 `-B` 和 `PYTHONDONTWRITEBYTECODE=1`。亲自运行的 30 项只读定向测试全部通过；以下明确区分实跑、内存探针和外部收据。

[P1] 判据1：通道②绕过了影响记录完整性校验，错误降为 major 后仍全部放行。
依据：`arch_impact.py:987` 仅凭 `verify_revert()` 成功开放②；`arch_impact.py:1071` 随即解除四个点。只读内存探针保留真实校验逻辑，仅替换存储读取，结果：

```text
正确记录：level=minor，problems=[]，②=True，四点均放行
错误 diff_sha256：level=major，E_IMPACT_EVIDENCE，②=True，四点仍放行
空 decided_by：level=major，E_IMPACT_SHAPE，②=True，四点仍放行
```

处置：②必须同时要求整条影响记录有效；补“回滚内容正确但证据/形状错误”的四点拒绝测试。**阻塞交付。**

[P1] 判据2：通道③只相对 `(19,4)` 判断，当前版本之后的单边升版无法正常解除。
依据：`arch_impact.py:1023` 默认使用 `BOOTSTRAP_PAIR`；`arch_impact.py:997` 用两侧是否超过该参照的异或判断③。内存探针以当前 `(22,8)` 单独升 ARCH 至 9，并提供有效 minor 状态：

```text
默认参照：①=True，③=False
显式 held=(22,8)：①=False，③=True
check_hold(milestone_close, M6)：E_IMPACT_HOLD
```

`channel_states` 可传 `held`，`check_hold` 无对应入口，因此共享函数仍不能保证相同参照下的结果一致。
处置：统一推导实际被解除的版本对，让查询与阻塞判定使用同一参照；补非自举版本的单边升版/回滚测试。**阻塞交付。**

[P2] 判据3：W1 主场景没有经过要求的 closure CLI 入口。
依据：`test_milestone_hold.py:104` 调用了 `milestones.main()`，但第109行调用的是 `closure.confirm()`。
处置：改为 `closure.main(["confirm", "--milestone", "M1", "--root", ...])`，保留退出码和 stderr 首行断言。**阻塞该项明确验收。**

[P2] 判据4：W4 校验的是去除空白后的值，原始确认值不匹配正则也能通过。
依据：`claims.py:22` 先 `.strip()`。只读探针结果：

```text
" operator@2026-11-07:choose-A"：原始 fullmatch=False，CLI exit=0
"operator@id:why\n"：原始 fullmatch=False，CLI exit=0
```

回显也变成处理后的值。
处置：直接校验原始字符串并原样回显，补前导空白和尾随换行反例。**阻塞指定正则的严格验收。**

[P2] 判据5：W2 过期分支没有满足任务字面要求的“首行计数”。
依据：`portability.py:348` 先打印 finding，再打印计数。过期且路径干净的内存探针退出 2，首行为：

```text
E_PORT_EXEMPTION_EXPIRED docs/PORTABILITY-EXEMPTIONS.json:1 ...
清理 0 处，冻结 0 处
```

处置：若按本轮明确的首行要求验收，应先输出计数，并增加过期出口的首行断言。**阻塞该条字面验收；现有 EP-04 成功出口契约没有被改松。**

[无 P0/P1/P2] 判据6：基线、路径范围和保护对象符合要求。
依据：HEAD=`f9343a05ef436c9403829147cf374907e452b36c`；`git status --porcelain` 所列改动均在允许范围；`git diff --exit-code -- prd arch drawings ledger reviews reqdiscuss` 退出 0；账本 189 行。claims SHA256 精确匹配：

```text
875a35f4569fa0e6b762758e4111e0c92cbe62457e6e6a873f71cba22214b457
```

[无 P0/P1/P2] 判据7：W1 基础分流正确，主场景没有清空 affected。
依据：`arch_impact.py:1082` 的 minor 确认直接放行，close 仍检查 `affected.milestones`；major 基础阻塞保留。`evaluate_state → _channel_table/_point_hold` 确实被查询与检查共用，但存在判据1、2的缺陷。
`test_milestone_hold.py:29` 保留 `["M1"]`；四条通道各有正反例。①仅解除确认，②③的放行分支覆盖四点，④仍限定授权 scope。

[无 P0/P1/P2] 判据8：W1 回放关键结果与新增收据一致。
依据：`w1_replay.py:72` 和第78行确实调用两个 CLI 入口；`commands.log:13` 记录 confirm=0、close=2、首行 `E_IMPACT_HOLD`、脚本退出 0。**这是外部收据核对，本轮没有运行回放。**

[无 P0/P1/P2] 判据9：W2 的过期处理、坏表分类和码表登记正确。
依据：`portability.py:96` 分开返回 active/expired，仅 active 应用豁免；退出码包含 expired。内存探针验证：

- 过期＋真实命中：退出 2，两种 finding 同时出现。
- 过期但无命中：仍退出 2。
- 过期和有效豁免混合：清理 1、冻结 1。
- 非法 JSON/schema/path/reason/日期格式/不存在日期/重复路径：均退出 3。

`test_portability.py:140` 起保留相应主要场景；日期格式与不存在日期另由本轮探针验证。新码同时登记于 `drawing_codes.py:598` 和 `DRAWING-CODES.md:364`，含 fix；码表测试通过。
真实 `-m codist.portability check --all` **退出 0，首行“清理 0 处，冻结 72 处”**；EP-04 首行断言未改。

[无 P0/P1/P2] 判据10：W3 迁回准确，棘轮没有变松。
依据：实算基线和 inventory 均为 **332**，排序后逐条相等；旧 324 项完全不变；新增八项的 `claimed_by` 与派工文逐项一致，均为 `due=M5/kind=cli/owner=supervisor`，日期为 `2026-11-07`。摘要与测试常量一致：

```text
f9471175307a67c3e0d796863ae151664ee3bafb68a44d1e52d7fe4e6ac969e4
```

`checklist.py:322` 只读取文件，派生常量和函数已删除；第549行完整命令短语绑定保留。
`test_capability_claim_binding.py:49` 对真实 inventory 用 mock 增加三个探针，逐条断言 `E_DELIVERABLE_NO_REQ`，没有缩小清单。相关认领、冻结摘要和仓库棘轮测试实跑通过。PRD check 退出 0，仍为 **10 warn**。

[无 P0/P1/P2] 判据11：除空白规范化问题外，W4 拒绝顺序和主要测试保留。
依据：`claims.py:64` 在 rebuild/save 前校验；内存探针确认空串、纯空白、缺决定号、缺理由、理由前空格均退出 2，stderr 首行为 `E_CONFIRM_REQUIRED:`。
`test_claims_init_reset_gate.py:82` 起保留无确认拒绝、坏格式拒绝、拒绝后字节不变、有效重建及 stdout 回显断言。写入重建测试本轮只审代码及外部收据，未亲自执行。

[无 P0/P1/P2] 判据12：三处状态漂移调整有事实依据，未发现放松断言。
依据：`test_next_stage.py:209` 的合成任务依赖与真实 DRW-0015 八项逐条相等；两个指定测试实跑通过，真实阶段确为 drawing/M6。
`test_contract_e2e.py:152` 选择当前已冻结 M5；实查旧“前置未收口”候选为空。负例仍严格要求退出 2、`E_MILESTONE_NOT_READY` 和里程碑名。`drawing.py:900` 仅补诊断对象，没有改变门禁。diff 未新增 skip、宽松开关或删除棘轮断言。

结论：**需修；优先修复两个 W1 P1，再补齐三项 P2 对应验收。**
