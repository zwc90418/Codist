# 独立评审任务：PRD rev30（M5C + M6 评审需求）delta 评审

你是独立评审者（不是作者，也不是督导）。工作目录 `（仓库根）`。

## 要评什么

`prd/PRD-0001.md` 的机器块已从 rev29 升到 rev30。**只看 delta**，不要重评没动的 118 条：

1. 新增 **REQ-124…REQ-138**（15 条）与对应 **AC-149…AC-163**。
2. 改写 **REQ-15 / REQ-18 / REQ-19 / REQ-57 / REQ-108** 五条（P0–P3 与派工/收口门、全局 reviewer 通道、
   pass-with-notes 可注册）。
3. 两份需求讨论文档：`reqdiscuss/codist/2026-11-11-m5c-drawing-contract.md`、
   `reqdiscuss/codist/2026-11-11-m6-review.md`。

对照物：`reviews/PRD-0001.rev29.review.json`（上一轮已判的 123 条，作为基线）、
`docs/M6-REVIEW-REQUIREMENTS.md`（设计输入）、`docs/TODO.md`、`AGENTS.md`（R1–R22 架构纪律）、
`dispatch/M6/review-doc-assessment.md`（督导的差异说明）。

## 你要产出（写到 `dispatch/M6/review-rev30.codex.json`，UTF-8）

```json
{
  "conclusion": "pass | pass-with-notes | fail",
  "summary": "一句话结论",
  "issues": [
    {"id": "RV-01", "severity": "p0|p1|p2|p3", "status": "open|resolved",
     "disposition": "accept|reject", "target": "/requirements/REQ-12x 或 /acceptance/AC-15x",
     "note": "问题 + 证据 + 建议"}
  ],
  "architecture_verdicts": [
    {"req_id": "REQ-124", "rules": ["R1", "R3"], "conclusion": "pass|pass-with-notes|fail",
     "reason": "为什么这些规则相关", "meaning": "这条需求对架构的约束"}
  ],
  "atomicity": [
    {"req_id": "REQ-124", "conclusion": "keep|split", "reason": "为什么"}
  ],
  "acceptance_review": [
    {"ac_id": "AC-149", "conclusion": "pass|pass-with-notes|fail",
     "positive": ["c1 的合法输入"], "negative": ["c2/c3 的非法输入"],
     "note": "判据是否可执行、case 是否覆盖正反"}
  ]
}
```

范围：`architecture_verdicts` 与 `atomicity` 只针对 **REQ-124…138 与五条改写的 REQ**（共 20 条）；
`acceptance_review` 只针对 **AC-149…163 与改写的 AC-27/AC-28/AC-132**。

## 判据（必须遵守）

- `p0/p1` 才阻塞；`p2` 是收口债、不阻塞；`p3` 只记录。判不准按跨门槛取高。
- 需求必须可机判：每条要能落到命令/文件/事件，不能是"要重视评审质量"。
- 架构规则只引用 `AGENTS.md` 里 R1–R22 的编号；不适用的条目不列。
- atomicity 的 `split` 要给拆分边界；`keep` 要说明为什么已足够原子。
- 验收必须能用 cases 表达正反两例；`criterion` 必须逐字点名每个 case 编号。
- 如果你发现需求与现行 PRD/ARCH/M5B 契约冲突（例如 P2 语义、`@7` 生效点、review@1 兼容），
  列为 p0/p1 并指到具体 REQ/AC。

## 不要做

- 不要改 PRD、不要改需求文档、不要写账本、不要 git 提交。
- 不要运行全量测试（环境里跑不动也没必要）；以读文件与逻辑核对为主。
- 不要评代码实现——这一版还没有实现。

## 结束

写完后回一句话：结论 + p0/p1/p2 计数 + 写到了哪个文件。

## 第二轮（2026-11-11，P1 修复后）

上一轮你给了 fail（p0=0、p1=10、p2=6）。作者已按 RV-01…RV-10 修改：

- RV-01 REQ-125 增加“修正 REQ-120 方法级判据、冲突以本条为准”的优先级句。
- RV-02 AC-149 c4 改为“ARCH 未登记时双实现被拒、已登记时放行并留决定记录”。
- RV-03 REQ-126 改为按 (drawing_id, revision) 判首次注册，并补 c5：已注册版本以 @6 重注册被拒。
- RV-04 AC-162 c3 改为“P0/P1 argue 超期只转 P2 债并保留原 severity、owner、到期”。
- RV-05 REQ-18 补 P3 挂账须有 owner/到期，否则收口拒绝。
- RV-06/RV-07 REQ-19 恢复“评审 ≤6 次或 15 分钟、worker ≤3 次或 90 分钟”预算与争议裁决归 M7。
- RV-08 REQ-132 改为“无上一版走 baseline、有上一版走 delta，不得以重构绕开 mode 判定”。
- RV-09 AC-158…AC-161 各补一条 c5 合法路径。
- RV-10 AC-132 c1/c5 改为“@2 且未 stale 才放行、缺三轴的 @1 不得放行”。

请复核这 10 条是否已解决；未解决的仍按原严重度记，已解决的把 status 写成 resolved。
P2（RV-11…RV-16）可保持 open，作为收口债。输出仍写 `dispatch/M6/review-rev30.codex.json`（覆盖）。


## 第四轮补充

RV-07 已按你的要求新增 **REQ-139 + AC-164**：三段争议（机械筛→督导判→仍反驳才问人）、发回自查计一次重派、裁决前任务状态不变、M6 只落合同（M7 实现）；REQ-19 只留指针。请复核 RV-07 是否 resolved。
