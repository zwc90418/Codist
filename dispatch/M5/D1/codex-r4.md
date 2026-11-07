```text
P0: 0
P1: 1
P2: 1
结论: BLOCKED
```

[P1-1] [候选:768](F:/codist/dispatch/M5/D1/DRW-0015.candidate.md:768) — 职责合同冲突仍未解除 — T01 将默认阶段判定放在 `next`，但[派工单:40](F:/codist/dispatch/M5/D1/prompt.md:40)要求纯函数判定在 `next_model`；候选自身第 198 行也保留该职责。标注“待裁决”是诚实披露，不等于关闭。**在当前任务骨架、AC 分工和模块单一属主约束不变时，没有图内自行解除路径，须督导／操作员裁决。** 修法：批准职责调整或重划任务，再同步 responsibility、交付物、属主和 wiring；不能恢复双属主。

[P2-2] [候选:599](F:/codist/dispatch/M5/D1/DRW-0015.candidate.md:599) — 旧 wiring 与消费者合同未同步 — W-15 仍是 `prd_candidates → affected_floor`，负例仍为 `prd-candidates missing.md`；而 D-01 已规定由 `check` 调用下限校验。文件不存在退出 2 不能证明下限接线有效。修法：将 W-15 对齐为 `impact#check → impact_prd#affected_floor`，负例绑定下限漏项夹具。新增 W-16 已覆盖消费者，因此此处记为同步问题。

必答核对：

| 项目 | 判定 |
|---|---|
| **P1-2** | **关闭，限施工合同层面。** D-01 明确 `check` 消费候选并调用下限函数；C-05/X-03 要求真实入口验证模块／组件漏项退 2、相等／加宽通过；C-06/X-04 要求同次检查消费下限；W-16、authority、D-08/created 均绑定。已超出单纯增加符号或负例，但尚无实现收据。 |
| **原 P2-1** | 原列出的说明问题已关闭；另有上述 W-15 遗留，不能认定全文完全一致。职责矛盾归 P1-1，不重复计数。 |
| 7 条 AC | 均逐字绑定 T01–T07/C-01；T08 复用 AC-126/C-02。 |
| DAG | 无环：`T01 → T04 → T02/T03/T05/T06/T07 → T08`；T08 直接依赖全部施工任务。 |
| 入口／wiring | 7 个入口创建者唯一；authority 均有 wiring 消费端点。结构成立，W-15 语义同步问题如上。 |
| 12 模块、T08 | 12 个模块全部有端点；T08/C-01–C-07 完整覆盖七入口命令及退出码。 |

两个图外阻塞**仍存在**：[dry-run:20](F:/codist/dispatch/DRW-0015/dry-run.md:20)所列 `next.py` 和正式 PRD rev21 评审记录均缺失；183 条账本事件无 rev21 的 `drawing.validated`，当前图纸也未钉 rev21。分别阻塞于 `E_AC_UNREACHABLE`、`E_DECISION_MISSING`。督导须取得正式评审，并明确真实实现与严格注册门的合法执行顺序；“注册后由 T01 实现”不能解除注册前阻塞。

未发现伪造交付、stub 或改 AC。报告确有 `--no-strict` 诊断记录，但明确未注册、未冒充严格门通过。

本轮仅做只读静态核对，未运行注册门禁，未改文件、写账本或执行 Git。