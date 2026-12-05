CONCLUSION: fail
FINDINGS: 3

severity | id | path:line | 证据 | 为什么 | 怎么修
---|---|---|---|---|---
P1 | R17-08 | [drawings/DRW-0003.md:532](/F:/codist/drawings/DRW-0003.md:532) | W-11 仍声明 `closure#main → prd_revision#closed_milestones`；实际 `closure.py:822` 调用自身 `_closed_event(_events(root), milestone)`，未调用该消费者。 | 删除 W-15 后仍有假边；`tests.test_prd_revision` 不能证明 closure 经过这条边。 | 按实际事件消费入口重画 W-11，同步正负例及 `resolution_by`；保留 T06 消费者的独立验收。
P1 | R17-09 | [drawings/DRW-0003.md:562](/F:/codist/drawings/DRW-0003.md:562) | W-13 声明 `closure#main → declarations#check`；真实挂载在 `drawing.py:78`。负例 `test_declaration_model.py:98` 验证图纸声明闭集。 | closure 正例与注册门负例不属于所声明的调用链；证据复跑可能执行相关测试，也不能证明业务调用边成立。 | 将声明闭集门接到真实 drawing 注册入口，配套注册路径正负例，并重算 `resolution_by`。
P2 | R17-07 | [drawings/DRW-0003.md:1670](/F:/codist/drawings/DRW-0003.md:1670) | C-03 声称 HEAD 不一致均由 `E_SEGMENT_TAMPERED` 拒绝；但 `test_ledger_recover.py:113` 对错误 HEAD 哈希断言成功恢复，`:196` 才对序号越界断言拒绝。D-03 仍单独声称 e2e 文件覆盖缺段和 HEAD。 | 新命令已补足相关测试，但验收文案混淆可恢复缓存异常与链完整性拒绝，交付物归属也未完全对齐。 | 将拒绝情形明确为篡改、缺段、HEAD 序号越界；另列哈希不匹配的恢复行为。D-03 限定真实覆盖，缺段及 HEAD 场景归 D-04。

NOTES:

- 五种拒绝均检查真实 CLI 输出中的 `fix`；冻结调用 `drawing.main`，默认为 `full`。重复 confirm 保留幂等成功。
- W-09、EP-04、C-08 已统一为 `full`；冻结负例保留无新产物、无新事件断言。W-15 的删除合理。
- 确认 **26 步、24 交付物、13 wiring**；所核字段、run 引用完整。对照留存版本，未删除既有交付物、断言 ID、步骤或 scope。
- R17-05 全量复跑可在评审记录落地后执行，本轮不因此阻断。
- 未运行测试或使用 Git。误带的一次临时文件写入被沙箱拒绝，已确认文件不存在；没有文件改动。