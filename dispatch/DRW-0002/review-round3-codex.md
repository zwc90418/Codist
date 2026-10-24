# 整体审查（第 3 轮 · codex 通道）· T04

> 通道：`codex exec --sandbox read-only --skip-git-repo-check`（只读，审计钩子禁写禁网）。
> prompt：`dispatch/DRW-0002/review-round3-prompt.md`（提交 `1a2afab` 之前那一版，见 git log）。
> 范围：`48fce1a..HEAD`（T04 + 上一轮 F1–F6 的回归）。
> 日志：`F:\codist-dryrun\review-round3-codex.log`（7856 行，不入库）。

## 它的结论（原文）

> **不能收：八问与字段认领仍有覆盖缺口。** …不能收：p1 清单＝①八问整套缺席可通过；②字段认领可自行关闭；③必填字段认领覆盖不全。

## 七条 + 我的独立复核（`F:\codist-dryrun\verify_round3.py`）

| # | 它说 | 我的复现 | 判定 | 归属 |
|---|---|---|---|---|
| 1 | 八问整套缺席可通过 | 删除所有 `checklist` → 0 finding | **成立（p1）** | **合同级**：合同没写"哪些图必须回答八问"，且我派工时明确要求"未声明不判" |
| 2 | 字段认领由被校验图自行开关 | 删 `scope.req_refs` 的 REQ-23 → 4 条 `E_FIELD_NO_REQUIREMENT`；再删 T04 的 `contracts` 声明 → 0 finding | **成立（p1）** | **实现级**（但去掉开关会牵连 `@1/@2` 适用面 → 归 rev15 一起定） |
| 3 | "每个必填字段"只覆盖一部分 | `(TOP_REQUIRED ∪ TASK_REQUIRED) - FIELD_REQUIREMENTS` 有 `forbidden`、`touches` 等 10 个字段没认领 | 成立（p1） | **需求级**：要么补 REQ 认领，要么从必填里去掉 → PRD rev12 / 图纸 rev15 |
| 4 | 悬空引用被截成短编号 | `REQ-610` → 0 finding（被当成 `REQ-61`）；`DEC-010` 同理 | 成立（p2） | 实现级 → **R2 修** |
| 5 | 里程碑配置缺失/损坏时跳过 | `milestone_confirmed(M99)` + 不存在的 root → 0 finding | 成立（p2） | 实现级 → **R2 修** |
| 6 | `due` 过期只对 open 判 | 过期 + `verified` + 证据齐全 → 0 finding | 成立（p2） | 实现级 → **R2 修** |
| 7 | 测试用实现常量当预期 | `QUESTIONS` / `MANUAL_AC_IDS` / `MANUAL_FIELDS` 直接当断言期望 | 成立（p3） | 测试口径 → **R2 修**（golden 字面量） |

## 它另外确认的好消息

- 34 条只读测试 0 failures / 0 errors / 0 skipped；上一轮 F1–F4 回归通过；F5 用真实 rev14 产物验证 rev15 改写被拒；F6 在仓库外通过显式 root 验证。
- `red` 缺 `expect` 报 `E_RED_NO_EXPECT`；`yellow`、闭集外谓词、未知 task/PRD id 都被拒；两图 `@1` 未被误判红。
- 两份新增测试文件**没有** `skipTest` 或条件 return。

## 处置

| 类别 | 条目 | 去向 |
|---|---|---|
| 实现缺陷 | #4 / #5 / #6 / #7 | **T04-R2** 修正轮（同一会话），本轮修完 |
| 合同级 | #1（八问适用面）、#2（认领适用面） | rev15：新增"新建 `@2` 图至少一套覆盖全图的八问 + 字段认领必须开"；历史已注册图按明确边界兼容 |
| 需求级 | #3（十个必填字段无认领） | PRD rev12 或图纸 rev15：补认领或降级必填 |

> 注：#2 被 codex 判为实现缺陷，我判它**一半是合同**：`_claims_declared` 这个开关是 T04 为了不判红旧图加的，但"哪些图受 AC-58 约束"合同确实没写。去掉开关需要同时定适用面，所以跟 #1 一起进 rev15。
