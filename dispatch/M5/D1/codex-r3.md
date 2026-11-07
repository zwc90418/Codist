```text
P0: 0
P1: 2
P2: 1
结论: CHANGES_REQUESTED
```

[P1-1] [候选:756](F:/codist/dispatch/M5/D1/DRW-0015.candidate.md:756) — **职责合同冲突未关闭，需督导裁决** — T01/D-01 明确把默认阶段判定放在 `next`，与[派工单:40](F:/codist/dispatch/M5/D1/prompt.md:40)要求的“纯函数判定在 `next_model`”冲突；候选自身 `next_model.responsibility` 也仍包含阶段判定。报告 §2.1 只是申请裁决，并非授权。保持派工骨架、AC 分配和现有模块属主规则不变时，没有图内单方解除路径；换函数名恢复双属主仍会触发 `E_OWNER_DUPLICATE`。修法：督导明确批准职责收窄或重新划分任务，再同步 `architecture.modules[].responsibility`、任务 `deliverables[].shape`、`declarations.authority_of`、依赖及 wiring；不能仅把本项标成已处置。

[P1-2] [候选:601](F:/codist/dispatch/M5/D1/DRW-0015.candidate.md:601)、[候选:1862](F:/codist/dispatch/M5/D1/DRW-0015.candidate.md:1862) — **原 P1-4 尚未完整关闭** — W-15 与 D-01 已形成“`prd-candidates` 调用下限函数”的合同，不再只是孤立符号；但现有影响记录检查实际位于 [impact.py:130](F:/codist/src/codist/impact.py:130) 的 `check` 分支，候选未明确把该分支接入候选生成与下限校验。D-07 虽写“真实 impact 检查入口”，C-05/X-03 仍未指明该入口；W-15 的负例 `prd-candidates missing.md` 即使断开下限调用也会退 2，不能证明接线有效。修法：
- T07/D-01 明确交付 `impact check` 分支消费真实候选集并校验当前记录。
- wiring 与 authority 补齐该检查分支的真实调用路径。
- C-05/X-03 明确调用 `{python} -m codist.impact check`，使用其余条件合法的记录，分别断言模块漏项、组件漏项退 2，相等、加宽退 0；W-15 负例绑定下限漏项场景。

[P2-1] [候选:24](F:/codist/dispatch/M5/D1/DRW-0015.candidate.md:24)、[dry-run:27](F:/codist/dispatch/DRW-0015/dry-run.md:27) — **说明文字未同步** — 候选仍称 `forbidden` 禁止 `src/tests`、T01 测试是 `tests.test_next_model`、EP-02 创建者是 T01，机器块实际均已更改；候选没有用户所述的 §2.1 裁决说明，只有报告有。dry-run 仍写等待 r2。修法：同步这些说明及评审轮次，并在候选明确标注 P1-1 尚待裁决。

逐项复核结果：

| 用户编号 | 结果 |
|---|---|
| 2：测试属主 | **关闭**。两份测试及命令、交付物、created 已同步，最长前缀匹配 `next_model` → T02。 |
| 3：pyproject 写权 | **关闭**。T04 已声明 `writes: ["pyproject.toml"]`。 |
| 4：AC-131 消费者 | **部分关闭**。剩余问题见 P1-2。 |
| 5：安装隔离 | **关闭**。C-04、D-05、X-04 已绑定清除环境、离开仓库根及输出/退出码比较。 |
| 6：T08 上下文 | **关闭**。空目录 init、临时副本、五条门禁及真实仓写盘禁令已补。 |

静态核对仍成立：7 条 AC 均逐字绑定 T01–T07/C-01；DAG 为 `T01 → T04 → T02/T03/T05/T06/T07 → T08`，无环；七入口创建者唯一，T08/C-01～C-07 全覆盖。所有声明 authority 均被 wiring 的 `to` 引用，12 个模块均有端点，未发现 `E_ORPHAN_AUTHORITY`／`E_MODULE_UNREACHABLE` 条件。**这些结构事实不能替代 P1-2 的消费者接线证明。**

两个图外阻塞仍存在：正式 `PRD-0001.rev21.review.json` 缺失，首图评审门未解除；`src/codist/next.py` 缺失，AC-49 实现前严格门仍阻断。“注册后由 T01 实现”不能解决注册前阻塞，需督导确定合法执行顺序。

未发现候选伪造实现、写 stub、修改 AC 或要求关闭 strict。报告确有 `--no-strict` 诊断记录，但未冒充严格门通过。本轮仅做只读静态复核，未运行注册门禁、写文件、写账本或执行 Git。