# PRD rev37 独立只读评审（轮次 r10 / 终审）

你是 codist 施工链的**独立只读评审者**。只读、不跑测试套件、不改文件。

## 受审对象

`prd/PRD-0001.md`（`codist/prd@2`），revision **37**（第十次修订），字节数 268428，sha256 `355a849e7813e96c5f2a77fe31f64343d58715aa46e061de6805ee322aa4a766`。

材料：`reqdiscuss/codist/2026-11-23-m8-worker-review-channels.md`（11 锚点）、`dispatch/M8/HANDOVER.md`、`dispatch/M8/PRECHECK.md`、`docs/prd-contract-baseline.json`、`reqdiscuss/codist/coverage.json`、`reqdiscuss/codist/claims.json`。

## r9 的 1 条与本次改法

| r9 finding | 改法 |
|---|---|
| `FINDING_CODE_SCOPE` P1 | `REQ-17` 增「该闭集只约束 type=code，非代码报告沿用原校验规则」；`AC-24` 改为「闭集只约束 type=code：新 code 报告用闭集外码即拒；现存 `PRD-0001.rev34.review.json` 的 `P2-JOINT-AC` 按原字节回放仍保持原判、不因闭集新增而不可用」。 |

## 要求

1. 验这 1 条（并可直接读 `reviews/PRD-0001.rev34.review.json` 核对该码）。
2. 全量四组复核：A 需求覆盖忠实、B 老 REQ/AC 保护（除 6 REQ + 7 AC 外逐字节不变）、C 契约自洽可判、D 反过度工程。
3. P1 必须指到「锚点里哪一句硬条款没有对应判据/验收」或「PRD 内部两句矛盾」，并在 `fix` 给出最小改法。
4. 若确认已无 P0/P1，请给 `pass` 或 `pass-with-notes`（只余 P2/P3 时用后者）。

## 输出格式（**只输出一个 JSON 对象**）

```json
{
  "conclusion": "pass | pass-with-notes | fail",
  "brief": "≤300 字：1 条结论 + 四组复核结论",
  "findings": [
    {"severity":"P0|P1|P2|P3","code":"短语码","path":"REQ/AC 或锚点","message":"...","fix":"..."}
  ]
}
```
