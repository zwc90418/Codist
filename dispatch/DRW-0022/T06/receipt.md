# DRW-0022/T06 任务收据：转正、技能同步与收口（全量 REQ-153..157 / AC-179..183）

**状态：`pending`（T6B 文档侧已完成；待督导执行 `arch register` + `closure confirm`，当前不得视为已完成）**

## 1. 任务目标

- **T6B（本轮文档侧，已完成）**：同步 `skills/codist-drawing/SKILL.md`、`skills/codist-review/SKILL.md`、`docs/WORKER.md`（零 `SKILL_DRIFT`）；落盘 `docs/teaching/M7B.json`（复用 `RUN10B` + `M7B-NO-COLDSTART` 操作员豁免债，教学门 0 缺口）、`docs/closure/M7B.json` 当前态收口记录、`docs/TODO.md` M7B 段（T0–T5 勾 `[x]`、T6 留 `[ ]` + Rev5 定稿说明）与 `dispatch/DRW-0022/T01..T06/receipt.md` 六份收据；
- **督导侧（待完成收口）**：确认 `ARCH rev28` 注册与棘轮基线、处置 `closure check` 剩余 6 条非文档缺口（`GateLiveness` 30s 超时 4 条、`unittest discover` 600s 超时 1 条、`T06/C-19` 自指跳过 1 条）、核销 `reviews/REVIEW-DEBT.json` 中 `DRW-0022` 占位债与临时 grant、运行 `plan --write` 与 `closure confirm --milestone M7B`。

## 2. 交付文件（T6B 文档侧）

- 技能与操作指南：`skills/codist-drawing/SKILL.md`（176/200 行）、`skills/codist-review/SKILL.md`（144/200 行）、`docs/WORKER.md`（160 行，保留 M7 行 148–150）；
- 教学与收口记录：`docs/teaching/M7B.json`（`teaching.closure_gaps` = `[]`）、`docs/closure/M7B.json`（`status: "pending_confirm"` / `not_an_event: true`，含 67 条实跑证据）；
- 待办与收据：`docs/TODO.md`（仅改 M7B 段）、`dispatch/DRW-0022/T01..T06/receipt.md`、`dispatch/M7B/T6B/report.md`、`dispatch/M7B/T6B/closure-check.{json,err,exit}`；
- **未触碰（归督导）**：`arch/**`、`ledger/**`、`reviews/**`、`prd/**`、`drawings/**`、`docs/PROGRESS.md`、`src/**`、`tests/**`，零 Git 写操作。

## 3. 验收命令与退出码（T6B 实跑）

解释器 `C:\Users\cui\AppData\Local\Programs\Python\Python312\python.exe`，`PYTHONPATH=src`：

| 命令 | 退出码 | 结果摘要 |
|---|---:|---|
| `{python} -m codist.doctor` | **0** | 5 项全 ok（3.12.9 / 0.1.0 / repo ok / credentials set / host ok） |
| `{python} -m codist.doctor --skills` | **0** | 5 片 + 1 路由均在行数上限内，41 条 `{python} -m codist.*` 引用全支持，0 `SKILL_DRIFT` |
| `{python} -m unittest tests.test_skill_tutorial_matches_tool tests.test_code_capability_trace tests.test_doctor tests.test_skills_inventory tests.test_worker_contract.Docs` | **0** | `Ran 134 tests in 24.025s / OK` |
| `{python} -m codist.plan --check` | **0** | `docs\PROGRESS.md 与派生结果一致` |
| `{python} -m codist.closure check --milestone M7B --json` | **2** | L0=0 缺口（教学门 0 缺口、债务表 0 缺口、impact hold 0 缺口）；L1 共 11 缺口，其中 5 条因督导并行迁回 `rev35__rev26` 后实测已转绿（`impact_cone check --pair` 与 `ImpactCone.test_c1` 均退 0），剩余 6 条全归督导侧（见 §6 与 `dispatch/M7B/T6B/report.md`） |

## 4. 评审轮次与结论

- 按派工单，本轮 T6B 文档改动不单独发起 `astra` 评审，由督导合并后统一组织评审。

## 5. 提交哈希

- **未提交**（本轮禁写 Git；基线 `HEAD = 065da6a`，待督导合并并提交）。

## 6. 已知限制与待督导收口项

- **待督导完成 `arch register` + `closure confirm`**，当前不可将 T06 记为已完成；
- **`closure check --milestone M7B` 剩余 6 条归督导侧缺口**（均不在 T6B 写集）：
  1. `AC-181/c5`、`DRW-0022/T05/C-01`、`DRW-0022/T05/C-02`、`DRW-0022/T06/C-07`：`src/codist/closure.py:36` 的 `EVIDENCE_TIMEOUT=30s` 截断单类耗时 ~68s 的 `GateLiveness`（独立运行全绿）；
  2. `DRW-0022/T06/C-10`：`SUITE_TIMEOUT=600s` 截断整仓 `unittest discover`（全量 3,454 tests 实跑 ~1,132s）；
  3. `DRW-0022/T06/C-19`：`DRW-0022` 把无 `--root` 的 `codist.closure check --milestone M7B` 写入证据，触发自指跳过（`self_skipped: true`）；
- **教学债**：`docs/teaching/M7B.json` 按操作员授权（`operator@2026-11-21:M7B-no-coldstart`）复用 `RUN10B` 并挂 `M7B-NO-COLDSTART` 豁免债（到期 `2026-12-31`），不伪造新冷启动 run。
