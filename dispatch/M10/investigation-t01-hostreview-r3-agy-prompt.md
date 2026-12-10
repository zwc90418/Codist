# DRW-0064/T01 第三轮修复后新 findings：agy neon xhigh 独立只读再调查

你是独立只读调查 worker：`agy / gemini-4-neon-xhigh / effort=xhigh`。工作区为当前 Codist 仓库。**不要修改任何文件、不要写账本或 Git、不要跑测试套件、不要启动嵌套 worker/reviewer、不要推进 T02。** 只做静态文件阅读与文本搜索；完整报告只作为最终回答返回，由督导整理落盘，不要尝试写入任何仓库文件。

本班唯一允许使用的工具是文件读取、目录列举与文本搜索（如 `read_file`、`list_dir`、`grep_search`）。**禁止调用 `run_command` 或任何命令执行工具**，包括 `codist.next`、Python、Git、测试与探针。若读取工具不可用，直接基于已读文件给结论，不得绕过权限限制。

本次调查与另一名 codex astra 调查相互独立；不要读取、等待或迎合另一名调查 worker 的产出。只根据下列权威材料与当前源码形成自己的判断。

## 1. 背景与权威材料

T01 已完成第三轮有界结构修复，最新零改动官方 HostReview 已成功完成，不是通道故障：

- 正式报告：`reviews/D-8aace9bf4b3446e7b2d712757c0791d1.json`（单行 JSON，20,743 B，SHA-256 `18b38317d08cfe8e2157540f4e24602e01cb6d6160442a193518b9c3cc8e44df`）。
- 回执：`dispatch/DRW-0064/T01/review-result-1.json`，`status=completed`、`ok=true`、`exit_code=0`。
- 工人报告：`dispatch/DRW-0064/T01/report.md`；阻断报告：`run/workers/306c41169b8e432bbe0917db50e55c89/blocked.md`；收据第十二节：`dispatch/DRW-0064/T01/receipt.md`。
- 督导裁决：`dispatch/DRW-0064/T01/adjudication-hostreview-r3-astra-investigation.md`。
- 上一轮调查：`dispatch/M10/investigation-t01-hostreview-r2.md`。
- 上一轮调查后的实施裁决：`dispatch/DRW-0064/T01/adjudication-third-bounded-structural-repair.md`；实施核验：`dispatch/DRW-0064/T01/adjudication-third-implementation-verified.md`。
- 当前累计包：`dispatch/DRW-0064/T01/code-bundle.json`；累计 diff：`dispatch/DRW-0064/T01/task.diff`（957,343 B，U=0；无需整读，按需查片段）。
- 图纸与合同：`drawings/DRW-0064.md` 的 T01 段与机器块；`prd/PRD-0001.md` 的 REQ-210/AC-236；`arch/ARCH-0001.md`；`docs/plan.milestones.json`。
- 时间地基：`src/codist/ledger_time_view.py`、`src/codist/ledger_store.py` 及其测试 `tests/test_ledger_time_view.py`。

报告结论：`fail`，**P0=0、P1=2、P2=3、P3=1**。上一轮五项技术 finding（F-01/F-02/F-03/F-04/F-06）均已关闭且未复发；本轮出现四条新代码 finding，F-05 历史红证仍缺，并记录 F-06 未声明实际写集。操作员要求：若再不收敛，督导须判断是否超出调查 worker 的事实/方案边界；不得盲开第四轮修复。

## 2. 必须逐条核验的六项

### F-01（P1）派工影响面门消费物理全链

- 定位：`src/codist/dispatch.py:477,525,533`；`src/codist/arch_impact.py:1229`；`src/codist/impact_points.py:171`。
- 报告主张：调用方已持锁取得可见前缀，却只把 `now` 传给 `impact_gate`，后者重新读取物理全链并选择最新 PRD/ARCH；隐藏注册可改变请求时点的放行结果。
- 必答：精确调用链、最小隐藏注册序列、一次性与常驻入口分别如何受影响；正确修复应统一在 `dispatch`、`impact_gate` 还是更底层的唯一影响面判据；如何保留物理头 CAS 与合法历史兼容。

### F-02（P1）常驻回收在终态不可见时清理 active

- 定位：`src/codist/supervisor_wake.py:237-246`；`tests/test_ledger_time_view.py:3727-3759`。
- 报告主张：生效前屏障下，以 cutoff 追加的 `dispatch.ended` 有效时间仍为屏障时刻；当前截止点看不见该终态，但代码已清空 active、结算预算，静默分支更新冷却，kill 分支停止循环。
- 必答：这是真缺陷还是测试/评审对“写入后即可结算”的契约误读；给出 AC/REQ 与状态机依据。若成立，明确正确行为是延期、重判还是回滚，且不得破坏真实 worker 已退出后的资源回收、预算与停止语义。

### F-03（P2）review tick 退避判定与事件盖章跨时点

- 定位：`src/codist/review.py:1311,1338-1341`；`src/codist/review_channel.py:743`；`src/codist/ledger_store.py:264-267`。
- 报告主张：锁外按 `review-clock.json` 判 due，锁内写者另取有效时间；未在锁内重新比较 `next_due`。
- 必答：最小复现、是否能把到期项写在自身有效时间之前、正确锁序与单次读钟要求；如何兼容显式 `--at`、历史时钟与现有 backoff 契约。

### F-04（P2）grant 撤销隐藏同键重入重复落账

- 定位：`src/codist/grant.py:186,190-195`。
- 报告主张：丢弃 `gate_view` 的物理历史，仅用可见 revoked 集合去重；生效前屏障下同一截止点连续撤销会重复追加。
- 必答：精确幂等键、隐藏同键正确行为、物理后缀分类与 CAS 要求；是否还有同构撤销/授权入口。

### F-05（P2）C-01 历史红证仍缺

- 定位：`drawings/DRW-0064.md:100-105`；`run/workers/306c41169b8e432bbe0917db50e55c89/gate-results.json:3-5`；`dispatch/DRW-0064/T01/task_guidance.md:34`。
- 已知：上一轮调查检查 3,195 个可读候选零命中、160 个访问失败；当前包只有退出 0 的 `C-01-current-green.out`。本轮不要求重复大规模搜索。
- 必答：确认当前合同下能否关闭；若不能，明确操作员可选的合规路径与代价。**不得建议编造退出码、回填历史、改名绿输出或改账本。**

### F-06（P3）`scope_drift.py` 为授权但未声明的实际写集

- 定位：`src/codist/scope_drift.py:286`；`dispatch/DRW-0064/T01/adjudication-third-implementation-verified.md:19`；图纸 T01 声明写集。
- 报告主张：工作区审计职责迁移扩大了实际写集，图纸声明未包含该路径。
- 必答：按仓库“声明写集不是允许列表、实际越出须说明并复核”的规则，这条是真实契约缺陷还是已授权且已披露的影响面记录问题；是否必须图纸 amend，最小合法路径与副作用是什么。

## 3. 收敛性调查（重点）

不要只给六条孤立补丁。请解释：

1. 上一轮 astra 的共同根因判断是否仍成立；若成立，为什么其文件级方案与七项测试没有封闭 `dispatch`、`supervisor_wake`、`review tick`、`grant`。
2. 上一轮建议的“实际写点—入口登记—真实入口测试”三集合门是否被实施；若未实施，给出可在当前预算内落地的最小机器门。若已实施，说明具体漏检原因。
3. 静态清点所有可写账本或推进状态的公开 API、CLI、tick、恢复与回调入口。逐项列：写点、观察截止点、锁内有效时刻、正向前件来源、幂等键、隐藏同键/冲突后缀处理、现有测试绑定。重点检查但不限于 `dispatch.py`、`supervisor_wake.py`、`review.py`、`grant.py`、`submit.py`、`closure.py`、`supervisor_adhoc.py`。
4. 判断应修共同底层契约、共享 helper，还是继续逐入口修复。提出有限、可执行、能证明收敛的方案 A/B；必须评估当前行数上限：`dispatch.py` 789/791、`supervisor_wake.py` 400/400、`review.py` 2069/2090、`grant.py` 249/400、`ledger_store.py` 423/423、`closure.py` 1495/1500、`submit.py` 720/720。
5. 检查方案是否迫使分号压缩、删注释、放宽校验器、新增未登记模块、ARCH 根本变更或图纸/PRD 升版；若是，明确止损条件与操作员决策点。
6. 给出测试矩阵：每条 finding 至少一个真实红测场景、一个绿测场景、一个隐藏/倒序/幂等反例；机器门必须能拒绝未登记裸写、未覆盖包装器、物理全链误传、锁外选时后仅盖章和隐藏同键重复写。

## 4. 输出格式（中文，结论先行）

```text
# DRW-0064/T01 第三轮修复后新 findings 独立只读再调查

## 1. 结论
- 六条逐条真伪/严重度表
- 当前 GO / NO-GO
- 是否超出上一轮调查边界，及一句话理由
- 推荐方案 A/B 与一句话理由

## 2. 逐条证据
每条：file:line → 最小触发序列 → 错误结果 → 把握等级 → 修复落点

## 3. 共同根因与门禁失效链
症状 → 触发 → 直接原因 → 为何第三轮修复仍漏检

## 4. 全入口清点
表格：入口/写点/观察点/锁内时点/前件来源/幂等键/后缀处理/测试绑定

## 5. 方案 A/B
维度：根因关闭程度、写集、行数预算、架构影响、回归风险、代价

## 6. 推荐方案的文件级清单
每个文件：当前行数/上限、预计净变、职责、是否越出 T01 声明写集

## 7. 收敛测试矩阵与验收标准
列出必须新增的测试名/场景/断言与机器门；明确不得删改的既有断言

## 8. 四禁区与止损条件
是否需要操作员决策、ARCH/图纸升版、证据豁免或第四轮授权

## 9. 未决问题
只列真正需要操作员拍板的事项；没有则写“无”
```

再次强调：本调查只读，不改代码、不改测试、不改账本/注册表/图纸/正式报告/配置，不写 Git，不跑测试套件，不启动嵌套代理。
