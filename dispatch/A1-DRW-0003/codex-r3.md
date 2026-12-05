CONCLUSION: fail
FINDINGS: 4

| severity | id | path:line | 证据 | 为什么 | 怎么修 |
|---|---|---|---|---|---|
| P1 | R17-02 | [DRW-0003.md:1057](/F:/codist/drawings/DRW-0003.md:1057) | 六例确实执行真实逻辑，但未断言各拒绝路径输出 `fix:`；只有另一个 malformed 用例检查 fix。C-03 仍声称验证 `codes.md` 六种情形，实际测试只读 `docs/DRAWING-CODES.md`。 | rev16/X-01 的“各拒绝情形有码及 fix”仍被削弱；单个 malformed 输出与码表完整性不能证明其他拒绝入口实际输出 fix。 | 为五种拒绝情形补实际输出的 fix 断言；重复 confirm 保持幂等成功。C-03 文案限定为码表与文档一致性，六种行为归 C-01。 |
| P1 | R17-03A | [DRW-0003.md:503](/F:/codist/drawings/DRW-0003.md:503) | EP-04/C-08 已用 `full`，W-09 与 W-15（578 行）的 e2e 仍用 `list`；`drawing.py:917` 提前返回，冻结门在 941 行。 | wiring 正例仍绕过所声明的冻结门，与入口、验收命令不一致。 | W-09 同步为注册后的 `full` 复跑；W-15 先按下一项修正真实链路，再配置对应证据。 |
| P1 | R17-03B | [DRW-0003.md:574](/F:/codist/drawings/DRW-0003.md:574) | W-15 声明冻结门→`prd_revision#closed_milestones`；实际 `drawing.py:853` 的 `_milestone_frozen` 直接扫描传入事件，没有调用该函数。负例 `test_prd_revision_closed.py` 验证的是 PRD 历史 pin，断言 `E_PRD_HASH_MISMATCH`。 | 仍是假调用边，负例也不证明声明的冻结拒绝码。`resolution_by:T06` 仅与声明属主匹配，不能证明真实链路。 | 按实际冻结实现重画此边并重算 `resolution_by`；保留真实冻结负例，不用 PRD 历史扫描替代注册拒绝。 |
| P2 | R17-07 | [DRW-0003.md:1666](/F:/codist/drawings/DRW-0003.md:1666) | C-03/D-03 声称覆盖篡改、缺段、HEAD 不一致；`test_ledger_e2e.py:167`、170 两例只覆盖空/非空 current 链路及篡改拒绝，没有缺段或 HEAD 不一致负例。 | 指定测试不能证明全部声明；C-05 的健康账本比较也不能补这些故障情形。 | 将对应既有负例加入证据命令，分别核对实际拒绝码，并同步交付物描述。 |

NOTES:

- 六种行为均有真实调用，C-01 的 discover 确实包含两个文件、共七例；不是码表自证。
- `full` 确实经过冻结门。现有冻结测试包含收口事件→新 revision→拒绝，并检查无新产物、无新增事件；配合幂等复跑可证明这两类行为，但不能修复上述 wiring。
- 移除 EP-03/W-14 后，C-03 仍调用真实账本 CLI，C-05 比较真实账本并执行 `verify --full`，未改成本地假调用。
- 确认 **26 步、23 交付物、14 wiring**；必填字段和 run 引用齐全，既有交付物、断言 ID、scope 未删除。语义问题见表。
- R17-05 更正充分。固定输入全量复跑可后置，但最终验收前必须补齐收据、逐项归因并处理失败，不能据旧结果宣称全绿。
- 本轮仅静态只读核查，未运行测试、修改文件或使用 Git。