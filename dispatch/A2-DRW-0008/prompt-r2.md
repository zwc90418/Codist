# A2-2（第二轮）：DRW-0008 迁 `codist/drawing@7`（rev5）+ 真证据

你是施工 worker，走 codex 通道。仓库根 `<repo>`（当前工作目录），Python 用 `python`，`PYTHONPATH=src`。
stderr 噪音可忽略；判断以退出码与证据文件为准。

## 背景与授权

- `drawings/DRW-0008.md` 是 `codist/drawing@5` **rev4**（M2，pin PRD **rev17**，无 ARCH pin），已注册。
- 账本 **seq281** 已有 `operator.override`（`scope={drawing_id:"DRW-0008", revision:5}`，
  `capability_ref=operator@2026-11-18T17:25+08:00:A2-old-drawings#milestone-override`），授权出 rev5。
- **上一轮你（同仓库的 A2-2）判 blocked**：审计出 AC-101/102/103/104 有多条分句没有机器门。
  那些门现在已经补齐并注册：**ARCH-0001 rev20（`codist/arch@4`，`arch_hash=77086050a68b881f74882ce34d0a94bc33c2c6adfd41a24aa1b0bbfb29287ddc`）**，
  新增的六道门见 `arch/ARCH-0001.md` 与 `dispatch/C4/receipt.md`。所以这一轮的前提变了：**门是真的**。
- 审计原文与结论仍在：`dispatch/A2-DRW-0008/audit.md`、`blocked.md`、`review-r1.md`。

## 不改验收语义

`scope.req_refs=[REQ-82,REQ-83,REQ-84,REQ-85]`、`scope.ac_refs=[AC-101,AC-102,AC-103,AC-104]`、
5 个任务的划分与 `must_not` 保持不变；只补 `@7` 要求的判据与证据，以及新的 pin：
- 顶层 `prd` → `{id:"PRD-0001", rev:33, hash:"133accf162259510c299b9aa6e9f53af3bc6e1b913310a0cb1197e83be9c29a5"}`
- `architecture.arch` → `{arch_id:"ARCH-0001", revision:20, hash:"77086050a68b881f74882ce34d0a94bc33c2c6adfd41a24aa1b0bbfb29287ddc"}`
- 每个任务 `traces.prd` 同步 rev33/hash。

## 逐分句映射（这轮的重点）

把 AC-101/102/103/104 的每个分句映射到**现在真实存在的门**，并在图纸里写成可执行的 `expect`：

| 分句 | 现在的门（写进 expect 的断言点） |
|---|---|
| AC-102.1 缺差距/缺退役日期拒 | `arch_contract` → `E_ARCH_GAP_MISSING` / `E_ARCH_GAP_INCOMPLETE`（`@4`） |
| AC-102.3 计划当现状拒 | `E_ARCH_PLAN_ONLY_CLAIM` / `E_ARCH_EVIDENCE_KIND`（路径绑定） |
| AC-102.4 假路径/行号越界拒 | `E_ARCH_EVIDENCE_UNKNOWN` / `E_ARCH_EVIDENCE_LINE` |
| AC-103.2 无优先级/无冲突规则拒 | `E_ARCH_DRIVER` / `E_ARCH_CONFLICT_RULE`（已接进 `check_block`） |
| AC-103.3 预算只告警 | `W_ARCH_BUDGET_UNCALIBRATED`（warn，不退 2） |
| AC-103.4 检查器读墙钟拒 | `E_ARCH_CLOCK_READ`（全包扫描 + 允许清单双向计数，见 `arch/clock-allowlist.json`） |
| AC-104.1 模块映射完整 | `E_ARCH_MODULE_UNMAPPED/DUPLICATE/MISSING_FILE/GHOST/UNREADABLE`（文件集双向差集） |
| AC-104.5 缺组件边界反例拒 | `E_ARCH_BOUNDARY_MISSING`（每个组件 `rejects` 非空） |
| AC-101.6 minimal 判据 | `E_ARCH_MODE` / `E_ARCH_MINIMAL_LIMIT` / `E_ARCH_MINIMAL_WAIVER`，并接到里程碑确认与图纸注册 |

**AC-104.3（检查器拿注入 ctx）仍未实现**：ARCH 的 `gaps` 里有 `G-3`（owner=supervisor，retire_at=M3）。
图纸里必须如实写成「当前由允许清单限期例外 + G-3 挂账，**不是**机器通过」，并在 `done_when.fail` /
`must_not` 里点名「不得把 AC-104.3 写成已绿」。**别替它编一个门。**

## 证据（必须真跑，落盘 `dispatch/A2-DRW-0008/run/`）

- `run/dryrun/<step-id>.out` + `run/dryrun/summary.json`（首行 `[cmd]`、末行 `[exit N]`）
- `run/negatives/<W-xx>.out` + `run/negatives/summary.json`：每条 wiring 负例的 `declared_code` 必须真的出现在输出里；
  负例要走**真实门**（临时根 + 坏 ARCH 块跑 `python -m codist.arch check`，或临时根里跑 `unittest` 断言具体码）
- `run/01-check-list.out`：`python -m codist.drawing check --stage list drawings/DRW-0008.md`（目标 0；
  唯一允许残留是 `E_PLACEHOLDER_MISSING`）
- `run/02-target-tests.out`：`python -m unittest tests.test_arch_schema tests.test_arch_register tests.test_arch_evidence tests.test_arch_drivers tests.test_arch_layers tests.test_arch_models_declared tests.test_arch_v4_gates`
- `run/03-audit-matrix.out`：AC-101..104 的**每个分句**一行：`分句 → 门 → 实测命令 → 退出码/码 → 证据文件`
- `run/04-plan-diff.out`：`python -m codist.plan --check`（草稿期预期非 0；记录真实输出与退出码，由督导在注册后复跑）

## 收据

- `dispatch/A2-DRW-0008/receipt.md`：覆盖 `@5→@7` 的每一类改动（pin / do-intent-expect / wiring 码 / 入口覆盖 /
  交付物回指 / AC 分句映射），每条给证据路径；单列「仍是挂账的分句」（AC-104.3）。
- `dispatch/A2-DRW-0008/report.md`：`STATUS: done|blocked`、各命令退出码、`drawing_hash`
  （按 `codist.drawing_schema.drawing_hash` 排除 `confirmation` 重算）、md 字节数/sha256、步数/接线数/入口数。
- `dispatch/DRW-0008/dry-run.md`：**追加** rev5 小节（现有前缀逐字保留），写每步命令、真实输出摘要、退出码、
  实测 `drawing_hash`。

## 硬规矩

- 只许写：`drawings/DRW-0008.md`、`dispatch/DRW-0008/dry-run.md`（只追加）、`tests/` 里为兑现判据所需的新增
  `tests/drw0008_rev5_probes.py`（不动既有断言）、`dispatch/A2-DRW-0008/**`。
- 不许写：`ledger/`、`prd/`、`arch/`、`reviews/`、其它 `drawings/`、`docs/PROGRESS.md`、`docs/TODO.md`、
  `src/`（生产代码已定稿；若你认定缺门，停下来写 `blocked.md` 指到行号）。
- 不许 Git 写；不许跑全量套件；不许注册（`--stage full`）；不许起 codex；不写 `confirmation`。
- 不许为了变绿删判据、放宽断言、把未验写成已验。
