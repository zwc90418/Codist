**P0=0，P1=0，P2=3，P3=1。** 未发现本轮把授权判定改成 fail-open；但图纸诊断码透传、关键入口回归保护仍有缺口，工具生成记录的过程证据尚不完整。

本次仅静态阅读和数据比对，未运行测试、修改文件或提交。下述“回退后变红”均为代码推断。

1. **P2 建议修：图纸端丢失授权错误分类。**  
   文件：[drawing_arch_pin.py:535](/F:/codist/src/codist/drawing_arch_pin.py:535)  
   `check_hold` 新增返回的 `E_IMPACT_GRANT_EXPIRED`、`E_IMPACT_GRANT_SHAPE`，在此全部被改写成 `E_IMPACT_HOLD`，路径也统一覆盖。仍会阻断，但机器消费者无法区分过期、坏形状和缺时钟。  
   **修法：**保留授权 findings 的原始 code/path，仅对主 hold 做图纸路径映射。  
   **回归保护：无。** 图纸测试只检查 `E_IMPACT_HOLD` 是否出现，应补过期、坏形状及缺时钟的诊断码断言。

2. **P2 建议修：真实 CLI 和默认时钟接线覆盖不完整。**  
   文件：[test_arch_unblock.py:219](/F:/codist/tests/test_arch_unblock.py:219)、[test_arch_unblock.py:304](/F:/codist/tests/test_arch_unblock.py:304)  
   closure 正向测试只调用 `check --now`；图纸正向测试直接调用 `check_file(stage="list")`。因此单独撤掉 `closure confirm`、`drawing.main → check_file`、图纸 full 分支的 `now`，或者撤掉各 CLI 的默认系统时钟，这些新增测试不能可靠发现。impact 也只新增了非法参数测试。  
   **修法：**用临时仓库覆盖 confirm、drawing CLI 的 list/full，以及 impact status/check；固定 `now_iso`，验证省略 `--now` 时取钟一次、显式传入时不取系统时钟。  
   **回归保护：部分有，以上分支没有。**

3. **P2 建议修：本次记录加宽没有直接回归保护。**  
   文件：[PRD-0001.rev30__ARCH-0001.rev16.r2.json:2](/F:/codist/arch/impacts/PRD-0001.rev30__ARCH-0001.rev16.r2.json:2)  
   新增八条测试均不读取此记录。已有 `test_impact_affected_lower_bound.py` 检查的是独立夹具，删掉 r2 或把它恢复为旧 affected，不会使这些测试变红。  
   **修法：**增加绑定该版本对的只读断言，验证 r2 存在、四个集合等于“r1 ∪ PRD 候选集”、revision=2、level=minor，并校验 evidence。  
   **回归保护：通用下限规则有，本次数据修复没有。**

4. **P3 记录：无法证明记录确由工具重写。**  
   文件：[影响记录:50](/F:/codist/arch/impacts/PRD-0001.rev30__ARCH-0001.rev16.r2.json:50)、[impact.py:580](/F:/codist/src/codist/impact.py:580)  
   G1 目录目前只有 prompt 和评审题目，缺少生成命令及退出码收据。工具将调用方的 `--level` 原样传给 `make_record`，并非自动计算等级，因此不能仅凭 JSON 的 `minor` 证明“工具算出并保持 minor”。  
   **下一步：**补实际 `record --write` 命令、输出与退出码，以及 evidence 复核结果；不能用事后推测代替执行记录。  
   **回归保护：过程来源无法由现有测试证明。**

对四个评审问题的逐条回答：

**① fail-closed 保留。** [active_grants:931](/F:/codist/src/codist/arch_impact.py:931) 的具体判据是：

- 过期：`expires_at <= now`，不加入 active，返回 `E_IMPACT_GRANT_EXPIRED`。
- 坏形状：`validate_grant` 有 findings 就跳过；新增测试以空 `capability_ref` 覆盖。
- 无 grants 目录：返回空授权集合，原有影响面 hold 继续生效。
- 存在授权但 `now=None`：返回空授权集合及 `E_IMPACT_GRANT_SHAPE`。

前三种由新增 closure/domain 测试覆盖；缺时钟由既有 `test_grant_needs_a_clock_and_is_unusable_without_one` 覆盖。`point_verdict` 本轮只在已经 hold 时追加诊断，没有增加放行分支。

**② 未发现第二套授权判定时间源。** 系统取钟集中在 `now_iso()`，本轮相关调用均位于 CLI `main`；domain 判定链只消费传入的 `now`。虽然 helper 放在 `arch_impact.py`，未发现 domain 判定函数调用它。`None` 的 fail-closed 语义保留；非法 CLI `--now` 返回 3。

**③ affected 确认只加宽。** 按 PRD rev29→30 的变化及图纸 scope 比对：

| 集合 | r1→r2 数量 | 结果 |
|---|---:|---|
| components | 9→10 | 新增 `ledger` |
| modules | 7→21 | 新增候选集中的 14 个模块 |
| drawings | 0→2 | 新增 DRW-0016、DRW-0018 |
| milestones | 2→2 | 保留 M5C、M6 |

四项均等于旧集合与候选集的并集，无缩项或额外项。revision=2，at 带时区且为本轮日期，decided_by 保持 supervisor，capability_ref 与 r1 完全一致，rationale 符合要求。level 仍为 minor；ARCH 快照确实只有七个模块新增，无模块删除、换层或组件 ID 增删。evidence 与 r1 完全一致，但“由工具重新生成”的过程仍受问题 4 限制。

**④ 关键回退的测试反应如下：**

| 回退点 | 静态判断 |
|---|---|
| closure check 链路漏传 now | `test_unexpired_grant_removes_the_close_hold` 会红 |
| 删除 closure check 的 hold 汇报 | 过期、坏形状、无目录三条测试会红 |
| 删除授权诊断追加 | 过期、坏形状两条测试会红 |
| drawing 的 list domain 链漏传 now | `test_grant_removes_the_drawing_hold_until_it_expires` 会红 |
| confirm、drawing CLI/full、默认取钟 | 缺可靠保护，见问题 2 |
| 删除或缩回本次 r2 记录 | 新增测试不会红，见问题 3 |