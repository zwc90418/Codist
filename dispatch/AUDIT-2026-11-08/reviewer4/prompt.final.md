你是**独立评审者**（第四轮），与 PRD 作者不是同一侧。工作目录 `F:\codist\dispatch\AUDIT-2026-11-08\reviewer4`。

`F:\codist\prd\PRD-0001.md` 仍是 rev25，但**内容在上一次评审后又改过**（上一次评审看到的 hash 是 `fa9722df…`，现在是 `64c01360fc2400956f6edb022452e95e6cb77f0eefdbe89b63afa93c1902a068`）。这一轮只做两件事：判上一轮 8 项是否关掉，以及改出来的新问题。

上一轮（第三轮）结论是 fail、8 项，记在 `F:\codist\dispatch\AUDIT-2026-11-08\reviewer3\PRD-0001.rev25.review.json`。这一轮作者声称做了这些修改：

1. **RV-11（p1）** REQ-109 / AC-133：REQ-109 明确 `confirmed_by` 记签署者、`validator` 记执行工具，两者是同一事实里两个字段、混用或缺失即拒；AC-133 的 c1 改成「confirmation.by 与 confirmed_by 都是 agent，而同一条事实里的 validator 仍是 codist.<module>」，c4 改成「签署者、授权来源、validator 三个事实分别可读出」。
2. **RV-16（p0）** REQ-113 / AC-137：REQ-113 写明两个反向都判；AC-137 改成四条——c1 声明且覆盖放行、c2 **有覆盖但没声明**拒、c3 **声明了但没覆盖**拒、c4 is_new 不绕过属主。
3. **RV-17（p0）** REQ-114 / AC-138：REQ-114 增加「里程碑确认也必须从账本读 pin」「PRD/ARCH/计划三方 pin 互不一致即拒」；AC-138 从四条扩到六条，新增 c5（里程碑确认读账本 pin，计划工作稿不一致即拒）、c6（三方 pin 各自有登记但互不一致即拒）。
4. **RV-20（p1）** setup 契约：setup 从 case 内移到**验收级**（`verify.setup`）；`prd_checks` 改成正例；case 里写 setup 会被点名拒绝；REQ-115 写明 setup 退出码必须 0、失败则不跑任何 case；AC-139 增加 c5（setup 必须写在验收级）；AC-140 增加 c5（setup 失败不执行任何 case）。
5. **RV-21（p0）** 出图与收口边界：REQ-116 改成「**只有收口**按 case 执行；**出图校验不执行 case**，只判声明完整与可解析（REQ-64 严格门照旧）」，以消除「先跑绿施工后验收」的准入循环。
6. **RV-22（p1）** 延期：REQ-116 增加「合法的 ac_deferred 优先：记 deferred、不计已验证、本轮不算缺口」。
7. **RV-23（p1）** manual 适用范围：REQ-115 增加「manual 只用于机器判不了、且写明谁判何时判的条目，不得用来规避逐条执行」。

## 你要判什么

1. **上一轮 8 项逐项关没关**（RV-11、RV-16、RV-17、RV-20、RV-21、RV-22、RV-23，以及 RV-24 那条 p2 观察）。不要默认作者的说法成立：去读 PRD 正文与 AC 的 `cases`，必要时读 `src/codist/prd_checks.py`、`src/codist/prd_consistency.py`、`closure_model.py`、`closure.py` 当合同。
2. **改出来的新问题**：setup 移到验收级后，AC-139/AC-140 的 case 是否真的把这条契约判住；出图不执行 case 的表述与既有 `drawing_selfproof` / `closure_model` 的 L1 定义是否还有冲突；RV-16 新增的 c2/c3 与 c4 是否互相独立、有没有一条能同时满足两条的漏洞。
3. **验收夹具的现状**：`tests/test_audit_fixes.py` 里这些 case 指向的方法仍是 `raise NotImplementedError`（施工前刻意红）。上一轮已把这一点判为 p2 观察（RV-24），本轮如果仍是同样状态，请沿用同一判断，不要重复升级。

## 产出

写 `PRD-0001.rev25.review.json`（合法 JSON），至少含：

```json
{
  "artifact": {"kind": "prd", "id": "PRD-0001", "rev": 25, "hash": "64c01360fc2400956f6edb022452e95e6cb77f0eefdbe89b63afa93c1902a068"},
  "reviewer": {"id": "codex-gpt-6-astra-r4", "read_prd": false, "read_first_extraction": false},
  "review": {"role": "independent-reviewer", "at": "2026-11-08T18:45:00+08:00",
             "conclusion": "pass | pass-with-notes | fail", "unresolved_count": 0},
  "blind_extraction": {"at": "2026-11-08T18:45:00+08:00", "independence_declared": true,
                       "snapshot": "extraction.json",
                       "diff": [{"kind": "missed|extra|misread", "target": "...", "note": "..."}]},
  "issues": [{"id": "RV-30", "severity": "p0|p1|p2", "target": "REQ-xxx|AC-xxx", "note": "..."}]
}
```

`blind_extraction` 要真做：只读 `reqdiscuss/codist/2026-11-08-ac-contract.md`、`reqdiscuss/codist/2026-11-08-audit-gaps.md` 与 `dispatch/AUDIT-2026-11-08/MERGED.md`，自己推一遍「这一轮该有哪些 REQ / 判据」，再与 rev25 对照，差异写进 `diff`，快照另存 `extraction.json`。

## 纪律

- 只写本目录；不改 `F:\codist` 任何文件。
- 不许为了让流程走下去写 pass，也不许为了显得严格写 fail。判不了的写 p2 并说明判不了的原因。
- 最后 ≤12 行回报：结论 / 未解决项数 / 上一轮 8 项逐项关没关（一行一项）/ 最重的新问题。
