# M7B T6B：技能同步、教学/收口记录与六份任务收据（只写文档，不碰架构与账本）

仓库 `F:\codist`，`HEAD = 065da6a`。M7B 的 T0–T5 已全部提交（`62c84c8` T0、`11e531f` T1、`2f0fba7`+`e672b80` T2/T3、`9052ecb` T4、`1aaad43` T5）。

**这轮你只做文档侧**：`arch/**`、`ledger/**`、`reviews/**`、`prd/**`、`drawings/**` 一律不许改，`git` 任何写操作都不许（提交由督导做）。架构 rev28 的转正、影响面记录、`plan --write`、`closure confirm` 由督导执行。

## 先读

- 设计 `docs/M7B-IMPACT-ALIGNMENT-DESIGN.md` §3 任务 `T6`（242–262 行）与 §2。
- 上一里程碑样例：`docs/teaching/M7.json`、`docs/closure/M7.json`（照结构写 M7B）。
- 现有技能：`skills/codist-drawing/SKILL.md`、`skills/codist-review/SKILL.md`、`docs/WORKER.md`。
- 各任务证据：`dispatch/M7B/T0|T1|T2|T3|T4|T5*/report.md`、`dispatch/M7B/OPS-LOG.md`。

## 交付

1. **技能同步**（`skills/codist-drawing/SKILL.md`、`skills/codist-review/SKILL.md`、`docs/WORKER.md`）：
   - 新增 `codist.impact_cone`（`record`/`check`，`impact@2` 的 `cone.inputs[]` 语义）；
   - `kind: "align"` 任务与 `declarations.retires[]` 四种谓词（`absent_symbol`/`absent_literal`/`absent_file`/`additive_only`）；
   - 老图 `amend` 的 `legacy_schema` 显式入口；
   - 双锚例外格式 `M<N>@YYYY-MM-DD`（只对绑 `arch_rev` 的三张 ARCH 侧例外表）。
   - 只写**可执行的操作事实**（命令、字段名、判定顺序），不抄设计散文、不新增抽象层。`python -m codist.doctor` 必须无 `SKILL_DRIFT`。
2. **教学记录 `docs/teaching/M7B.json`**：按设计 §T6 原文写死——
   `rerun.run_id = "RUN10B"`、`wall_hits = 3`、`baseline = false`、`previous_run = "RUN10"`、`previous_hits = 2`、`record.path = "dispatch/RUN10B/run.json"`（sha256 按实际文件算）；`debt` 增一条 `M7B-NO-COLDSTART`：`owner="operator"`、`due="2026-12-31"`、`status="waived"`、`waiver.authorization="operator@2026-11-21:M7B-no-coldstart"`、`waiver.expires_at="2026-12-31T23:59:59+08:00"`、`reason="操作员明确不在 M7B 新跑冷启动；复用 RUN10B，不伪造新 run"`。
   **不得**伪造新的冷启动 run，也**不得**把 RUN10B 冒充成 M7B 新代码的冷启动。
3. **收口记录 `docs/closure/M7B.json`**：先跑 `python -m codist.closure check --milestone M7B` 看它要求什么形状（参考 `docs/closure/M7.json`），按当前真实状态写；六条任务与十二条 AC 的证据只写**能在仓库里指到**的文件/命令，不写「计划中」。
4. **六份任务收据** `dispatch/DRW-0022/T01/receipt.md` … `T06/receipt.md`：每份写「任务目标 / 交付文件 / 验收命令与退出码 / 评审轮次与结论 / 提交哈希 / 已知限制」。T6 那份写「待督导执行 `arch register` + `closure confirm`」，不要写成已完成。
5. **`docs/TODO.md`**：把 M7B 六个 `[ ]` 改成 `[x]`（T6 待督导收口后改，可先留 `[ ]`），补一句 Rev5 定稿说明（设计文档已是 Rev5）。**不要**动本文件里其他既有改动。
6. **`docs/PROGRESS.md`** 由 `plan --write` 生成，你不用手写。

## 验收（实跑，贴退出码）

解释器 `C:\Users\cui\AppData\Local\Programs\Python\Python312\python.exe`，`$env:PYTHONPATH='src'`：

- `python -m codist.doctor` → 0，且无 `SKILL_DRIFT`
- `python -m unittest tests.test_skill_tutorial_matches_tool tests.test_code_capability_trace tests.test_doctor_*` → 0（拿不准测试名就先 `--list` 或看文件）
- `python -m codist.plan --check` → 0
- `python -m codist.closure check --milestone M7B` → 贴输出（允许因 T6 未注册而未全绿，但必须逐条说明剩哪几条、为什么归督导）

## 硬约束

- 只写：`skills/codist-drawing/SKILL.md`、`skills/codist-review/SKILL.md`、`docs/WORKER.md`、`docs/teaching/M7B.json`、`docs/closure/M7B.json`、`docs/TODO.md`（M7B 段）、`dispatch/DRW-0022/T01..T06/receipt.md`、`dispatch/M7B/T6B/**`。
- 不改代码、不改测试、不改 `arch/**`/`ledger/**`/`reviews/**`/`prd/**`/`drawings/**`、不提交 Git。
- 不做与上述无关的重构；文档结论先行、中文、表格不超过两屏。
- 完成后写 `dispatch/M7B/T6B/report.md`：改了什么文件、每条验收命令的退出码、`closure check` 剩余缺口逐条归因。

## 评审

本轮文档改动由督导合并后统一评审，你**不需要**发起 astra 评审。
