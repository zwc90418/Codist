# DRW-0064/T01 一轮有界修复后新 P1 的独立只读调查

角色：独立只读调查 worker。通道由督导按 `.codist/agents.json` 派发，固定 agy / `gemini-4-neon-xhigh` / `xhigh`。你不是施工者、reviewer 或验收者；不派工、不受理、不写 Git、不改代码或测试、不改账本/注册表/图纸/正式报告/运行状态，不启动嵌套 agent，不请求 HostReview。

完整报告只作为最终回答返回，由督导整理落盘；不要尝试写入任何仓库文件。

本班唯一允许使用的工具是文件读取、目录列举与文本搜索（如 `read_file`、`list_dir`、`grep_search`）。**禁止调用 `run_command` 或任何命令执行工具**，包括 `codist.next`、Python、Git、测试与探针；督导已在派工前运行只读前置检查。若读取工具不可用，直接基于已读文件给结论，不得绕过权限限制。

## 背景与权威

- 活动任务：DRW-0064 rev3 / T01；REQ-210 / AC-236；PRD-0001 rev53、ARCH-0001 rev75、plan rev42。
- 操作员只授权一轮 T01 有界修复。该轮实施段与零改动官方复核段均已结束；官方 HostReview 报告 `reviews/D-f3a7d6876e5244aa81c54a84a98ee303.json`，SHA-256 `21968050c2fc5df5c07f57b4a81e7dbe3ca61c8c9185bbf8b6509ba4bca593e5`，结论 fail：P0=0 / P1=2 / P2=2 / P3=0。
- 旧正式报告六项 finding 未复现；当前两条 P1 与两条 P2 均为 open。督导已决定停止盲补，等待本次调查后再裁决。
- 当前累计包 24 路径，bundle SHA-256 `cf07e61a31243ce05583ade091e17131f04477abde74c04b216bb2e4167ffad3`，diff SHA-256 `837822da5e00b7234c86139542f9d5780c68f792240f8f538a1ba418d75b395f`。

## 必读

1. `AGENTS.md`、`docs/roles/SUPERVISOR.md`、`docs/roles/WORKER.md`。
2. `dispatch/DRW-0064/T01/adjudication-hostreview-r1-stop.md`、`report.md`、`receipt.md` 第六节。
3. `reviews/D-f3a7d6876e5244aa81c54a84a98ee303.json` 与旧报告 `reviews/D-923b7e747efe4a8f9fcc3b029af0717d.json`。
4. `dispatch/M10/investigation-t01-repair-recurrence.md`、`dispatch/M10/design-m10c-foundation.md`、`drawings/DRW-0064.md` 的 T01。
5. 当前生产与测试：`ledger_time_view.py`、`ledger_store.py`、`supervisor.py`、`supervisor_handover.py`、`closure.py`、`gate_adjudication.py`、`closure_debt.py`、`supervisor_loop.py`、`supervisor_reconcile.py`、`tests/test_ledger_time_view.py`、相关 recovery/closure/adjudication 测试。

## 调查问题

### F-01（P1）暖交接锁外判门

报告指向 `src/codist/supervisor.py:319,334,335` 与 `src/codist/supervisor_handover.py:278-285`：锁外 `now` 先用于 `plan_warm` 和租约轮换，`append_planned` 才锁账本取有效时刻。

请判定：

1. 该序列是否真实可触发？给出最小事件序列、两个时点、租约状态与错误结果。
2. 根因是“交接计划与写事件门时分离”“租约轮换先于账本批准”还是两者叠加？
3. 正确修复应在哪个事务边界重验未结事项？如何保证不破坏暖交接、epoch/CAS、历史事件原文与既有无未结事项路径？
4. 需要哪些正反例测试证明修复不是把风险判断简单移到另一个锁外点？

### F-02（P1）里程碑收口消费隐藏裁决

报告指向 `src/codist/closure.py:1196`、`src/codist/gate_adjudication.py:194-207,233-242`：注册与授权用可见前缀，但候选事件本身未确认在可见前缀。

请判定：

1. 隐藏后缀中的匹配 `gate_wrong` 是否真能清除 gap？给出最小序列与精确分支。
2. 修复应限制候选集合、限制 `decide` 输入，还是在折叠入口统一切可见前缀？比较对 drawing/prd/arch/milestone 各消费者的影响。
3. 如何保留“隐藏事实只能否决、不能解阻”与历史合法裁决兼容？
4. 需要哪些测试覆盖同截止点、历史屏障、无关后缀、隐藏同键裁决与幂等重放？

### 共同根因与门禁失效

1. 两条 P1 是否共享“锁外观察时点 / 物理全链被带入后续放行”这一共同机制？给根因链：症状 → 触发 → 直接原因 → 为何 23×4 矩阵、C-02–C-08、旧六项绿测与 AST 门没拦住。
2. 当前测试矩阵是否遗漏了 `supervisor.handover` 与 `gate_adjudication.fold_findings` 两个真实入口？若是，指出最小补证方式，不得建议删 case 或降低断言。
3. 评估 P2 F-03（`closure_debt.py:407` 日期派生比较与 AST 漏检）与 P2 F-04（`supervisor_loop.py:343` 冷启动先采集补丁）是否与 P1 同根，还是独立缺陷；给出修复顺序。

## 方案与边界

比较 A（现有模块内补唯一不变式/单一入口）与 B（拆分职责或调整任务边界），给推荐、代价、风险与影响面。必须明确：

- 每个 proposed 文件是否在 T01 已声明写集内；若越界，说明需要哪种合法 repair/adhoc 授权。
- 行数预算：`supervisor.py` ≤400、`closure.py` ≤1500、`closure_debt.py` ≤428、`supervisor_loop.py` ≤400、单函数 ≤150；不得靠多语句压缩或删注释规避。
- 不建议缩 REQ/AC、豁免 P2、删测试、skip/expectedFailure、force 后门、修改历史账本或放宽校验器。
- 不执行任何修复；只给可执行计划。

## 输出格式

中文，结论先行，全文结构：

1. **结论（300 字内）**：两条 P1 真伪、共同根因、GO/NO-GO。
2. **逐条证据表**：finding、file:line、触发序列、错误结果、把握等级（已证实/高概率推断/待验证）。
3. **根因链与门禁失效原因**。
4. **方案 A/B 与推荐**，含文件级写集、行数预算、授权边界。
5. **必须新增/保留的测试与验证命令**；如何证明反例封闭且不误杀合法路径。
6. **P2 处置建议与修复顺序**。
7. **风险、不做事项与一轮止损条件**。

只进行文件读取与文本搜索；不得运行任何命令、测试、扫描、评审、注册、派工或 Git 操作。完成后立即结束。
