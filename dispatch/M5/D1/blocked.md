# DRW-0015 施工前阻塞（rev1）

**结论：BLOCKED。** 候选图纸本身的机器块、任务拆分、AC 静态绑定、模块/层/pin/wiring/入口、
干跑记录在临时副本里都过了；候选按督导补正**不写 `confirmation`**（签名是督导权限）。
但 `drawing check --stage list` 仍被两个图外前置阻断；`--stage full` 额外报
`E_CONFIRMATION_MISSING` 是预期，不是图内容失败。本图不写 stub、不伪造评审、不改 AC、
不写真实账本。

## 1 `E_DECISION_MISSING`：PRD-0001 rev21 首图评审记录不存在

副本严格校验的实际输出（`--stage list` 与 `--no-strict` 都有这一条）：

```text
E_DECISION_MISSING /prd: REQ-78/79/80/81：PRD-0001 rev21 还没有任何已注册图钉它，
但没有独立评审记录 reviews/PRD-0001.rev21.review.json；缺记录不得注册
```

`src/codist/prd_revision.py#review_gate` 的规则是：该 PRD 版本还没有任何**已注册图**钉它时，
必须有 `reviews/<PRD>.rev<n>.review.json`；`reviews/PRD-0001.rev21.placeholder.json`
只在 `prd.registered` seq 早于 ARCH adoption 时被 `_m4_placeholder_waiver` 接受，rev21
是 adoption 之后注册的，不接受占位。造一份 review.json 就等于伪造 REQ-78/79/80/81 的
独立抽取记录；本图不这么做。

**需要督导裁决**：补一份真实的 `reviews/PRD-0001.rev21.review.json`，或在注册路径上
裁定该首图评审记录的承接方式。记录补齐前，严格 `full` 不应注册。

## 2 `E_AC_UNREACHABLE`：AC-49 的实现模块尚未交付

```text
E_AC_UNREACHABLE /acceptance/48/verify/cmd: AC-49 的 `-m codist.next`
解析不到 src/codist/next.py
```

这是本轮“只出图、不写实现”的直接结果：`src/codist/next.py` 不存在，AC-49 的
`{python} -m codist.next` 在严格门里不可达。写一个 stub 会让严格门变绿，但那正是派工单
禁止的“为 AC 消红灯写 stub”。**需要督导裁决**：是否允许把 T01 的实现与图纸同轮落地；
在实现落地前，严格 `--stage list/full` 不可能为 0。

## 3 待督导签名

- 候选 `drawing_hash` 前 8 位：`2b5041d9`。
- 候选没有 `confirmation`；督导复核后在真实仓库签名并跑 `--stage full`。

## 4 已做 / 未做

已做（临时副本，不写真实账本）：

- 候选复制为 `drawings/DRW-0015.md`，补了匹配 `drawing_hash` 的
  `reviews/DRW-0015.rev1.placeholder.json`；
- `{python} -m codist.drawing check --stage list --no-strict drawings/DRW-0015.md`
  只剩上面的 `E_DECISION_MISSING`；
- `{python} -m codist.drawing audit --no-strict drawings/DRW-0015.md --root .`
  **pass，0 findings**；
- 真实仓库 `prd check` 0 + 11 条既有 `E_AC_UNREACHABLE` warning、`arch check` 0、
  `milestones check` 0、`plan --check` 0、`ledger verify --full` 0、全量离线
  2147 tests OK；真实账本仍 183。

codex 四轮只读评审：r1 P0/P1/P2=0/7/2，r2=0/5/1，r3=0/2/1，r4=0/1/1（BLOCKED）。
r4 唯一 P1 是“派工骨架要求 T01 同时拥有 next+next_model、纯函数在 next_model”与
“单一模块属主”冲突；图内没有不伪造、不恢复双属主的解除路径，故仍需督导裁决。

未做：

- 没有 `--stage full` 成功注册；没有 `drawing.validated` seq 可记；
- 没有写真实 `ledger/`，没有 `git add/commit`，没有注册，没有跑 `claims init --write`
  真实仓；
- 没有伪造 PRD rev21 评审记录、没有写 `src/**` stub、没有改 PRD 的 AC。
