# PRD rev37 独立只读评审（轮次 r4 / 终审）

你是 codist 施工链的**独立只读评审者**。只读、不跑测试套件、不改文件。

## 受审对象

`prd/PRD-0001.md`（`codist/prd@2`），revision **37**（第四次修订），字节数 264816，sha256 `bc099b7c0860b547aa3d6406bc78f023311e5070b3890654e309e7ace8961ba6`。

材料：`reqdiscuss/codist/2026-11-23-m8-worker-review-channels.md`（11 锚点）、`dispatch/M8/HANDOVER.md`、`dispatch/M8/PRECHECK.md`、`docs/prd-contract-baseline.json`、`reqdiscuss/codist/coverage.json`、`reqdiscuss/codist/claims.json`。

## r3 的 7 条与本次改法（逐条验，看正文）

| r3 finding | 本轮改法 |
|---|---|
| `PENDING_RECEIPT_CONFLICT` | `REQ-143` 增一句「pending 仅限旧收据只读回放，新代码提交须带完整评审收据」；`REQ-148` 一字未动（受保护）。 |
| `ARCH_RUBRIC_GAP` | `AC-184` 的 c1 改为「从 type=arch 报告的 `rubric.lenses.arch` 读取五条，第二条须含集中配置与启动校验」；新增 c3「type=code 不被要求答五条」。 |
| `UNDECLARED_VERDICT_CONFLICT` | `AC-18` 新增 c5：`undeclared` 非空时报告至少含一条 finding（可为 P3 结论性 finding 表示已核查判定不影响），缺则拒收——与保留的 `REQ-16/AC-23` 对齐。 |
| `AGY_EXEC_ARGS_UNCHECKED` | `AC-194` 的 c3 增加 argv 核对：`--print`、`--output-format stream-json`、`--model/--effort` 与命中配置组一致。 |
| `CUSTOM_CLI_CONFIG_GAP` | `AC-194` 的 c1 增加：custom-cli argv 模板从临时 `agents.json` 读取，只改配置即换命令。 |
| `TEST_HOME_ISOLATION`（P2） | `AC-193` 的 c1 增加「未预设 `CODIST_HOME` 的默认测试入口自动注入临时目录，不读写真实主目录」。 |
| `REVISION_SUMMARY_OMISSION`（P3） | rev37 版本记录补列 `AC-167`。 |

## 要求

1. 逐条验上表 7 条；特别看 `REQ-143` 加句后有没有与 `REQ-148`/`REQ-06`/`AC-167` 再冲突，以及 `REQ-143` 是否已压到 300 字上限（它现在正好 300，若你认为这句牺牲了别的硬条款，指出来）。
2. 全量四组复核：A 需求覆盖忠实（11 锚点逐条有无未落地的硬条款）、B 老 REQ/AC 保护（除 6 REQ + 7 AC 外逐字节不变）、C 契约自洽可判（12 条新 REQ ≤300、新 AC 都有确定目标）、D 反过度工程。
3. 判据可复核：P1 必须指到「锚点里哪一句硬条款没有对应判据/验收」或「PRD 内部两句矛盾」；指不到只能 P2/P3 或不提。

## 输出格式（**只输出一个 JSON 对象**）

```json
{
  "conclusion": "pass | pass-with-notes | fail",
  "brief": "≤300 字：7 条逐条结论 + 四组复核结论",
  "findings": [
    {"severity":"P0|P1|P2|P3","code":"短语码","path":"REQ/AC 或锚点","message":"...","fix":"..."}
  ]
}
```

口径：任一 P0/P1 → `fail`；仅 P2/P3 → `pass-with-notes`；全 0 → `pass`。
