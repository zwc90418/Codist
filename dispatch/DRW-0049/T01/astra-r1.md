## 结论

**rejected**。`ceiling()` 算对了，但真实棘轮门没有执行这个上限：一条只有常设授权的 `ratchet.allocated` 可以放行超过单次授权硬顶的增长。另有里程碑授权串用、无效引用可入账，以及两处可静态确认的旧测试回归。本次只读核查，未运行测试套件，未修改文件。

## 发现

- [P0] `src/codist/arch_ratchet.py:303` — 消费端把事件自报的 `to` 当作最终上限。若生效行限和分配前实测均为 400，常设上限是 600，单次硬顶是 800；但常设授权下写入 `from=400, to=801` 后，实测 801 仍满足这一行的放行条件。`src/codist/arch_headroom.py:48` 的公式没有进入这条路径。应在分配时绑定**分配前实测值**、生效行限及单次授权依据，让回放只认可按同一公式核准的额度；补上 600/601、800/801 的写账到消费用例。
- [P0] `src/codist/arch_ratchet.py:169` — 只比较 `scope.kind`，不比较 `scope.milestone`。例如 `ledger/current.jsonl:1403` 的授权明确限于 `M10A`，但引用它、显式标为 `M10B` 的分配同样能过。应在有效性判定中核对授权范围；分配省略里程碑时，从可信上下文确定归属，不能把省略解释为不限范围。
- [P1] `src/codist/ledger_store.py:327` — 追加分配时不读前序账本，只验证 `grant_seq` 是正整数；`tests/test_m10_ratchet_engine.py:124` 甚至依赖不存在的序号能成功写入。这不满足 `drawings/DRW-0049.md:13` 的先前授权引用契约。坏分配虽不能放绿，却会在 `src/codist/arch_ratchet.py:195` 截断查找，使同文件更早、仍有效的额度也变红。应在追加锁内核验引用，拒绝坏事件入账；保留消费端复核。
- [P1] `tests/test_arch_schema_versions.py:149`、`tests/test_ledger_core_closure.py:159` — 前者固定要求 44 类，当前闭集为 45 类；后者从当前集合扣除已知新增类型，却未扣除 `ratchet.allocated`，结果不再等于历史集合。`tests/test_event_payload_shapes.py:219` 的 `GOOD` 正例无法修复这两条断言。应按 repair 流程补两处测试写集，显式登记这一次增量，保留原有防静默增删的断言。

## 复核过的点

1. **事件契约：形状与写权通过；引用完整性未覆盖。** `src/codist/ledger_shapes.py:284` 声明四必填、一可选；`src/codist/ledger_shapes.py:361` 精确匹配类型，`:475` 拒缺键和未知键，`:512` 检查路径及取值，`:521` 拒相等或倒序。`src/codist/ledger_core.py:152` 仅授予 supervisor 写权，`src/codist/ledger_store.py:320` 拒绝越权并调用审计，`:406` 明示为尽力留痕；回读也在 `src/codist/ledger_core.py:967` 拒绝伪造角色。正整数引用不等于真实授权，见第三条发现。
2. **额度算术：纯函数通过；生产约束未覆盖。** `src/codist/arch_headroom.py:48` 按 `max(current, limit)` 加 `limit//2` 或至多加 `limit`；`src/codist/arch_ratchet.py:338` 确实用源码 `splitlines()` 实测。缺的是把**分配前**实测接到核准路径。`src/codist/arch_headroom.py:70` 的 `grandfathered()` 只返回历史锚集合，不授予增长权；`tests/test_m10_ratchet_engine.py:218` 也断言豁免下界后，未经分配的增长仍红。
3. **棘轮消费：时效与区间通过；防超授未覆盖。** `src/codist/arch_ratchet.py:326` 默认读取核验流水，`:187` 核对先前引用及时间，`:152` 拒到期和撤销，`:303` 同时要求 `from ≤ 锚点 < 实测 ≤ to`。因此把下一笔 `from` 抬到锚点以上，不能掩盖前段增长；但最新一笔若仍从锚点开始、虚增 `to`，就能把原先超额的状态转绿。`tests/test_m10_ratchet_engine.py:159` 证明的是新额度失效后不复活旧额度，不是防止这种超授。
4. **复用：通过。** `src/codist/arch_headroom.py:86` 只委派给 `_allocation_for`；`src/codist/arch_ratchet.py:191` 调用 `allocation_valid`，没有另抄到期或撤销规则。缺失的授权范围检查应补在同一权威判定中。
5. **测试证据：指定四类反例通过静态复核；真实额度上限未覆盖。** 12 例中只替换时钟，使用真实 `GrantCli`、`Ledger` 和 `check_repository`（`tests/test_m10_ratchet_engine.py:28`、`:53`）。超 `to`、越权留痕、畸形 payload、到期及撤销变红分别有断言（`:77`、`:84`、`:98`、`:148`）。但 50%/100% 只直接调用数学函数（`:174`），且历史文件的 `current=979` 是测试传入的常量（`:190`），不能证明真实分配受限。
6. **回归：历史形状兼容通过；旧闭集断言未覆盖。** `src/codist/ledger_shapes.py:282` 仍把旧 `grant.recorded.scope` 定义为可选，`:512` 的新分支只处理新事件，未要求历史记录补字段。新增正例与 `tests/test_event_payload_shapes.py:313` 的集合断言相配，但另外两条旧断言必然不成立，见第四条发现。
7. **自证：本图实际三笔引用通过；通用防越额未覆盖。** 只读复核了账本截至序号 1406 的 `seq`、`prev_hash` 和内容哈希。`ledger/current.jsonl:1403` 是带 `M10A` 范围的先前常设授权；`ledger/current.jsonl:1404`、`:1405`、`:1406` 均引用 1403，分别为 `400→405`、`979→994`、`540→552`。未发现这三笔跳过 `grant_seq` 或依赖本图专用白名单。**三笔实账合规，不代表引擎能拒绝下一笔超额分配。**