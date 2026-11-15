# PRD 首图评审门（`prd_revision.review_gate`）认 `codist/review@2`

你是本仓施工 worker。只做一件事：让 `py -m codist.drawing check drawings/DRW-00XX.md` 里那条 PRD 首图评审门接受 `@2` 报告，并用**机器可核的等价判据**替代 legacy 模板段。**不要问我问题**。

## 已复现的事实

`drawing check` 对新图报 8 条 block（`dispatch/DRW-0021/blocked.md` 有原文）：

```
E_DECISION_INCOMPLETE /review/artifact
E_DECISION_MISSING /atomicity
E_DECISION_MISSING /architecture
E_DECISION_MISSING /architecture_novice
E_DECISION_MISSING /capabilities
E_DECISION_MISSING /reviewer/read_prd
E_DECISION_MISSING /reviewer/read_first_extraction
E_DECISION_MISSING /blind_extraction
```

成因：`src/codist/prd_revision.py::review_gate`（REQ-81：PRD 的第一张图必须有独立评审记录）只认 legacy 形状（顶层 `artifact` + `/atomicity` 等段），而 `reviews/PRD-0001.rev33.review.json` 是 `codist/review@2`（`input.artifact` + `coverage`）。PRD rev33 与 rev32 内容逐字相同，只在 `revision`/`confirmation` 上有差别。

## 要做的改动

1. `review_gate` 读到 `@2` 报告时（`schema == review_schema.SCHEMA`）：
   - 用 `review_checks.gates(root, report=..., artifact=<本次图纸 pin 的 PRD 版本> , required_pins=[])` 或等价的**同一处判定**核 `conclusion`（只接受 `review_schema.PASSING_CONCLUSIONS`）；
   - 用报告的 `coverage.req_refs` / `coverage.ac_refs` **逐项覆盖**该 PRD revision 的全部 REQ 与 AC（从已注册 PRD 机器块读出来，不读工作稿）——这就是 legacy `/blind_extraction` 的机器等价物：评审者独立列出的覆盖必须完整；
   - `coverage` 缺项、`conclusion` 非 pass、报告绑的 `input.artifact` 不是这个 PRD revision/字节 → 保持 block，并给出可执行 fix；
   - `artifact` 的 `sha256`/`bytes_len` 仍按当前 `prd/PRD-0001.md` 字节核（`@2` 的绑定口径）。
2. legacy 形状的记录**保持原路径原判定**，历史 PRD 版本不因此判红。
3. 不许放宽：不许把 8 条改成 warn，不许在失败时返回空列表。
4. 顺带把该门的 fix 文案写清两条路：补 `@2` 覆盖，或补 legacy 记录。

## 测试（必须真跑；放 `tests/test_prd_first_picture_gate.py`）

临时根 + 假 registry/ledger，不碰真实 `ledger/`、`prd/`、`reviews/`、`drawings/`：

- t1 新 PRD 版本未注册图 pin 它 + `@2` pass 且 coverage 覆盖全部 REQ/AC → 门放行。
- t2 同 t1 但 coverage 少一条 REQ → 拒绝，码仍是 `E_DECISION_INCOMPLETE`/`E_DECISION_MISSING` 家族（不许新造码）。
- t3 `@2` 的 `conclusion=fail` → 拒绝。
- t4 `@2` 的 `input.artifact.sha256` 与该 PRD 字节不符 → 拒绝。
- t5 legacy 记录形状 → 行为与现在一致（放行/拒绝各一例）。
- t6 已有已注册图钉住该 PRD 版本 → 整段跳过（既有行为不回归）。

## 验收命令

```bat
set PYTHONPATH=src
py -m unittest tests.test_prd_first_picture_gate
py -m unittest tests.test_drawing_check tests.test_drawing_relations tests.test_drawing_arch_pin
py -m unittest discover -s tests -t .
py -m codist.doctor --skills
```

全量失败逐条归因（仓库里有别人已经改过的 `src/`，如实写）。**不要**跑 `drawing check drawings/DRW-0020.md` / `DRW-0021.md` 去「验证通过」（那两张图由我验收）。

## 硬规矩

1. 只写 `src/codist/prd_revision.py`、`tests/test_prd_first_picture_gate.py`、`dispatch/FIX-PRDFIRST/**`。不 Git、不碰账本/注册表/制品。
2. 报告只在评审落盘后写（`report.md` 首行 `STATUS: done`）；否则只写 `blocked.md`。
3. **不许用 `ask_user_question`**：卡住写 `blocked.md` 然后停（夜间无人值守）。
4. 自评审：题目 `dispatch/FIX-PRDFIRST/review-task-r1.md`，`codex exec --skip-git-repo-check -m gpt-6-astra -c model_reasoning_effort="high" -s read-only -C F:\codist -o dispatch/FIX-PRDFIRST/codex-r1.md -`，P0/P1/P2 修完复审到归零。

## 回执

`report.md`：改了哪几行（file:line）、t1–t6 结果、全量套件 tests/失败数与归因、评审计数、legacy 兼容如何保持、明确没碰的目录与「没 Git」。
