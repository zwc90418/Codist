# M7B T6B 回执：技能同步、教学/收口记录与六份任务收据

**结论**：T6B 全部文档侧交付已完成并实跑验收。`codist.doctor`、`codist.doctor --skills`（0 `SKILL_DRIFT`）、定向 5 组 134 项单测、`codist.plan --check` 全部退出 **0**，`docs/teaching/M7B.json` 教学门 **0 缺口**。`codist.closure check --milestone M7B --json` 退出 **2**（L0 缺口 **0**；L1 采集 11 条缺口，其中 5 条在督导并行恢复 `rev35__rev26` 后已复测退 0，剩余 **6 条**全归督导侧处置）。本轮零禁区改动、零 Git 写操作。

---

## 1. 本轮改动文件清单（严格在允许写集内）

| 文件 | 变更 | 摘要 |
|---|---|---|
| `skills/codist-drawing/SKILL.md` | 修改（168 → 176 行，≤200） | 新增「M7B 对齐流、冲击锥与老图继承」（L118–124）：`codist.impact_cone`、`kind: align` 与 `declarations.retires` 四谓词、`legacy_schema`、在建 `planned` 模块 warning、三张 ARCH 例外表双锚 |
| `skills/codist-review/SKILL.md` | 修改（137 → 144 行，≤200） | 新增「M7B 冲击锥、切片 pin 与双锚债核对」（L133–138）：`slice_digest.verify_upstream_pin` 写死订阅集、`impact@2` 与 `second_order` 核对、`align`/`legacy_schema` 核对、三表双锚与收口债门 |
| `docs/WORKER.md` | 修改（152 → 160 行） | 在 `### M7 踩坑与复查行`（L148–150 未动）后新增 `### M7B 冲击锥、对齐流与双锚操作口径`（L152–157），保持原 12 个 `## ` 节结构不变（`test_worker_contract.Docs` 通过） |
| `docs/teaching/M7B.json` | 新建 | 按设计 §3 T6 写死：复用 `RUN10B`（`wall_hits=3`、`baseline=false`、`previous_run="RUN10"`、`previous_hits=2`、`dispatch/RUN10B/run.json` sha256=`628e76b876e3baae89cea0c32a2a5c2d1f733ee9f9c3c82efe798fb66aff4e15`）+ `M7B-NO-COLDSTART` 豁免债 + 3 份文档增量行号映射 |
| `docs/closure/M7B.json` | 新建 | `codist/closure@1` 当前态投影（`status="pending_confirm"`、`not_an_event=true`、`ledger_seq=null`），实录本次 `closure check --json` 全部 67 条实跑证据（43 任务证据 + 24 AC case）、真实摘要与 `task_receipts`，无「计划中」 |
| `docs/TODO.md` | 修改（仅 M7B 段 L1101–1111） | 更新标题/说明为 **Rev5 定稿**；T0–T5 六项改 `[x]` 并注提交哈希；T6 留 `[ ]` 待督导收口；文件其余既有改动未碰 |
| `dispatch/DRW-0022/T01..T06/receipt.md` | 新建（6 份） | 逐任务写明目标、交付文件、验收命令与退出码、评审轮次与结论、提交哈希、已知限制；T06 明确标 `pending`（待督导 `arch register` + `closure confirm`） |
| `dispatch/M7B/T6B/closure-check.{json,err,exit}` | 新建 | `closure check --milestone M7B --json` 原始实跑输出与退出码留证 |

- **禁区核验**：未修改 `arch/**`、`ledger/**`、`reviews/**`、`prd/**`、`drawings/**`、`docs/PROGRESS.md`、`src/**`、`tests/**`，未执行任何 Git 写操作。（`git status` 中出现的 `arch/**` / `ledger/current.jsonl` / `reviews/ARCH-0001.rev28.placeholder.json` / `src/codist/prd_revision.py` 改动属于并行运行的督导 T6A 侧，本轮未触碰。）

---

## 2. 验收命令与退出码（实跑）

解释器：`C:\Users\cui\AppData\Local\Programs\Python\Python312\python.exe`，`$env:PYTHONPATH='src'`：

| # | 命令 | 退出码 | 实跑结果摘要 |
|---|---|---:|---|
| 1 | `python -m codist.doctor` | **0** | `interpreter: ok (3.12.9)` / `package: ok (0.1.0)` / `repository: ok` / `credentials: set` / `host: ok` |
| 2 | `python -m codist.doctor --skills` | **0** | 5 片 + 1 路由均在行数上限内（`codist-drawing` 176/200、`codist-review` 144/200），41 条 `{python} -m codist.*` 引用全部被工具支持，**0 `SKILL_DRIFT`** |
| 3 | `python -m unittest tests.test_skill_tutorial_matches_tool tests.test_code_capability_trace tests.test_doctor tests.test_skills_inventory tests.test_worker_contract.Docs` | **0** | `Ran 134 tests in 24.025s / OK`（注：仓内 doctor 单测模块名为 `tests.test_doctor`，另补跑 `tests.test_skills_inventory` 与 `tests.test_worker_contract.Docs` 全绿） |
| 4 | `python -m codist.plan --check` | **0** | `docs\PROGRESS.md 与派生结果一致` |
| 5 | `teaching.closure_gaps(".", "M7B", now="2026-11-22T21:00:00+08:00")` | **0** | `TEACHING_GAPS: []`（`docs/teaching/M7B.json` 0 缺口） |
| 6 | `python -m codist.closure check --milestone M7B --json` | **2** | 见 §3（原始 JSON 存 `dispatch/M7B/T6B/closure-check.json`，`evidence_digest=07e4f067...`、`content_digest=7bb5a4d6...`） |
| 7 | 并行窗口后复测：`codist.impact_cone check --pair PRD-0001.rev35__ARCH-0001.rev26` 与 `unittest tests.test_impact_cone.ImpactCone.test_c1` | **0 / 0** | 督导恢复 `rev35__rev26` 记录后两条均转绿（`impact@2 校验通过` / `1 test OK`） |

---

## 3. `codist.closure check --milestone M7B` 输出与 11 条缺口逐条归因

- **总体计数**：L0 覆盖 **5 REQ / 5 AC**（0 缺口）；L1 任务证据 **43 条**（34 通过，含 6 条合法红转绿控制）、AC 证据 **5 条 / 24 case**（22 通过）；**L0 门禁全绿**（教学门 `M7B` 0 缺口、三表双锚 + `RUN-DEBT` + ARCH 完备性 0 缺口、`impact` 收口 hold 0 缺口、`review_debt` 收口门 0 缺口）。
- **T06 12 道终验实跑现状**：`C-09`（`doctor --skills`）、`C-11`（`prd`）、`C-12`（`sources`）、`C-13`（`claims --strict`）、`C-14`（`arch`）、`C-15`（`milestones`）、`C-16`（`impact`）、`C-17`（`impact_cone`）、`C-18`（`doctor`）、`C-20`（`plan --check`）、`C-21`（`portability --all`）、`C-22`（`ledger verify --full`）、`C-23`（`review_debt check`）全部退出 **0**。

| 组 | 缺口条目（共 11 条） | 实跑现象 | 根因与为什么归督导 | 当前状态 |
|---|---|---|---|---|
| **A（5 条）** | `AC-179/c1`、`DRW-0022/T03/C-02`、`DRW-0022/T03/C-03`、`DRW-0022/T04/C-03`、`DRW-0022/T06/C-05` | `ImpactCone.test_c1` 报 `FileNotFoundError`（exit 1）、`impact_cone check --pair PRD-0001.rev35__ARCH-0001.rev26` 报 `E_IMPACT_MISSING`（exit 2） | 跑 `closure check` 期间督导并行将 `arch/impacts/PRD-0001.rev35__ARCH-0001.rev26.json` 迁往 `_superseded/` 后又恢复；`arch/**` 在 T6B 禁区 | **已复测转绿**（验收 #7 两条均 exit 0；重跑 `closure check` 时该 5 条自动清零） |
| **B（4 条）** | `AC-181/c5`、`DRW-0022/T05/C-01`、`DRW-0022/T05/C-02`、`DRW-0022/T06/C-07` | `tests.test_gate_liveness.GateLiveness`（及 `test_c5`）无退出码（`actual_exit: null`） | `src/codist/closure.py:36` 的 `EVIDENCE_TIMEOUT = 30s` 仅对 `unittest discover` 放宽至 600s，而 `GateLiveness` 单类独立实跑需 ~68s（T5-FIX1 已证明 26/26 全绿）；`src/**`/`tests/**` 在 T6B 禁区 | **待督导处置**（调宽 `closure.py` 证据超时或压缩 `test_gate_liveness` 单类耗时） |
| **C（1 条）** | `DRW-0022/T06/C-10` | `{python} -m unittest discover -s tests -t .` 无退出码（`actual_exit: null`） | `src/codist/closure.py:39` 的 `SUITE_TIMEOUT = 600s` 小于当前 3,454 tests 全量实跑耗时（~1,132s）；`src/**` 在 T6B 禁区 | **待督导处置**（放宽 `SUITE_TIMEOUT` 或调整收口全量证据方式） |
| **D（1 条）** | `DRW-0022/T06/C-19` | `{python} -m codist.closure check --milestone M7B` 报 `self_skipped: true` | `drawings/DRW-0022.md` 把无 `--root` 的本里程碑 `closure check` 写入 `done_when.evidence`，命中 `closure.py:693-703` 自指拒绝规则；`drawings/**` 在 T6B 禁区 | **待督导处置**（在 `DRW-0022` 侧替换/修订该自指步骤，如改用夹具根 `--root tests/fixtures/...`） |

---

## 4. 督导下一步建议

1. 合并评审 T6B 文档改动（含 `docs/teaching/M7B.json` 与 `skills/` 同步）；
2. 处置上表 **B / C / D 共 6 条**非文档侧 `closure` 缺口，并确认 `ARCH rev28` 注册、影响面记录与 `reviews/REVIEW-DEBT.json`（`DRW-0022` 占位债）全部清零；
3. 运行 `codist.plan --write` 刷新 `docs/PROGRESS.md`，随后执行 `codist.closure confirm --milestone M7B` 写 `milestone.closed` 事件并覆盖正式 `docs/closure/M7B.json`，最后将 `docs/TODO.md` 中 T6 勾为 `[x]` 并提交。
