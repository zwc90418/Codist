# DRW-0064/T01 一轮有界修复官方复核止损裁决

## 结论

一轮有界修复的唯一官方 HostReview 已完成，结论为 **fail（P0=0、P1=2、P2=2、P3=0）**。旧报告六项 finding 均未复现，但出现两条新 P1。依据本段 guidance 第 5 条与操作员两轮不收敛调查纪律，督导决定：**停止盲补，不受理 T01，不派 T02；立即转 agy / gemini-4-neon-xhigh / xhigh 只读独立调查。**

## 已核证据

- 唤醒包 SHA-256：`66709c58963c6ffe0413b493f15a450c469b8ea07d11d2437e52c6a5da69f60c`，校验通过；已归档。
- 派工：`D-f3a7d6876e5244aa81c54a84a98ee303`；运行：`1b791e8e6778477e87200bac347fe9ae`；seq 2108，`dispatch.ended`，terminal=`propose_pending`。
- 官方回执：`status=completed`、`ok=true`、`exit_code=0`、round=1，身份与请求 SHA 匹配。
- 正式报告：`reviews/D-f3a7d6876e5244aa81c54a84a98ee303.json`，SHA-256 `21968050c2fc5df5c07f57b4a81e7dbe3ca61c8c9185bbf8b6509ba4bca593e5`；`codist.review check` 退出 0。
- 受审累计包：24 路径，bundle SHA-256 `cf07e61a31243ce05583ade091e17131f04477abde74c04b216bb2e4167ffad3`；diff SHA-256 `837822da5e00b7234c86139542f9d5780c68f792240f8f538a1ba418d75b395f`。
- 零改动复核段报告与收据已落盘；C-02–C-08、六项旧 finding 绿测、架构与规则检查全绿，既有 wake 基线红未增加。

## 开放发现

| ID | 级别 | 位置 | 结论 |
|---|---|---|---|
| F-01 | P1 | `src/codist/supervisor.py:334` | 暖交接在账本锁外按观察时刻判未结事项并轮换租约，随后才由写者确定有效时刻；时钟回拨时可能放行。 |
| F-02 | P1 | `src/codist/closure.py:1196` | 里程碑收口把物理全链交给裁决折叠，隐藏后缀中的 `gate_wrong` 裁决可能消除缺口。 |
| F-03 | P2 | `tests/test_ledger_time_view.py:340` / `src/codist/closure_debt.py:407` | AST 单一时间所有者门漏检 `date()` 派生比较，仍可形成不连续事件集合。 |
| F-04 | P2 | `src/codist/supervisor_loop.py:343` | 冷启动在排除已有物理终态轮次之前先采集补丁，采集失败会阻断本可跳过的恢复。 |

P2 两项保持 open，不免疫、不关闭、不冒充已修。

## 只读调查任务

调查必须回答：

1. 逐条判定 F-01/F-02 真假，给出可复核触发序列、file:line 与把握等级；不得只复述报告标题。
2. 两条 P1 是否共享同一机制根因；为何 23×4 矩阵、C-02–C-08 与旧六项绿测没有拦住。
3. 最小根治方案 A/B，明确是否仍落在 T01 已声明写集、行数上限与四禁区内；不得建议缩 AC、删 case、skip/expectedFailure、force 后门或放宽门禁。
4. P2 F-03/F-04 的真实影响、修复顺序与是否影响 P1 的根治设计。
5. 给出 GO/NO-GO：若 GO，列最少新增不变式测试与一轮收敛理由；若 NO-GO，给结构补救与止损条件。
6. 明确哪些路径不能由督导直接修改，哪些需要后续合法 repair/adhoc 授权。

调查只读，不改生产代码、测试、账本、注册表、图纸、正式报告、运行状态或 Git；不启动嵌套 agent，不请求 HostReview。完整报告作为最终回答返回，由督导整理落盘。

## 后续边界

调查结论返回前：T01 保持未受理；不提交、不 push、不更新 PR #6；不开始 T02/M10B。督导综合调查、当前契约与证据链裁决后，另行记录唯一下一步。
