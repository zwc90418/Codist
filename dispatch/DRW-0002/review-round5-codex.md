214,478
**能收本轮修正：原 4 条 p1 均已复现修复，未发现新 p1。** 范围为 `f4755b2..507d16e`；全程只读，工作区状态未变。

保留以下非阻断项：

- **p2｜历史遗留，F5 尚未覆盖的输入完整性。** [prd_revision.py:175](/F:/codist/src/codist/prd_revision.py:175) 接受空引用数组，且 scan 未要求 `prd.hash`、块内 `drawing_id` 存在。最小反例：`stale` 夹具仅把 `scope.req_refs` 改成 `[]`，即从失效变成 `pass/0`；把 scope 改成未变化的 `REQ-41/AC-41` 后，分别删除 `prd.hash`、`drawing_id`，也均 `pass/0`。我加载基线实现对照，三例修前、修后结果相同。建议补 scan 所需字段的完整性检查，坏输入退 3；不要把完整性错误留给求交结果偶然暴露。

- **p2｜本轮新增模块超限，测试规模是历史债务继续增长。** [prd_revision.py:218](/F:/codist/src/codist/prd_revision.py:218) 所在文件实测 **455 行**，测试文件 **1130 行**。按你提供的 supervisor/rev15 ratchet 例外，本轮不应强行拆分。明显边界是 `_load_plan` 与 `_closed_milestones`：里程碑输入读取、验证可从 PRD 版本比较中分离；只搬走约 50 行 `_load_plan` 仍不足以稳定降到 400 以下。新增独立模块需同步修改 `architecture.modules`、属主及相应 wiring，由督导处理合同。测试没有默认例外，仍须在 R15-13 拆分或登记完整例外。

- **p3｜历史遗留的 plan 标识格式缺口。** [prd_revision.py:248](/F:/codist/src/codist/prd_revision.py:248) 只检查非空，仍接受前后带空格的 ID。最小反例：`[{"id":"M1","after":[]},{"id":" M2 ","after":[]}]` 可被 `_load_plan` 接受，检查 M1 时可放行；上游里程碑校验要求 `M\d{1,2}`。建议复用该格式规则，拒绝而非静默 trim。重复 `after` 元素也被接受，但只重复显示前置，不造成放行；R2 没规定其必须唯一，不列为阻断。

逐项结论：

1. **F1 通过。** [prd_revision.py:286](/F:/codist/src/codist/prd_revision.py:286)：使用真实已验证账本，内存设定 registry 最大 rev13、最新 PRD rev12，已确认的 `DRW-0002@14` 钉 rev11 **不报错**；改成 rev15 则报 `E_PRD_HASH_MISMATCH`。同 rev 改写在这里不重复报码，`drawing._check_ledger_revision` 单独报 `E_REVISION_REWRITTEN`。账本不可读时不判，符合 F1 明示边界；注册入口会先验证账本，因此这是可接受的职责分界，但 scan 的通过不能充当账本健康证明。

2. **F2 通过。** [prd_revision.py:270](/F:/codist/src/codist/prd_revision.py:270)：裸行 `{"seq":1,"type":"milestone.closed","payload":{"milestone_id":"M1"}}` 令 `early` 退出 **2**，报 `E_MILESTONE_NOT_READY`，消息含“账本未通过验证，无法确认收口”。完整封套、正确哈希的同类型事件也被真实验证器拒绝，因为 `EVENT_TYPES` 未登记它。因此“目前无法构造合法生产事件”成立；**消费者正例仍可用假账本返回值测试**，不能据此认为正例完全无法测试。我已通过该接缝验证“已收口→放行”。

3. **F3 指定范围通过。** [prd_revision.py:238](/F:/codist/src/codist/prd_revision.py:238)：非对象条目、重复 ID、缺失/非数组/含非字符串的 `after`、自引用、未声明引用、空 `milestones`，均报 `E_MILESTONE_UNKNOWN /milestone`、退出 **2**，消息指出条目或键。`after:[]` 合法，允许无前置里程碑，不是漏检。

4. **F4 通过，未发现所列新增误伤。** [ownership.py:772](/F:/codist/src/codist/ownership.py:772)：本任务新模块、新模块测试、`tests/fixtures/` 新文件、无他人属主的 `docs/` 新文件、已由 `writes` 认领的新文件均放行；别人模块内的新文件被拒。目录 `created` 在 `baseline=None` 或空集合时，声明面仍可通过，但逐文件检查仍拒绝别人的模块文件，不能仅靠该目录声明绕过。新增三条测试确实包含两个负例和一个正例。

5. **F5/F6/F7 指定范围通过。** F5 的 8 个反例均退 **3**；额外检查中，缺 `milestone` 报 `E_MILESTONE_UNKNOWN`、退 **2**，其余残留见上。BOOTSTRAP 三条件成立，并验证了其他 drawing ID、含未收口 M2、M1 已收口等分支。四处坏 UTF-8 均退 **3**，消息含“输入不可用”。

6. **F8 三处修正确实落地。** [test_prd_revision.py:432](/F:/codist/tests/test_prd_revision.py:432) 已先写被扫描图；[769 行](/F:/codist/tests/test_prd_revision.py:769) 精确登记当前 rev2 后再登记 rev3；[1037 行](/F:/codist/tests/test_prd_revision.py:1037) 独立断言 `fix:` 行格式及非空内容，不再读取实现码表作为期望。

验证证据需要区分：

- **本轮实跑：44 项只读测试全部通过，0 skip。** 测试发现共 **653 项**、无声明跳过项。
- 两图 `--stage list`、`scan --root .`、`milestones check` 均退出 **0**。
- 两图的 **full 校验及注册门禁函数**均返回零 findings。
- **未原样执行全量 unittest 或正式 full CLI**：前者创建临时文件，后者取写锁并进入落盘路径，违反本轮只读要求。收据记载的 **653 OK / 0 skip** 已核对，但不是本轮独立实跑结果。

能收；p1 清单：无。
