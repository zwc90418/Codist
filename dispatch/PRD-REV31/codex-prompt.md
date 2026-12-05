# 独立评审任务：PRD rev31（AC-132/c5 判据与命令对齐 + RV-11/RV-12 措辞澄清）

你是独立评审者（不是作者，也不是督导）。工作目录 `F:\codist`（仓库根）。

## 要评什么

`prd/PRD-0001.md` 的机器块已从 rev30 升到 rev31。**只看 delta**，不要重评未动的 139 条需求与 164 条验收：

1. **AC-132（核心）**：c5 从旧的 `test_c5_pass_with_notes_registrable` 改成
   `test_c5_incomplete_axes_rejected`（缺 type/mode/stage 任一轴的 `@1` 报告必须被拒，
   测试内部断言拒绝码、测试自身退出 0）；新增 c6 =
   `test_c6_pass_with_notes_registrable`（合法 `@2`、结论 `pass-with-notes` 必须可注册，
   把 rev25 的原意保留成独立正向 case）。`criterion` 同步改清楚，把「`@1` 缺轴拒绝」与
   「`@2` 带债可注册」两类要求分开写。
2. **REQ-127（RV-11）**：写清受限主体——评审者只读、督导才写账本、worker 只 propose。
3. **REQ-130（RV-12）**：明确「逐字节可复现」的对象是报告本身，确定性只约束
   「给定同一份输入快照（制品字节 + 上游 pin + rubric + 材料哈希）与同一份报告内容时的
   校验与序列化结果」，不承诺重新评审或跨快照的字节相同。
4. 顶部 rev31 版本记录与 `"revision": 31`；`confirmation` 仍是 rev30 旧签名（下一步 `--resign`）。

对照物：`reviews/PRD-0001.rev30.review.json`（上一轮，含 RV-11…RV-16 六条 P2）、
`dispatch/DRW-0016/rev3/codex-r1.md`（AC-132/c5 上游缺陷的原始点名）、
`docs/M6-REVIEW-REQUIREMENTS.md` §3.3/§3.5/§4.2/§4.10（设计输入）、
`docs/M6-REVIEW-REQUIREMENTS.md` 里 reviewer 只读与 review@2 契约、
`AGENTS.md`（R1–R22 架构纪律）、`reqdiscuss/codist/2026-11-11-m6-review.md` #02/#05。
可用 `git diff -- prd/PRD-0001.md` 精确看改了什么。

## 重要边界（不要误判）

- **c5/c6 的测试方法本轮故意不存在**：它们由图纸 `DRW-0016` 的 T02 施工轮补齐，AC-132/c5/c6
  在本轮之后仍是「未证明」是预期状态。**不要**因「命令解析不到测试方法」而判 P0/P1/P2；
  只判「criterion 与 case 命令是否逐条对应」「两类断言是否都在」「是否放宽」。
- **RV-13/RV-14/RV-15/RV-16 是已披露的收口债**，分别要动 AC-151 / AC-154 / AC-150 / AC-27 的
  case 集合；本轮合同明确冻结 AC-152…AC-164 且不动已收口里程碑的 case 集合。请把它们当作
  `status=open`、`owner=supervisor`、`due=M6 收口前` 的既有债，**不要作为本轮新问题重复计入**
  p0/p1/p2 计数；若你认为其中某条措辞澄清会让它恶化，才单独指出。
- 不要评实现代码；不要改 PRD、不要改需求文档、不要写账本、不要 git 提交。
- **不要运行全量测试**（会挂死），以读文件与逻辑核对为主。
- 判据：`p0/p1` 才阻塞；`p2` 是收口债；`p3` 只记录。判不准按跨门槛取高。
  本轮要求新增 p0/p1/p2 清零；若你认为某条必须修，请给出最小修法与证据。

## 你要产出（写到 `dispatch/PRD-REV31/review-rev31.codex.json`，UTF-8）

```json
{
  "conclusion": "pass | pass-with-notes | fail",
  "summary": "一句话结论",
  "issues": [
    {"id": "RV-17", "severity": "p0|p1|p2|p3", "status": "open|resolved",
     "disposition": "accept|reject", "target": "/requirements/REQ-12x 或 /acceptance/AC-15x",
     "note": "问题 + 证据（文件:行号）+ 建议"}
  ],
  "architecture_verdicts": [
    {"req_id": "REQ-127", "rules": ["R3", "R20"], "conclusion": "pass|pass-with-notes|fail",
     "reason": "为什么这些规则相关", "meaning": "这条需求对架构的约束"}
  ],
  "atomicity": [
    {"req_id": "REQ-130", "conclusion": "keep|split", "reason": "为什么"}
  ],
  "acceptance_review": [
    {"ac_id": "AC-132", "conclusion": "pass|pass-with-notes|fail",
     "positive": ["c6 的合法输入"], "negative": ["c5 的缺轴输入"],
     "note": "判据是否可执行、case 是否覆盖正反、criterion 是否逐字点名每个 case 编号"}
  ]
}
```

范围：`architecture_verdicts` 与 `atomicity` 只针对 **REQ-127、REQ-130**（另可对 AC-132 的验收
契约给 `acceptance_review`）；不要输出 REQ-01…126/131…139 的判定，也不要重判 AC-152…164。

## 判据（必须遵守）

- 需求必须可机判：每条要能落到命令/文件/事件，不能是「要重视评审质量」。
- `criterion` 必须逐字点名每个 case 编号（c1…c6），且每个 `cases[]` 的 id 都在 criterion 里出现。
- 架构规则只引用 `AGENTS.md` 里 R1–R22 的编号；不适用的条目不列。
- 特别核对：AC-132 是否同时保留「`@1` 缺任一轴必须拒」与「合法 `@2`、pass-with-notes 必须可注册」
  两类断言；`criterion` 是否只是澄清而非放宽。
- 特别核对：REQ-127 是否只是澄清主体边界，没有新增能力、没有与 REQ-03（能力表唯一判定）、
  REQ-137（worker 可发起 argue）、AC-152（评审只读）冲突。
- 特别核对：REQ-130 是否与 AC-155（本轮冻结、不可改）的 c3 相容——「同一输入两次生成逐字节相同」
  必须能读成「同一快照/同一份报告内容的重放」，而不是要求两次模型调用逐字相同。

## 结束

写完后回一句话：结论 + 新增 p0/p1/p2 计数 + 写到了哪个文件。
