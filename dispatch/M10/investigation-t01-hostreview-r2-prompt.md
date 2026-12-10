# DRW-0064/T01 第二轮修复后新 findings：codex astra 独立只读调查

你是独立只读调查 worker：`codex / gpt-6.2-astra / effort=xhigh`。工作区为当前 Codist 仓库。**不要修改任何文件、不要写账本或 Git、不要跑测试套件、不要启动嵌套 worker/reviewer、不要推进 T02。** 只做静态文件阅读与文本搜索；最终答复由宿主通过 `codex exec -o` 落盘。

## 1. 背景与权威材料

T01 已完成两轮有界修复，最新零改动官方 HostReview 已成功完成，不是通道故障：

- 正式报告：`reviews/D-074999d440734cb1879750ee99ad289c.json`（单行 JSON，SHA-256 `941b3c3b5985d6483fab550b14a1824d781d4b52a2f402003a2acb9b92512284`）。
- 回执：`dispatch/DRW-0064/T01/review-result-1.json`，`status=completed`、`ok=true`、`exit_code=0`。
- 工人报告：`dispatch/DRW-0064/T01/report.md`；收据第十节：`dispatch/DRW-0064/T01/receipt.md`。
- 督导裁决：`dispatch/DRW-0064/T01/adjudication-hostreview-r2-astra-investigation.md`。
- 上一轮调查：`dispatch/M10/investigation-t01-hostreview-r1.md`。
- 当前累计包：`dispatch/DRW-0064/T01/code-bundle.json`；累计 diff：`dispatch/DRW-0064/T01/task.diff`（934,371 B，U=1；无需整读，按需查片段）。
- 图纸与合同：`drawings/DRW-0064.md` 的 T01 段与机器块；`prd/PRD-0001.md` 的 REQ-210/AC-236；`arch/ARCH-0001.md`；`docs/plan.milestones.json`。
- 时间地基：`src/codist/ledger_time_view.py` 及其测试 `tests/test_ledger_time_view.py`。

报告结论：`fail`，**P0=0、P1=3、P2=3、P3=0**。上一轮 F-01–F-04 和最早六项均未复发。操作员明确要求：修后再出现新问题或不收敛时，换 codex astra 再调查，**不盲开第三轮修复**。

## 2. 必须逐条核验的六项

### F-01（P1）收口重判消费隐藏 `task.accepted`

- 定位：`src/codist/closure.py:1116,1147,1171,1412`；`src/codist/gate_pairing.py:198`。
- 报告主张：里程碑收口重判从物理历史读取隐藏的 `task.accepted`，并可用它选择旧版 L1 验收策略；债务到期所用已收口里程碑集合也消费连续可见前缀之外的事件。
- 必答：精确调用链、最小倒序/屏障序列、错误状态变化、哪些 closure 入口受影响；修复应落在唯一域权威还是各调用方；如何保持同截止点幂等重放与合法历史兼容。

### F-02（P1）adhoc 恢复选图与激活写入跨时点

- 定位：`src/codist/supervisor_adhoc.py:367,374,379`；`src/codist/ledger_store.py:149`。
- 报告主张：恢复按旧 `moment` 的可见前缀选图，写入仅 `append_planned` 盖章；时钟回拨下可反复追加同一张图的激活，恢复后的重读仍看不到该激活。
- 必答：精确状态机与幂等键、同键已存在但隐藏时的正确行为、锁序与 CAS 要求、`resume_once` 的合法恢复兼容；评估与 F-01 是否同源。

### F-03（P1）公开提交入口把物理全链交给评审登记

- 定位：`src/codist/submit.py:675,679,690`；对照 `src/codist/supervisor_wake.py:332`。
- 报告主张：`begin_code_review` 将 `_events(store)` 全链直接交给 `register_code_review`，可依据截止点之后才可见的 `dispatch.ended` 登记评审请求。
- 必答：公开 API 的契约、调用方与锁边界、最小隐藏终态序列、修复后对 worker 收据验收和常驻路径的影响；是否需要统一 `submit` 与 `supervisor_wake` 的可见前缀构造。

### F-04（P2）`review waive` 显式空 `--at` 被归并为 `None`

- 定位：`src/codist/review.py:169,1649`；`src/codist/ledger_store.py:156`。
- 报告主张：地基生效后，`args.at or None` 把显式空串当作未传入，从而写入新豁免。
- 必答：CLI 参数语义、与 `review argue` 的既有拒绝回归为何漏覆盖、最小修复与必须新增的正反例；确认是否还有同构入口。

### F-05（P2）C-01 实施前红测原件跨机缺件

- 定位：`drawings/DRW-0064.md:105`；`dispatch/DRW-0064/T01/receipt.md:34`；当前 `gate-results.json` 首条记录退出 0。
- 报告主张：当前收据缺少 C-01 首次实施前红测的可复核原件，不能把现行绿测当历史红证。
- 必答：在仓库与现有运行目录中哪些文件可能合法找回原红证；若确实不存在，哪些做法是伪造，哪些是正式证据豁免/记录缺件/重做当前可证实验；给出合规选项与代价。**不得建议编造退出码、回填历史或改账本。**

### F-06（P2）`activation.py` 承担 adhoc 工作区/写权解析职责

- 定位：`src/codist/activation.py:14,156,170,202`；`src/codist/supervisor_adhoc.py:127,152,189,259`；`src/codist/supervisor_loop.py` 的 `_is_link`。
- 报告主张：绘图激活模块承担 adhoc 工作区基线、受保护制品指纹及行级写权解析，并依赖 `supervisor_loop._is_link`，违反 R16/模块归属。
- 必答：实际依赖方向与循环风险、这些函数的真实调用方、最小职责迁移方案、是否需新模块/ARCH 临时登记/图纸升版、行数与 ratchet 代价；若判定误报，给出架构依据。

## 3. 收敛性调查（重点）

不要只给六条孤立补丁。请解释：

1. 两轮点状修复后仍出现新 finding 的共同机制是什么。
2. 现有 25×4 写矩阵、隐藏事实反例、AST 门、C-01–C-08 为什么没有提前拦住这些入口。
3. 应新增哪一条统一不变式/入口契约，使未来同类问题不能在未登记写路径、未覆盖隐藏事实、未锁定可见前缀时通过。
4. 给出一份**有限、可执行、能证明收敛**的测试矩阵：每条 finding 至少一个真实红测场景、一个绿测场景、一个隐藏/倒序/幂等反例；列出涉及测试文件与行数预算。
5. 检查修复方案是否会在已满行数预算模块中迫使分号压缩、删注释、放宽校验器或新增未登记模块；若是，明确止损条件。

## 4. 输出格式（中文，结论先行）

```text
# DRW-0064/T01 第二轮修复后新 findings 独立只读调查

## 1. 结论
- 六条逐条真伪/严重度表
- 当前 GO / NO-GO
- 推荐方案 A/B 与一句话理由

## 2. 逐条证据
每条：file:line → 最小触发序列 → 错误结果 → 把握等级 → 修复落点

## 3. 共同根因与门禁失效链
症状 → 触发 → 直接原因 → 为何两轮修复仍漏检

## 4. 方案 A/B
维度：根因关闭程度、写集、行数预算、架构影响、回归风险、代价

## 5. 推荐方案的文件级清单
每个文件：当前行数/上限、预计净变、职责、是否越出 T01 声明写集

## 6. 收敛测试矩阵与验收标准
列出必须新增的测试名/场景/断言；明确不得删改的既有断言

## 7. 四禁区与止损条件
是否需要操作员决策、ARCH/图纸升版、证据豁免或第三轮授权

## 8. 未决问题
只列真正需要操作员拍板的事项；没有则写“无”
```

再次强调：本调查只读，不改代码、不改测试、不改账本/注册表/图纸/正式报告/配置，不写 Git，不跑测试套件，不启动嵌套代理。
