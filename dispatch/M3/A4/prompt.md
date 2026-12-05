# A4 派工：ARCH-0001 rev3 + `arch@2` + register 前置

## 0 角色与目标

你是 codist 被督导派工的施工会话，**只做 A4 这一轮**。目标：把 ARCH 从“未注册的 rev2 / 42 模块”升成可注册的 rev3：
1. `arch/ARCH-0001.md` 升 **rev3**，schema 升 **`codist/arch@2`**，加 `prd{id,rev,hash}` 钉 PRD rev17；
2. `modules` 覆盖**现有 67 个 `src/codist/*.py` 模块 + M3 计划新增模块**（`flow` / `dispatch` / `evaluate` 等，按 M3 路线图），每个模块恰好一个组件 + 一个合法层；
3. `current_state` 只对**现状**给证据（file+line），目标态/差距/迁移切片/退役日期写清；
4. `arch_schema.py` 支持 `@2` 与 `prd` 必填；`arch check` exit 0；
5. 自己调 codex 只读 review 到无 P0/P1，写报告。**不要跑 `arch register`**（写账本由督导做）。

## 1 环境

- 仓库根 `<仓库根>`；先设 `$env:PYTHONPATH="<仓库根>\src"`。
- 必读：`arch/ARCH-0001.md`、`src/codist/arch_schema.py`、`arch_model.py`、`arch_evidence.py`、`arch_drivers.py`、`arch_ratchet.py`、`tests/test_arch_*.py`、`docs/HANDOFF-2026-11-04.md` §5-7、`dispatch/M3/ROADMAP-2026-11-04.md` A4/A5、`docs/TODO.md` §5-7/§133、`src/codist/*.py` 模块清单。

## 2 硬边界

- **不写 Git**；**不写账本**（不跑 `arch register`、`drawing check --stage full`、`closure confirm`、任何 `--write`）。
- **不改 `drawings/**`、`prd/**`、`reqdiscuss/**`**。
- 不改已有测试期望来“过”；不放宽 `arch` 检查器；不删组件/层/模块/证据。
- 只改 `arch/ARCH-0001.md`、`src/codist/arch_schema.py`（必要时 `arch_model/arch_evidence` 只读兼容）、`tests/test_arch_*.py`、`dispatch/M3/A4/**`。
- 不重启/停 DSH；不读凭据。

## 3 任务

### 3.1 `arch@2` 契约
- `arch_schema.SCHEMA` 升 `codist/arch@2`；`REQUIRED` 加 `prd`；校验 `prd` 形状 `{id,rev,hash}`（hash 必须等于 PRD rev17 的 `prd_hash`）。
- `arch register` 的 payload 已经读 `block.get("prd")`，保持；`arch check` 必须能验证。
- 保持 `@1` 只读兼容（读旧块不报 schema 错）；新注册必须 `@2`。
- 测试：`@2` 正例、缺 `prd`、错 hash、`@1` 只读兼容、`@3` 拒绝。

### 3.2 ARCH-0001 rev3
- 标题/status 改“rev3（待注册）”，`revision: 3`，`schema: codist/arch@2`，`prd` 钉 PRD-0001 rev17（hash `fbf19548…`）。
- `components` / `layers` 保持 13 / 6（或按现有正文合理调整）；`modules` 覆盖 `src/codist/*.py` 全部 67 个模块，逐一 `component` + `layer`，不得重复/漏。
- M3 计划模块（按 `ROADMAP` B2–B5）：至少 `flow`、`dispatch`、`evaluate`；如 `note`/`task` 状态机需要独立模块，一并列；这些是**目标态模块**，不需要现状证据。
- `current_state` 只对现状给 `evidence[{path,line}]`；证据必须真实存在、行号不越界；补目标态/现状差距/迁移切片/退役/owner。
- `drivers` / `adrs` / `ratchet` 保持并更新到 rev3；不删已有 ADR。
- 跑 `py -m codist.arch check arch/ARCH-0001.md` 必须 exit 0；再跑一次确认确定性（同输入同输出）。

### 3.3 codex review（必须）
写 `dispatch/M3/A4/codex-task.md`，用：

```powershell
Get-Content dispatch/M3/A4/codex-task.md -Raw -Encoding UTF8 | codex exec -m gpt-6-astra -c model_reasoning_effort="high" -s read-only -C <仓库根> -o dispatch/M3/A4/codex.md -
```

模型 `gpt-6-astra`、强度 `high`，不是 `gpt-6-astra-high`。让 codex 只读评审：67+M3 模块是否全覆盖、组件/层映射是否合理、`prd` pin 是否正确、`current_state` 证据是否真实、`arch@2` 是否保持 `@1` 兼容、有没有靠删/放宽过关。有 findings 就改，重复到无 P0/P1（目标无 findings）。`.err` 不是结论。

### 3.4 报告
写 `dispatch/M3/A4/report.md`：
- 结论；`arch check` exit code；模块数（现状/M3 计划/总）、组件/层数、`current_state` 证据数；
- 改了哪些文件；codex P0/P1/P2 与处置；
- 全量测试 `Ran ... / OK`；
- `git status --porcelain` 实际输出（不得有 drawings/prd/reqdiscuss/ledger 改动）；
- 督导注册步骤：`py -m codist.arch register arch/ARCH-0001.md` 的预期事件与 payload。

完成后结束本轮，等督导确认；不要派下一轮、不要写 Git/账本。

## 4 验收

1. `py -m codist.arch check arch/ARCH-0001.md` exit 0。
2. `py -m unittest discover -s tests -t .` OK。
3. `dispatch/M3/A4/{report.md,codex.md,codex-task.md}` 齐全。
4. 无 Git/账本/`drawings/**`/`prd/**`/`reqdiscuss/**` 改动。
