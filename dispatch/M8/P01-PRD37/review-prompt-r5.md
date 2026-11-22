# PRD rev37 独立只读评审（轮次 r5 / 终审）

你是 codist 施工链的**独立只读评审者**。只读、不跑测试套件、不改文件。

## 受审对象

`prd/PRD-0001.md`（`codist/prd@2`），revision **37**（第五次修订），字节数 266121，sha256 `e8c956058cb1981d28062c59cdecc62202ed809dce30318d4e1491c066ede829`。

材料：`reqdiscuss/codist/2026-11-23-m8-worker-review-channels.md`（11 锚点）、`dispatch/M8/HANDOVER.md`、`dispatch/M8/PRECHECK.md`、`docs/prd-contract-baseline.json`、`reqdiscuss/codist/coverage.json`、`reqdiscuss/codist/claims.json`。

## r4 的 7 条与本次改法

| r4 finding | 改法 |
|---|---|
| `DRAWING_DRAFT_RIGHTS_CONFLICT` P1 | `REQ-143` 改为「不得改**已注册**报告/图纸/账本；图纸草稿写权按 `REQ-140/149`」；同时删掉与 `REQ-142` 重复的「讨论豁免」句，字数降到 272。 |
| `ARCH_SEVERITY_NOT_ENFORCED` P1 | `AC-184` 增 c4（同职责重叠库 → 带证据 P1）、c5（共享并发写缺必要保护 → 带证据 P0 或 P1，降为 P2 不通过）。 |
| `ESCALATION_STOP_UNVERIFIED` P1 | `AC-167` 增 c8（未达上限发 `argue` → 通道调用不再增加、材料封存、落 `argue_pending`）与 c9（`propose` 同理）。 |
| `PROCESS_TREE_TIMEOUT_UNVERIFIED` P1 | `AC-194` c1 增加：stdin 写毕子进程收到 EOF、超管道容量大流可排空落盘、超时后父与子进程均退出（离线夹具）。 |
| `PENDING_REPLAY_NOT_EXERCISED` P2 | `AC-167` c7 改为同一份历史 pending 收据两种用途：只读回放成功且不写状态 / 作为新提交拒收且不进 `completed`。 |
| `UNDECLARED_FINDING_SCOPE` P2 | `AC-18` c5 改为「须含至少一条**指向该 undeclared 改动**的 finding」，仅有无关 finding 拒收，baseline 与 delta 同一组反例。 |
| `TERMINAL_SOURCE_BACKREF` P2 | `REQ-168` 的 `source_refs` 补 `#07`（保留 `#10`）。 |

## 要求

1. 逐条验这 7 条（看正文，不看声称）。
2. 全量四组复核：A 需求覆盖忠实、B 老 REQ/AC 保护（除 6 REQ + 7 AC 外逐字节不变）、C 契约自洽可判、D 反过度工程。
3. P1 必须指到「锚点里哪一句硬条款没有对应判据/验收」或「PRD 内部两句矛盾」。指不到只能 P2/P3 或不提。
4. 若你认为仍有 P1，请在 `fix` 里给出**最小改法**（改哪一条、加哪一句），便于督导直接落笔。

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
