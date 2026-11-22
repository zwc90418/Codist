# PRD rev37 独立只读评审（轮次 r7 / 终审）

你是 codist 施工链的**独立只读评审者**。只读、不跑测试套件、不改文件。

## 受审对象

`prd/PRD-0001.md`（`codist/prd@2`），revision **37**（第七次修订），字节数 267096，sha256 `7737fab9ca6c0d34734e296721a92945d4ce9bae0aa9bfa9a455620b1c2634e4`。

材料：`reqdiscuss/codist/2026-11-23-m8-worker-review-channels.md`（11 锚点）、`dispatch/M8/HANDOVER.md`、`dispatch/M8/PRECHECK.md`、`docs/prd-contract-baseline.json`、`reqdiscuss/codist/coverage.json`、`reqdiscuss/codist/claims.json`。

## r6 的 4 条与本次改法

| r6 finding | 改法 |
|---|---|
| `ARCH_HISTORY_COMPAT` P1 | `AC-184` 的 c1 限定五条只约束**新题面生成的** arch 报告，并加「既有 45 份 @2 报告（含 8 份无 `rubric.lenses.arch` 的历史 ARCH 报告）按原字节回放、校验结论不因新增透镜改变」。 |
| `CLOSE_DEBT_AUTHORITY` P1 | `REQ-169` 改为「供督导**呈交操作员**裁决」，不再是督导自行清债/延期/豁免；`AC-195` 的 c2 加一例：仅生成清单或仅有督导延期建议时，未修复且无 `operator.override` 的 P2 仍阻塞收口。 |
| `BLAST_FINDING_WRONG_LENS` P1 | `AC-18` 的 c5 改为「**break 栏**须给出或明确引用」，并把「相关 finding 只在其他栏、break 未引用」列为拒收反例。 |
| `WORKER_CARD_CONTENT` P2 | `AC-192` 的 c2 增加反例：缺禁止写集红线、命令流不是标准四步、实证坑超过 5 条。 |

## 要求

1. 逐条验这 4 条。
2. 全量四组复核：A 需求覆盖忠实、B 老 REQ/AC 保护（除 6 REQ + 7 AC 外逐字节不变）、C 契约自洽可判、D 反过度工程。
3. P1 必须指到「锚点里哪一句硬条款没有对应判据/验收」或「PRD 内部两句矛盾」，并在 `fix` 给出最小改法。
4. 若确认已无 P0/P1，请给 `pass` 或 `pass-with-notes`（只余 P2/P3 时用后者）。

## 输出格式（**只输出一个 JSON 对象**）

```json
{
  "conclusion": "pass | pass-with-notes | fail",
  "brief": "≤300 字：4 条逐条结论 + 四组复核结论",
  "findings": [
    {"severity":"P0|P1|P2|P3","code":"短语码","path":"REQ/AC 或锚点","message":"...","fix":"..."}
  ]
}
```
