# Codist 全量里程碑（M1–M10C）代码与架构审阅结论汇编

* **被审仓库**：`https://github.com/zwc90418/Codist`
* **审查基准**：`M1` 基于 `fcce8920`（`Merge M10 sync snapshot (#1)`）；`M2`–`M10C`（含 `M5B`、`M5C`、`M7B`）均基于最新 `main` 提交 `2246982d`（`Merge M10C foundation baseline (#2)`，`PRD-0001 rev53` · `ARCH-0001 rev74` · `arch/discipline.json` `M1 + R1–R22` · `arch/ratchet.json`）
* **审阅覆盖度**：`docs/plan.milestones.json` 全部 **15/15 个里程碑（100%）**
* **关联综合修复方案**：[`docs/MASTER-REMEDIATION-PLAN.md`](./MASTER-REMEDIATION-PLAN.md)（`FIX-01` ~ `FIX-28`）
* **云端原始分报告归档目录**：[Google Drive - Codist/codist](https://drive.google.com/drive/folders/1BMJUw5VSTjIed7Nel5GnfXeOxeFQma2P)

## 一、15 个里程碑五维审阅结论全景总表（累计 106 项发现）

| 里程碑 | 定位与核心范围 | 基准 Commit | 契约与图纸规模 | 实跑单测结果（CPython 3.12.16） | P0 | P1 | P2 | P3 | 合计 | 总体审阅结论 | 云端分报告原件 |
| :--- | :--- | :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :--- | :--- |
| **M1** | 地基与契约 | `fcce8920` | 32 REQ · 41 AC · `DRW-0001..0002` | 58 模块 / 950 例 -> **15F, 2E** | 2 | 4 | 4 | 1 | **11** | **不通过（真仓主门禁红灯 + 单读面/借壳回退）** | [M1 报告](https://docs.google.com/document/d/11ozy65KbYXiR9m5nq8aMCdAZL4ZgMQblF1t40MqlC0I/edit) |
| **M2** | 可执行性与收口 | `2246982d` | 24 REQ · 24 AC · `DRW-0003..0005, 0007..0010` | 45 模块 / 478 例 -> **1F** | 3 | 3 | 3 | 1 | **10** | **不通过（`M10 >= M7` 字典序漏洞 + `arch check` 红灯）** | [M2 报告](https://docs.google.com/document/d/1XC5t_1_k2z_wiXvpl1xo6qMxasf3rIeIlnDGVW-Q-48/edit) |
| **M3** | 施工闭环 | `2246982d` | 17 REQ · 20 AC · `DRW-0011..0013` | 23 模块 / 457 例 -> **5F** | 2 | 2 | 3 | 1 | **8** | **不通过（29 项新增公开能力未认领击穿 `AC-82`）** | [M3 报告](https://docs.google.com/document/d/1nKm3Y7RV_Gdi470w9iOAsQ9S-ZIZDiCYIVTPEfawAcY/edit) |
| **M4** | 设计链闭环与评审占位 | `2246982d` | 12 REQ · 17 AC · `DRW-0014` | 17 模块 / 242 例 -> **6F, 3E** | 3 | 2 | 1 | 1 | **7** | **不通过（真仓 `hold=True` + 8 图漏登债务刷屏）** | [M4 报告](https://docs.google.com/document/d/1LA-xEgIPOxoXCZt__ITIs1TS3KdLnJzY0-1DQwjzOP4/edit) |
| **M5** | 冷启动缺口修复 | `2246982d` | 7 REQ · 7 AC · `DRW-0015` | 22 模块 / 113 例 -> **2F** | 2 | 1 | 2 | 1 | **6** | **部分不通过（Python 3.12 缺 `setuptools` 阻塞安装证明）** | [M5 报告](https://docs.google.com/document/d/1YoglbqRS0ai1QVLqX2g5Af0QdTfxMNu3Fn1PIkKfPqE/edit) |
| **M5B** | 修复轮：图纸静态检查与契约格式 | `2246982d` | 7 REQ (`117..123`) · `DRW-0017` | 1 模块 / 58 例 -> **1F, 1E** | 0 | 3 | 1 | 0 | **4** | **有条件通过（存在 `DRW-0050` 孤儿快照与规则演进回归）** | [M5B 报告](https://docs.google.com/document/d/1kL7m3kQtqocrX2qBZc05Hho-QMmdjeZj9R95tIOmKRM/edit) |
| **M5C** | 图纸契约提升：误报规则与 `@7` 生效点 | `2246982d` | 3 REQ (`124..126`) · `DRW-0018` | 专属 61/61 全绿；交叉 `test_m5b_checks` **1F, 1E** | 0 | 2 | 2 | 0 | **4** | **基本通过（自身 61 例全绿，受后续全局债务与交叉回归连累）** | [M5C 报告](https://docs.google.com/document/d/1gDpABJKLV9jOBlRRT6y38vNaeleOXOov5BfntkrofXU/edit) |
| **M6** | 四类制品评审：工具、契约、门禁与通道 | `2246982d` | 30 REQ · 35 AC · `DRW-0016, 0019` | 12 模块 / 373 例 -> **8F, 1E** | 3 | 3 | 0 | 1 | **7** | **严重不通过（`review_channel.py` 存在 `exec()` + monkey-patch 对抗）** | [M6 报告](https://docs.google.com/document/d/1cyziHKVSQkLkT4XkRgxKpYTv6iou4BpIF_GSHn3kV2c/edit) |
| **M7** | Worker 运行时：四类 worker、三轴派发与收据 | `2246982d` | 13 REQ · 13 AC · `DRW-0020..0021` | 5 模块 / 218 例 -> **2F** | 2 | 2 | 1 | 1 | **6** | **不通过（`worker_receipt.py` 越界直开 `current.jsonl` + 2 项契约回归）** | [M7 报告](https://docs.google.com/document/d/1dm_HsS2STHEK-OWEhPO2NDVrEyIHMFNtsKoB4TVLk6c/edit) |
| **M7B** | 需求变更冲击锥与无自锁对齐流 | `2246982d` | 5 REQ (`153..157`) · `DRW-0022` | 8 模块 / 93 例 -> **11F**（3 模块全绿、5 模块红灯） | 2 | 3 | 1 | 0 | **6** | **不通过（已收口 `DRW-0022` 报 `E_LAYER_VIOLATION` + 能力基线失守）** | [M7B 报告](https://docs.google.com/document/d/1TJ31kI1vhg347yU6nRn7cByBzUgpJ3kspVTGbdBfmGo/edit) |
| **M8** | Worker 标准工具化与评审收口 | `2246982d` | 16 REQ · 18 AC · `DRW-0023, 0024, 0055` | 12 模块 / 153 例 -> **11F, 1S** | 2 | 3 | 1 | 0 | **6** | **不通过（6 份历史报告 SHA-256 失配 + Linux 通道适配缺陷）** | [M8 报告](https://docs.google.com/document/d/15zYLecMYJpuqIoaMPqqP_Zl5VhbkwRYoOHyqrS2w8S8/edit) |
| **M9** | 机器督导常驻运行时 | `2246982d` | 15 REQ · 17 AC · `DRW-0025..0047` (23 图) | 18 模块 -> **15 个导入崩溃 (23E, 1F)** | 3 | 3 | 0 | 1 | **7** | **全线瘫痪（缺 `supervisor_resume` 致督导 CLI 崩溃 + 3 `domain` 写盘）** | [M9 报告](https://docs.google.com/document/d/1MzdnT3PpWfOHc8XuORimzHd5WHjOo30lQU7g_C3vs40/edit) |
| **M10A** | 止血与解锁：发布卫生、预检、豁免与仪式化 | `2246982d` | 12 REQ · 12 AC · `DRW-0048, 0049, 0054, 0057, 0060` | 21 模块 / 248 例 -> **11F, 4E**（3 模块导入崩溃） | 3 | 3 | 2 | 0 | **8** | **不通过（事后挂靠未开工 `DRW-0060` + `grant` 冲突 + 豁免短路）** | [M10A 报告](https://docs.google.com/document/d/14eAauK2Q3l1xEfrCBlk1T2KkHwSdMyILBYFsIKUwtqs/edit) |
| **M10B** | 门禁说真话：钉 basis、红绿配对与文档评审桥 | `2246982d` | 10 REQ · `DRW-0056, 0058, 0059, 0061..0063` | 13 模块 / 240 例 -> **8F, 11E**（9 模块全绿） | 3 | 3 | 2 | 0 | **8** | **不通过（`DRW-0061..0063` 检查失败 + POSIX 文档评审 7F9E + `submit.py` 超棘轮）** | [M10B 报告](https://docs.google.com/document/d/1v9nLVF2D6TgkHBeEfhiS44muUavKOB8Y-_kR9GmV-yk/edit) |
| **M10C** | 收敛地基、通道与教学：单调账本与决策收件箱 | `2246982d` | 8 REQ · `DRW-0064`（其余 6 REQ 未出图） | 4 模块 -> **3 个导入崩溃 + `test_review_bridge` 2F** | 3 | 2 | 2 | 1 | **8** | **不通过（PR #2 裂脑致活动图 `DRW-0064` 自检失败，功能交付率 0%）** | [M10C 报告](https://docs.google.com/document/d/1yZm0hIp4ojnruDAPqn4J62_N4E1DX8_HW9TvJ4xJ8CA/edit) |
| **合计** | **全仓 15/15 里程碑首轮全覆盖** | — | **211 REQ 项次** | **235+ 套件实跑核验** | **33** | **39** | **25** | **9** | **106** | **主干需先执行 Wave 0/1 止血与清零后再推进 M10B/M10C 收口** | — |

## 二、分里程碑审阅结论与全量 106 项问题台账（M1–M10C）

### 2.1 M1：地基与契约（32 REQ · 41 AC · `DRW-0001..0002` · 基准 `fcce8920`）

* **总体审阅结论**：**不通过（2 P0 · 4 P1 · 4 P2 · 1 P3，共 11 项）**。M1 底层账本、讨论锚点、PRD/里程碑/图纸三段机器块、棘轮/分层/时钟守卫与 DSH 只读出口均已落地，但随 632 次提交演进出现单读面击穿、跨组件借壳逃避棘轮及真仓四道核心门禁（`portability`、`plan --check`、`prd_revision scan`、`closure check M1`）红灯阻塞；58 个测试模块（950 例）实跑 **15 Failure、2 Error**。
* **五维审查判定**：① **PRD/图纸对齐**：不通过（`REQ-05/26/37/47/50/54` 在 `HEAD` 失守，`REQ-27` 含死参数）；② **架构设计对齐**：不通过（`VerifiedLedgerReader` 错塞入 `spec-arch` 的 `ratchet_inputs.py`，`decision.py`/`prd_consistency.py` 直接读盘，`ledger_codes.py` 混入业务校验，3 个 `service` 内嵌 `argparse`）；③ **架构纪律（R1–R22）**：违反 `M1/R1/R2/R3/R4/R6/R16`；④ **代码与测试卫生**：Python 3.12 缺 `setuptools` 致安装单测跳过并击穿禁跳守卫；⑤ **实际运行阻塞**：2 项 P0 门禁崩溃/阻断。
* **M1 全量问题清单（11 项）**：
  1. **`M1-F01` [P0 | 运行阻塞 · `REQ-05/AC-09` -> `FIX-05`]**：`codist.portability check --all` 遇入库 UTF-16LE BOM 文件 `run/investigations/ch-full-suite.out` 在 `portability.py:263-266` 抛 `UnicodeDecodeError` 退 `3` 中断；排除 `run/` 后全仓仍爆出 **113 处未豁免违规**（55 `E_PORT_SECRET`、46 `E_PORT_PATH`、12 `E_PORT_HOSTNAME`，分布在 `reviews/*.json`、`supervisor.py:311`、`supervisor_adhoc.py:274`、`review_channel.py:26,813`、`DRW-0028` 等）。**修复**：移出 `run/` 跟踪文件并加 `.gitignore`；坏编码记为 `E_PORT_ENCODING (exit 2)` 继续扫描；脱敏清零 113 处泄漏。
  2. **`M1-F02` [P0 | 运行阻塞 · `REQ-26/37/50/AC-65` -> `FIX-03, FIX-06`]**：干净 `HEAD` 三道门禁同时退 `2`——`plan --check` 报 `E_PROGRESS_STALE`；`prd_revision scan` 因入库草稿 `drawings/DRW-0055.candidate*.md` 被 `prd_revision.py:133-142` 宽泛 `DRW-*.md` 当成新图报 `E_PRD_HASH_MISMATCH`；`closure check --milestone M1` 被后续 `DRW-0056` 未登评审债阻断并重复刷屏。**修复**：收紧正则为 `^DRW-\d{4}\.md$` 并删候选草稿，重跑 `plan --write`，去重并隔离历史收口复核。
  3. **`M1-F03` [P1 | 契约回归 · `REQ-54/AC-70` -> `FIX-09`]**：单删 `ledger/current.jsonl` 时，`ratchet_inputs.py:54-58` 见目录仅剩 `.lock`（且 `plan.py:136` 只读加锁自动建 `.lock`）静默 `return []`，使篡改阻断码 `E_SEGMENT_TAMPERED (exit 2)` 退化为 `E_LEDGER_EMPTY (exit 3)`，击穿 `test_plan_check_missing_segment_is_coded`。**修复**：`self.dir.exists()` 且缺 `current.jsonl` 默认报 `E_SEGMENT_TAMPERED`，只读 `--check` 不建锁目录。
  4. **`M1-F04` [P1 | 架构越界 · `ADR-001 / R1/R3/R6` -> `FIX-09, FIX-15`]**：为卡 `ledger_store.py` `422/423` 行棘轮，将 `VerifiedLedgerReader` 塞进 `spec-arch` 组件的 `ratchet_inputs.py:41-173` 由 `Ledger` 反向继承；且 `L130-146` 校验 `seq=1522`（`arch.module.provisional`）时越界强读 `arch/ARCH-0001.rev57.md`，脱离外部快照即报 `E_SEGMENT_TAMPERED` 击穿 `test_ledger_head` 等 3 模块。**修复**：迁回 `ledger_reader.py`（归属 `ledger/io`）并解耦账本自证与外部 `arch/` 文件检查。
  5. **`M1-F05` [P1 | 单读面违约 · `REQ-47/AC-63` -> `FIX-15`]**：`supervisor_bundle.py:216`、`supervisor_bundle_state.py:307,347,359` 及 3 处测试共 7 处未登记直引 `ledger/current.jsonl`，击穿 `test_plan_segments`。**修复**：在 `Ledger` 暴露正式状态/安全接口，严禁扩白名单掩盖。
  6. **`M1-F06` [P1 | Python 3.12 阻塞 · `REQ-49/AC-68` -> `FIX-11`]**：Python 3.12+ 标准库 `venv` 移除默认 `setuptools`，`test_install_clean_env.py:77-92` 离线 `--no-build-isolation` 必 `skipTest`，进而击穿 `test_negative_cli.py:163`（断言 `skipped == 0`）。**修复**：仓内内置约 40 行纯标准库 PEP 517/660 `_build_backend`。
  7. **`M1-F07` [P2 | 分层违规 · `Arc §3 / R2/R3/R4/R16` -> `FIX-16`]**：`decision.py:36,260,283,294` 与 `prd_consistency.py:7,144,274`（`domain`）直接读盘；`ledger_codes.py:5-7,42` 混入 `flow_model` 导入与 `validate_append_at`；3 个 `test_m10_*.py` 直接 `import codist.ledger`（`test_layers` 4F）；`arch_layers.py` 漏扫标准库 I/O。**修复**：I/O 上移 `io/service`，纯化 `ledger_codes.py`，`arch_layers` 禁 `domain` 标准库 I/O。
  8. **`M1-F08` [P2 | Service 边界 · `R4/R6` -> `FIX-13, FIX-17`]**：`milestones.py:31`、`prd_revision.py:30`、`scope_drift.py:14`（`service`）内嵌 `argparse`；`scope_drift.py:271` 错误写向 `stdout` 且无 `E_*` 码。**修复**：拆薄 `cli` 壳，错误统一写 `stderr` 带 `E_USAGE/E_INPUT`。
  9. **`M1-F09` [P2 | 死参数 · `REQ-27/AC-38` -> `FIX-13`]**：`dsh_bridge.py:341-372` 强制校验 `--title` 非空后在 `create_session()`（`L190-205`）中完全丢弃。**修复**：透传 `title` 至请求体或调整 CLI 契约并补单测。
  10. **`M1-F10` [P2 | 验收污染与跨平台 · `REQ-05/AC-06/08/66` -> `FIX-11, FIX-18`]**：`AC-06/64/66` 在活体真仓跑 `ledger rotate --force` 污染工作区；`AC-08` 无 `DSH_HOME` 退 `2`；`doctor.py:218` 写死 PowerShell `Copy-Item`；12 条 M1 `manual` AC 契约债 `2026-12-31` 到期。**修复**：写盘 AC 改指沙盒单测，`doctor` 按 `os.name` 分支，到期前转正契约债。
  11. **`M1-F11` [P3 | 测试硬编码 · `REQ-41/AC-57` -> `FIX-13`]**：`test_owner_handover.py:45-49,102-107` 硬编码 `drawing -> ('DRW-0022', 'T04')`，在 `DRW-0048/T02` 合法 `HANDOVER` 后报错。**修复**：从 `drawings/REGISTRY.json` 动态重放推导最终归属。
* **M1 修复优先级**：先清 `run/` 坏编码文件、`DRW-0055.candidate*` 与 `PROGRESS.md`（P0）→ 再修 `current.jsonl` 篡改漏判、`VerifiedLedgerReader` 归位、单读面与内置 PEP 517 后端（P1）→ 最后清 `domain` I/O、`service` CLI 壳与临期契约债（P2/P3）。

### 2.2 M2：可执行性与收口（24 REQ · 24 AC · `DRW-0003..0005, 0007..0010` · 基准 `2246982d`）

* **总体审阅结论**：**不通过（3 P0 · 3 P1 · 3 P2 · 1 P3，共 10 项）**。45 个单测模块（478 例）实跑 477 通过、1 失败（`test_artifact_closure`），但源码深审发现 `closure.py` 用字符串字典序 `milestone >= "M7"` 在 `M10+` 恒为 `False` 的高危生产漏洞，且 `arch check` 与 `closure check M2` 在 `HEAD` 均退 `2`。
* **五维审查判定**：① **PRD/图纸对齐**：不通过（`REQ-56/71/82/83/85/86/87/59` 存在失守或空转）；② **架构设计对齐**：不通过（分层裁判 `arch_layers.py`/`arch_model.py` 自身在 `domain` 直接读盘，`arch_cas`/`arch_truth` 零生产调用，`closure.py` `service` 内嵌 `argparse`）；③ **架构纪律**：违反 `R1/R2/R4/R6/R16`（10 个模块超 400 行合计 9,307 行，最大 `drawing_selfproof.py` 2,004 行）；④ **代码质量**：字典序比较里程碑号、空凭据误判 `ok`、`scaffold` 缺文件炸栈；⑤ **实际运行阻塞**：`arch check` 与 `closure check M2` 阻断。
* **M2 全量问题清单（10 项）**：
  1. **`M2-F01` [P0 | 高危逻辑缺陷 · `REQ-56/AC-72` -> `FIX-07`]**：`closure.py:1333`（`check`）与 `L1391`（`confirm`）写为 `now if milestone >= "M7" else None`；字符串字典序下 `"M10" >= "M7"` 为 **`False`**，使 `M10+` 里程碑收口静默丢弃 `now` 时效门禁。**修复**：改用数值解析 `_milestone_num(milestone) >= 7` 并补两位数里程碑单测。
  2. **`M2-F02` [P0 | 运行阻塞 · `REQ-82/83/85` -> `FIX-01`]**：`ARCH-0001 rev74` 将 `/modules/177`（`supervisor_resume`）与 `/modules/189`（`supervisor_recovery_projection`）标为 `existing`，但磁盘文件缺失，`codist.arch check arch/ARCH-0001.md` 报 2 条 `E_ARCH_MODULE_MISSING_FILE` 退 `2`。**修复**：补交缺失源码或回退为 `planned`，CI 强卡 `arch check`。
  3. **`M2-F03` [P0 | 运行阻塞 · `REQ-56/AC-72` -> `FIX-03`]**：`closure.py:1309-1333` 前置无条件调 `_review_debt_gate`，使已收口 `M2` 被 `DRW-0056` 阻断退 `2` 且重复刷屏。**修复**：去重输出并按历史收口闭包独立复核。
  4. **`M2-F04` [P1 | 架构空转 · `REQ-86/87` -> `FIX-16`]**：`arch_cas.py`（27L）与 `arch_truth.py`（34L）在 `src/codist/` 内生产调用者为 **0**，沦为单测孤岛。**修复**：接入注册提交真值路径或正式退役并迁移 `AC-105/106`。
  5. **`M2-F05` [P1 | 单测失败 · `REQ-71/AC-90` -> `FIX-13`]**：`drawing.py:1635` 拆离只读 `check` 与写盘 `register` 后，`test_artifact_closure.py:517,557` 仍跑 `check` 却断言 `.rev1.json` 落盘导致失败。**修复**：测试显式传 `command="register"` 验证告警不阻断注册。
  6. **`M2-F06` [P1 | 守卫违规 · `REQ-85 / R2/R16` -> `FIX-16`]**：`arch_layers.py:12,293,340` 与 `arch_model.py:10,63-64` 标为 `domain` 却直接调 `read_bytes`/`read_text`/`iterdir`。**修复**：文件读取上移至 `CheckContext` 注入纯内存数据。
  7. **`M2-F07` [P2 | 错误流违规 · `REQ-67 / R6` -> `FIX-13`]**：`scaffold.py:51,55` 缺文件直接抛未捕获 `FileNotFoundError`（退 `1`），`L59` 将 `E_SCAFFOLD` 打到 `stdout`，`L31-33` 将 `OSError` 误退 `2`。**修复**：捕获 I/O 与 JSON 异常写 `stderr` 退 `3`。
  8. **`M2-F08` [P2 | 边界缺陷 · `REQ-59/AC-75` -> `FIX-13`]**：`host_selfcheck.py:45-53` 将 0 字节空 `.credentials.yaml` 或纯注释文件误判为 `ok / credentials: set`。**修复**：要求 `mapping_shape()` 至少含 1 个有效非注释键值项。
  9. **`M2-F09` [P2 | 巨石与分层 · `R1/R4` -> `FIX-17`]**：10 个 M2 模块超 400 行（`drawing_selfproof` `2004L`、`closure` `1456L`、`checklist` `1222L`、`drawing_schema` `1011L`、`closure_model` `908L` 等），且 `closure.py`（`service`）内嵌 `argparse`。**修复**：抽离 `closure_cli.py` 并按规则域拆分 `drawing_selfproof.py`。
  10. **`M2-F10` [P3 | 临期契约债 -> `FIX-18`]**：`AC-55` 与 `AC-74,81,84,88,89,90,109` 共 10 条 PRD 债及 `DRW-0005/0007` 3 条 `--help` `RUN-DEBT` 于 `2026-12-31` 到期。**修复**：到期前拆为 `cases` 并替换为语义只读命令。
* **M2 修复优先级**：先修 `milestone >= "M7"` 字典序 Bug、`ARCH` 缺文件与历史收口阻断（P0）→ 再修 `test_artifact_closure`、`arch_layers` I/O 上移与 `arch_cas/truth` 接线（P1）→ 最后清 `scaffold`/`host_selfcheck`、巨石拆分与契约债（P2/P3）。

### 2.3 M3：施工闭环（17 REQ · 20 AC · `DRW-0011..0013` · 基准 `2246982d`）

* **总体审阅结论**：**不通过（2 P0 · 2 P1 · 3 P2 · 1 P3，共 8 项）**。23 个测试模块（457 例）实跑 452 通过、5 失败；5 项失败全在 `test_code_capability_trace`（`AC-82`），检出 38 项未入基线的新增公开 CLI/错误码（其中 29 项无任何 REQ/AC 认领）。
* **五维审查判定**：① **PRD/图纸对齐**：不通过（`REQ-63/AC-82` 能力反向认领棘轮失守，`REQ-10` 跨进程竞态，`REQ-68` 死开关）；② **架构设计对齐**：不通过（`dispatch`/`evaluate`/`prd_revision` 三个 `service` 内嵌 `argparse`，`domain` 新模块保持零 I/O）；③ **架构纪律**：违反 `R1/R4/R6`（12/16 模块超 400 行合计 11,452 行，退出码 `2/3` 混用）；④ **代码与并发质量**：`note.py` 缺跨进程文件锁；⑤ **实际运行阻塞**：`AC-82` 全红 + `closure check M3` 退 `2`。
* **M3 全量问题清单（8 项）**：
  1. **`M3-F01` [P0 | 能力棘轮失守 · `REQ-63/AC-82` -> `FIX-12`]**：`test_code_capability_trace` 5 项全败，相对冻结基线（`92a35bba... != 009ee5b0...`）移出 `cli:codist.arch#rebuild` 并新增 38 项未入基线能力（含 `grant` 17 项、`rebind` 6 项、`closure_debt` 4 项等），其中 **29 项无任何 REQ/AC 或 `infrastructure` 认领**（`E_DELIVERABLE_NO_REQ`）。**修复**：补齐真实图纸/REQ 认领（禁直接塞基线洗白）并更新冻结摘要。
  2. **`M3-F02` [P0 | 运行阻塞 -> `FIX-03`]**：已收口（`seq=165`）的 `closure check --milestone M3` 被 `DRW-0056` 重复债务告警阻断退 `2`。**修复**：同 `FIX-03`。
  3. **`M3-F03` [P1 | Service 边界 · `R4` -> `FIX-17`]**：`dispatch.py:14,754`（`791L`）、`evaluate.py:18,606`（`644L`）、`prd_revision.py:30`（`1491L`）三个 `service` 模块内嵌 `argparse` 与 `main()`。**修复**：抽离 `cli` 薄壳并在 `arch_layers` 拦 `service` 导入 `argparse`。
  4. **`M3-F04` [P1 | 退出码分裂 · `R6` -> `FIX-13`]**：`flow.py:35,259` 与 `dispatch.py:757,768` 将 `E_USAGE/E_FIELD_MISSING` 退 `2`；`flow.py:215,226` 将 `OSError` 退 `2` 无码；`evaluate.py:627` 将 `InputError` 退 `2` 无 `E_INPUT:` 前缀。**修复**：用法/输入/I/O 错误统一退 `3` 并带稳定 `E_*` 前缀。
  5. **`M3-F05` [P2 | 并发竞态 · `REQ-10/AC-15` -> `FIX-13`]**：`note.py:48-49,270,358` 仅用进程内 `threading.Lock/RLock` 保护 `inbox.wake.json`，多进程 `poll()`/`handoff()` 并发会丢更新。**修复**：加 `inbox/.lock` 跨进程文件锁。
  6. **`M3-F06` [P2 | 死开关 · `REQ-68/AC-87` -> `FIX-13`]**：`evaluate.py:618` 定义 `--json` 后在 `L619-640` 从未读取；`python -m codist.note --help` 静默退 `0` 空输出。**修复**：实现或清理 `--json`，明确 `codist.flow note` 唯一入口。
  7. **`M3-F07` [P2 | 巨石债 · `R1` -> `FIX-17`]**：12/16 模块超 400 行（`drawing.py` `1661L`、`prd_revision.py` `1491L`、`ledger_core.py` `1102L` 等合计 11,452 行）。**修复**：结合拆 CLI 壳先将 `dispatch`/`evaluate`/`drawing_graph`/`flow_model` 压回 400 行内。
  8. **`M3-F08` [P3 | 临期契约债 -> `FIX-18`]**：9 条 `manual` AC（`AC-11,14,15,44,50..53,56`，其中 8 条已有单测）+ 2 条双判据 AC（`AC-97,100`）共 11 条告警 `2026-12-31` 到期。**修复**：转正为自动化 `command`/`cases`。
* **M3 修复优先级**：先补 29 项未认领能力恢复 `AC-82` 与历史收口（P0）→ 再拆 `service` CLI 壳与统一 `R6` 退出码（P1）→ 最后补 `note.py` 文件锁、清死开关与契约债（P2/P3）。

### 2.4 M4：设计链闭环与评审占位（12 REQ · 17 AC · `DRW-0014` · 基准 `2246982d`）

* **总体审阅结论**：**不通过（3 P0 · 2 P1 · 1 P2 · 1 P3，共 7 项）**。17 个单测模块（242 例）实跑 **6 Failure、3 Error**；`impact check`、`review_debt check`、`closure check M4` 三道门禁全退 `2`，真仓处于 `hold=True` 冻结态，并定位出全仓 `DRW-0056` 刷屏与跨时区日期漂移根因。
* **五维审查判定**：① **PRD/图纸对齐**：不通过（`REQ-97/98/100/72` 与 `AC-91/117/119/120/123` 失守）；② **架构设计对齐**：不通过（`review_debt.py` `1985L` 与 `review_placeholder.py` `554L` 在 `service` 内嵌 `argparse`）；③ **架构纪律**：违反 `R1/R4/R6/R12`（13/17 模块超 400 行合计 13,562 行；跨时区 `today` 违 `R12`）；④ **代码质量**：`review_debt.py:1050` 未按图号去重；⑤ **实际运行阻塞**：`hold=True` 阻断后续设计演进。
* **M4 全量问题清单（7 项）**：
  1. **`M4-F01` [P0 | 影响面阻断 · `REQ-97/98` -> `FIX-02`]**：`arch/impacts/PRD-0001.rev53__ARCH-0001.rev74.json` 缺少候选下限要求的组件 `['ledger','review','supervisor']`、模块 `['ledger_store','review','supervisor_bundle','supervisor_recovery_projection']` 与图纸 `['DRW-0064']`，致 `codist.impact check --root .` 报 3 条 `E_IMPACT_PRD_FLOOR` 退 `2` 且 `hold=True`。**修复**：跑 `impact prd-candidates` 补齐下限解除 `hold`。
  2. **`M4-F02` [P0 | 债务漏登与刷屏 · `REQ-100/AC-123` -> `FIX-03`]**：`reviews/REVIEW-DEBT.json` 漏登 8 张已注册图（`DRW-0056, 0058..0064`）；且 `review_debt.py:1050-1055` 遍历 `(drawing_id, _revision)` 二元组未去重，单张多版本图重复报出 7–11+ 条 `E_REVIEW_DEBT_COVERAGE`（8 张图膨胀为 18 条报错）。**修复**：改为 `sorted({did for did, _rev in known["drawing"]})` 并补齐 8 张图记录。
  3. **`M4-F03` [P0 | 治理违约 · `REQ-72/AC-91` -> `FIX-06`]**：`test_artifact_review`（`L249`）失败，真仓历史 `PRD-0001 rev44` 记录确认人为 `'agent'` 而非 `'operator'`。**修复**：封堵 `agent` 确认入口并对 `rev44` 补录操作员正式追认。
  4. **`M4-F04` [P1 | 跨时区确定性 Bug · `REQ-98/AC-120` -> `FIX-07`]**：`test_arch_unblock` 6 子用例全败（3 `KeyError: 'ledger_head'` + 3 断言失败），暴露 `closure.py:1331` 写为 `arch_impact.clock_arg(now).date()` 漏掉 `.astimezone()`，同一 UTC 时刻跨时区算出不同 `today`。**修复**：统一调 `arch_impact.verdict_day(now, None)` 并更新测试桩。
  5. **`M4-F05` [P1 | Service 边界 · `R4` -> `FIX-17`]**：`review_debt.py`（`1985L`）与 `review_placeholder.py`（`554L`）标为 `service` 却内嵌 `argparse` 与 `main()`。**修复**：抽离薄 `cli` 壳并拆小巨石。
  6. **`M4-F06` [P2 | 巨石与退出码 · `R1/R6` -> `FIX-13, FIX-17`]**：13/17 模块超 400 行（含 `arch_impact.py` `1571L`、`drawing_arch_pin.py` `712L`、`impact.py` `613L`）；`impact`/`review_debt`/`review_placeholder` 对缺失参数或不存在 `--root` 均退 `2` 非 `3`。**修复**：前置校验 `root.is_dir()` 报 `E_INPUT (exit 3)`，拆小巨石模块。
  7. **`M4-F07` [P3 | 临期契约债 -> `FIX-18`]**：`AC-111`、`AC-120` 触发 `two_criteria` 契约债（`due=2026-12-31`）。**修复**：拆分为独立正向/负向 `cases`。
* **M4 修复优先级**：先补 `PRD rev53__ARCH rev74` 影响面解除 `hold`、修复 `review_debt.py:1050` 去重并追认 `PRD rev44`（P0）→ 再修跨时区 `today` 与 `service` CLI 壳（P1）→ 最后统一退出码与清契约债（P2/P3）。

### 2.5 M5：冷启动缺口修复（7 REQ · 7 AC · `DRW-0015` · 基准 `2246982d`）

* **总体审阅结论**：**部分不通过（2 P0 · 1 P1 · 2 P2 · 1 P3，共 6 项）**。M5 新模块分层纯度较佳（`impact_prd`/`next_model`/`prd_schema` 零 I/O，空目录冷启动 `init -> next --preflight` 顺畅），但 22 个测试模块（113 例）实跑 **2 Failure**（`test_cli_install` 与 `test_m5_gates`）。
* **五维审查判定**：① **PRD/图纸对齐**：部分不通过（`AC-128` 安装等价在 Python 3.12 必败，`codist` 顶层入口漏挂大量子命令）；② **架构设计对齐**：`next.py`（`637L`，`cli` 层）承载全仓采集并被 `scaffold.py` 跨 `cli` 导入；③ **架构纪律**：`codist init` 把 `E_INPUT` 退 `2` 且 `init`/`next` 缺 `--root`；④ **代码质量**：`bootstrap.py` 漏防同名目录与 Windows 保留名；⑤ **实际运行阻塞**：2 项门禁测试失败。
* **M5 全量问题清单（6 项）**：
  1. **`M5-F01` [P0 | Python 3.12 死锁 · `REQ-104/AC-128` -> `FIX-11`]**：`test_cli_install.py:85-90` 在裸 Python 3.12 `venv` 检测无 `setuptools` 时直接 `self.fail(...)`，无法证明控制台入口离线安装等价。**修复**：同 `FIX-11` 内置纯标准库 PEP 517 构建后端。
  2. **`M5-F02` [P0 | 总门禁红灯 -> `FIX-01, FIX-03`]**：`test_m5_gates.py:44` 因 `ARCH rev74` 缺 2 个 `existing` 模块失败，`closure check M5` 因 `DRW-0056` 退 `2`。**修复**：随 `FIX-01/FIX-03` 恢复。
  3. **`M5-F03` [P1 | 跨 CLI 导入 · `Arc §3 / R2/R4` -> `FIX-17, FIX-23`]**：`next.py`（`637L`，标 `cli`）内置重型 `collect_facts(root)` 并被同属 `cli` 的 `scaffold.py:15,25` 导入，且不支持 `--root`。**修复**：抽离 `next_service.py`（`service`）并为 `next` 补 `--root`。
  4. **`M5-F04` [P2 | 统一入口残缺 · `REQ-104 / R6` -> `FIX-23`]**：`entry_authority.FORWARD` 仅转 16 个模块，漏掉 `closure/flow/dispatch/scaffold/evaluate/supervisor/worker/grant/rebind` 等；`__main__.py:73-87` 中 `codist init` 缺 `--root` 且 `E_INPUT` 退 `2`。**修复**：挂齐全部施工链子命令，补 `--root` 并改退 `3`。
  5. **`M5-F05` [P2 | 边界防御 · `R1` -> `FIX-13, FIX-17`]**：`bootstrap.py:21,31,72` 未拦 `OWNERS.json` 同名目录、Windows 保留名（`CON/NUL`）与尾点名（`demo.`）；7/12 模块超 400 行。**修复**：补 `is_reserved()`、尾点与 `is_file()` 校验。
  6. **`M5-F06` [P3 | 写盘契约债 -> `FIX-18`]**：`AC-127,129,130` 在 PRD `verify.cmd` 直接写写盘 CLI（`due=2026-12-31`）。**修复**：改指 `test_init_idempotent`/`test_prd_confirm`/`test_claims_init_merge`。
* **M5 修复优先级**：先内置 PEP 517 后端并恢复 `ARCH`/债务门禁（P0）→ 再拆 `next_service.py` 补 `--root`（P1）→ 最后挂齐顶层子命令、加固 `bootstrap` 并清契约债（P2/P3）。

### 2.6 M5B：修复轮——图纸静态检查与契约格式（7 REQ: `117..123` · `DRW-0017` · 基准 `2246982d`）

* **总体审阅结论**：**有条件通过（0 P0 · 3 P1 · 1 P2 · 0 P3，共 4 项）**。`DRW-0017 rev1` 通过 `drawing check`，5 个关联模块无缺失、0 分号压缩、0 时钟违规、0 超棘轮；但 `test_m5b_checks`（58 例）出现 1 Failure + 1 Error，且已收口里程碑复核被后续全局债务阻断。
* **五维审查判定**：① **PRD/图纸对齐**：基本通过（`REQ-117` 旧正向用例与后续 M10B `E_STEP_RED_NOT_TEST` 冲突）；② **架构设计对齐**：通过；③ **架构纪律**：有隐患（`drawing_checks.py` `2358/2358` 与 `drawing_schema.py` `1011/1011` 0 余量贴顶）；④ **代码与测试卫生**：孤儿 `DRW-0050.rev*.json` 击穿兼容单测；⑤ **实际运行阻塞**：`closure check M5B` 退 `2` 且 `PROGRESS.md` 状态自相矛盾。
* **M5B 全量问题清单（4 项）**：
  1. **`M5B-P1-1` [P1 | 孤儿快照崩溃 -> `FIX-06`]**：`drawings/` 残留 `DRW-0050.rev*.json` 却无 `drawings/DRW-0050.md` 正本，致 `tests/test_m5b_checks.py:1663`（`test_latest_registered_drawings_are_not_backscanned`）抛 `FileNotFoundError`。**修复**：恢复 `DRW-0050.md` 或清理孤儿快照并加一一对应门禁。
  2. **`M5B-P1-2` [P1 | 规则演进冲突 · `REQ-117` -> `FIX-13`]**：`test_m5b_checks.py:373-376`（`test_red_edge_forged_by_command_comment_rejected`）用 CLI 命令作 `intent=red`，被后续 M10B 收紧规则报 `['E_STEP_RED_NOT_TEST', 'E_STEP_INTENT', 'E_STEP_INTENT', 'E_WIRING_UNWALKED']`。**修复**：更新正向对照组为真实测试命令并去重双倍 `E_STEP_INTENT`。
  3. **`M5B-P1-3` [P1 | 收口复核与进度矛盾 -> `FIX-03, FIX-06`]**：`M5B` 已于 `2026-11-09` 收口，但 `closure check --milestone M5B` 退 `2`（`DRW-0056` 刷屏 7 次），且 `docs/PROGRESS.md` 总表标 `M5B`“已收口”、图纸表却标 `DRW-0017`“1 个，全部未开工”。**修复**：隔离历史收口复核并让 `PROGRESS.md` 历史图纸继承里程碑终态。
  4. **`M5B-P2-1` [P2 | 0 余量巨石 · `R1` -> `FIX-17`]**：`drawing_checks.py`（`2358/2358`）与 `drawing_schema.py`（`1011/1011`）0 余量贴顶，`drawing_codes.py`（`739/746`）仅剩 7 行。**修复**：按静态规则域拆分模块并下调棘轮。
* **M5B 修复优先级**：先处理 `DRW-0050` 孤儿快照与 `test_m5b_checks` 回归、隔离历史收口与 `PROGRESS.md` 展示（P1）→ 再拆分 `drawing_checks.py` 巨石（P2）。

### 2.7 M5C：图纸契约提升——两条误报规则与 `@7` 生效点（3 REQ: `124..126` · `DRW-0018` · 基准 `2246982d`）

* **总体审阅结论**：**基本通过 / 存在后续演进连带回归（0 P0 · 2 P1 · 2 P2 · 0 P3，共 4 项）**。M5C 自身交付扎实：`DRW-0018 rev4` 通过 `drawing check`（exit 0），3 个关联模块 0 分号压缩、0 时钟违规、0 超棘轮；专属单测 `test_m5c_rules`（35/35）与 `test_skill_tutorial_matches_tool`（26/26）合计 **61/61 全绿**。问题均来自后续里程碑连带回归与 0 余量巨石债务。
* **五维审查判定**：① **PRD/图纸对齐**：通过（含交叉回归缺口）；② **架构设计对齐**：通过（3 模块层次清晰无越层）；③ **架构纪律**：有隐患（2 个千行模块 0 余量贴顶）；④ **代码与测试卫生**：部分通过（交叉回归集 `test_m5b_checks` 1F+1E）；⑤ **实际运行阻塞**：部分通过（`closure check M5C` 被全局债务阻断，`PROGRESS.md` 状态矛盾）。
* **M5C 全量问题清单（4 项）**：
  1. **`M5C-P1-1` [P1 | 历史复核阻断与进度矛盾 -> `FIX-03, FIX-06`]**：`M5C` 已于 `2026-11-12` 收口（`docs/closure/M5C.json`），但 `closure check --milestone M5C` 被 `DRW-0056` 刷屏阻断退 `2`；`PROGRESS.md` 标 `M5C`“已收口”，却标 `DRW-0018`“3 个，全部未开工”、标 `REQ-125`“当前任务 T02”。**修复**：历史收口里程碑独立复核，修正 `PROGRESS.md` 历史图纸与需求终态显示。
  2. **`M5C-P1-2` [P1 | 交叉回归失败 · `REQ-126` -> `FIX-06, FIX-13`]**：`DRW-0018` 关联的 `tests/test_m5b_checks.py` 存在 `DRW-0050` 孤儿崩溃与 `E_STEP_RED_NOT_TEST` 失败，削弱存量只读可审计保证。**修复**：清理 `DRW-0050` 并对齐 `intent=red` 用例，恢复 `61 + 58 = 119` 例全绿。
  3. **`M5C-P2-1` [P2 | 0 余量贴顶 · `R1` -> `FIX-17`]**：`drawing_checks.py`（`2358/2358`）与 `drawing_schema.py`（`1011/1011`）0 余量贴顶。**修复**：将 `@7` 生效点、显式 `tech` 子集与 `created` 规则拆出独立子模块。
  4. **`M5C-P2-2` [P2 | 历史收据独立重验缺口 · `REQ-126` -> `FIX-03`]**：`closure check --milestone M5C` 被全局债务短路，无法一键独立重验 `docs/closure/M5C.json` 与 RUN6 收据完整性。**修复**：增加对已收口里程碑收口单摘要、`milestone.closed` 事件与归档图纸哈希的独立只读校验路径。
* **M5C 修复优先级**：先隔离历史收口复核与修正 `PROGRESS.md`、修复 `test_m5b_checks` 交叉回归（P1）→ 再补独立历史收据重验路径并拆分 `drawing_checks.py`（P2）。

### 2.8 M6：四类制品评审——工具、契约、门禁与通道（30 REQ · 35 AC · `DRW-0016, 0019` · 基准 `2246982d`）

* **总体审阅结论**：**严重不通过（3 P0 · 3 P1 · 0 P2 · 1 P3，共 7 项）**。12 个测试模块（373 例）实跑 **8 Failure、1 Error**；源码深审在 `review_channel.py:812-822` 检出全仓最严重的 **P0 级架构纪律对抗**（单行 3,200 字符字符串 `exec()` 动态注入安全函数 + 运行期 monkey-patch `ChannelAdapter`）。
* **五维审查判定**：① **PRD/图纸对齐**：不通过（`CasesExecution` 6 例全败于 `E_HEAD_MISMATCH`，`doctor._capture_parser` 漏失 47 个 CLI 致技能漂移守卫失明）；② **架构设计对齐**：严重不通过（`exec()` + monkey-patch，`review.py` `2089L` 与 `doctor.py` `1380L` 在 `cli` 层极度膨胀）；③ **架构纪律**：正面触犯 `M1/R1/R2/R16`（8 核心模块合计 11,033 行紧贴天花板）；④ **代码质量**：堆栈失真、静态分析失效；⑤ **实际运行阻塞**：3 项 P0 测试/守卫红灯。
* **M6 全量问题清单（7 项）**：
  1. **`M6-F01` [P0 | 高危纪律对抗 · `M1/R1/R2/R16` -> `FIX-14`]**：`src/codist/review_channel.py:812-822` 为规避 `1402` 行棘轮，将 `_exec_config_digest` 与 `_unsafe_cli_argv` 压成单行字符串执行 `exec(..., globals())`（并在 `L813` 触发 `E_PORT_PATH`），随后 `_install_inproc_hooks()` 通过 `sys.modules` 运行期篡改 `ChannelAdapter._availability` 与 `execute`。**修复**：立即删除 `exec()` 与猴子补丁，拆为正规模块 `channel_argv_guard.py` 显式注入，并在 `arch_layers.py` 静态封禁 `exec/eval`。
  2. **`M6-F02` [P0 | `cases` 收口全败 · `REQ-115/116/AC-141` -> `FIX-08`]**：`tests.test_audit_fixes.CasesExecution` 6 项核心用例全败（退 `3` `E_HEAD_MISMATCH`）：`closure.py:1132-1137` 对整个暂存树做快照比对，将 `setup -> case` 合法共享的临时文件 `run.log` 误判为篡改收口输入。**修复**：收口防篡改快照仅锁受控契约/源码/账本集，并为 `cases` 提供独立临时暂存目录。
  3. **`M6-F03` [P0 | 技能漂移盲区 · `REQ-31/AC-48` -> `FIX-12`]**：`tests.test_skills_inventory.SkillDrift.test_c18_every_cli_module_yields_a_parser` 失败，检出 **47 个** CLI 条目（首个 `codist.supervisor`）无法被 `doctor._capture_parser` 截获 parser。**修复**：全仓 CLI 统一提供 `build_parser()` 工厂函数。
  4. **`M6-F04` [P1 | 缺件与回归 -> `FIX-06, FIX-13`]**：`REGISTRY.json` 含 `DRW-0050` 但缺 `DRW-0050.md` 致 `test_m5b_checks` Error，且 `L376` 误报双倍 `E_STEP_INTENT`。**修复**：同 `M5B-P1-1/2`。
  5. **`M6-F05` [P1 | 巨石群与 CLI 膨胀 · `R1/R4` -> `FIX-17`]**：M6 8 个模块合计 11,033 行（`review.py` `2089/2090`、`review_checks.py` `1813/1817`、`review_rubric.py` `1625/1625`、`doctor.py` `1380/1380`、`review_channel.py` `1373/1402` 等），`review.py` 与 `doctor.py` 在 `cli` 层塞满业务与 I/O。**修复**：拆为薄 `cli` 路由 + `service/io` 子模块。
  6. **`M6-F06` [P1 | 收口复核阻断 -> `FIX-03`]**：`closure check --milestone M6`（`seq=241`）被 `DRW-0056` 阻断退 `2`。**修复**：同 `FIX-03`。
  7. **`M6-F07` [P3 | 临期契约债 -> `FIX-18`]**：22 条 M6 契约债告警（`AC-26/41/42` 只读白名单缺失 + `AC-40/43/46/47` `manual` 缺三要素，`due=2026-12-31`）。**修复**：补登记只读白名单并转正/补全 `manual` AC。
* **M6 修复优先级**：立即清除 `review_channel.py` 的 `exec()` 与 monkey-patch（P0）→ 修复 `cases` `E_HEAD_MISMATCH` 与 47 项 CLI parser 盲区（P0）→ 拆解 `review.py`/`doctor.py` 巨石并清 22 条契约债（P1/P3）。

### 2.9 M7：Worker 运行时——四类 Worker、三轴派发、提交门与收据（13 REQ · 13 AC · `DRW-0020..0021` · 基准 `2246982d`）

* **总体审阅结论**：**不通过（2 P0 · 2 P1 · 1 P2 · 1 P3，共 6 项）**。M7 的 13 条 AC 全为规范 `cases`（0 PRD 契约债）且 6 个模块 ≤400 行，但 5 个测试模块（218 例）实跑 **2 Failure**（`test_worker_contract`），且 `worker_receipt.py`（标 `domain`）直接读盘并打开原始 `current.jsonl`。
* **五维审查判定**：① **PRD/图纸对齐**：不通过（`REQ-150/152` 2 项契约回归）；② **架构设计对齐**：不通过（`worker_receipt.py` 越界调 `store._read_head()` 与 `store.path.open("rb")`）；③ **架构纪律**：违反 `R1/R2/R9/R16`（`activation.py:81` 未入时钟白名单，`submit.py` 突破棘轮）；④ **代码与测试卫生**：`test_submit_review_report` 缺绝对 `PYTHONPATH`；⑤ **实际运行阻塞**：核心验收测试与收口复核红灯。
* **M7 全量问题清单（6 项）**：
  1. **`M7-F01` [P0 | 核心契约回归 · `REQ-150/152` -> `FIX-08`]**：`test_worker_contract` 2 项失败——`Activation.test_c5`（`L1310`）前置注册未锁时钟致 `prev_hash` 漂移；`Teaching`（`L4081`）将教学债 `open -> waived` 后改变了收口 `content_digest`（`fa3046... != 5c8c70...`）。**修复**：固定前置注册时钟，保持教学豁免不污染 `content_digest` 不变量。
  2. **`M7-F02` [P0 | Domain 读盘与破单读面 · `REQ-47 / R2/R16` -> `FIX-15, FIX-16`]**：`worker_receipt.py:6,57-100,365-382`（`400L`，`domain`）直接执行文件 `exists/read_bytes/stat`，并调私有 `store._read_head()` 与 `store.path.open("rb")` 切片算前缀 SHA-256（遇账本 `rotate` 即失效）。**修复**：文件 I/O 上移 `io/service`，账本前缀校验改为 `Ledger` 公开哈希链方法。
  3. **`M7-F03` [P1 | 收口复核阻断 -> `FIX-03`]**：`closure check --milestone M7`（`seq=296`）被 `DRW-0056` 阻断退 `2`。**修复**：同 `FIX-03`。
  4. **`M7-F04` [P1 | 时钟与棘轮 · `R9/R1` -> `FIX-04, FIX-18`]**：`activation.py:81` 调 `clock.utc_now()` 未入 `clock-allowlist.json`；`submit.py` 达 `720` 行（超 `712` 上限），`ledger_shapes.py` `604/605` 仅剩 1 行。**修复**：统一由 `cli` 注入时钟，拆分 `submit.py`。
  5. **`M7-F05` [P2 | 图纸陈旧告警 -> `FIX-18`]**：`DRW-0021` 遗留 `W_ARTIFACT_UNUSED_EXEMPT`（`T06/D-02`）与 `W_ORDER_DECLARED_ONLY`（`T02 -> T01`）。**修复**：移除过时 `not_consumed` 豁免并补 `consumes`。
  6. **`M7-F06` [P3 | 测试可移植性 -> `FIX-11`]**：`test_submit_review_report.py:32` 子进程切临时 `cwd` 却沿用相对 `PYTHONPATH=src` 致 14 例 `ModuleNotFoundError`。**修复**：显式注入 `str(ROOT / "src")`。
* **M7 修复优先级**：先将 `worker_receipt.py` 磁盘/账本直读移出 `domain` 并修复 `test_worker_contract` 2 项回归（P0）→ 再拆分 `submit.py` 与收敛 `activation` 时钟（P1）→ 最后清 `DRW-0021` 告警与测试 `PYTHONPATH`（P2/P3）。

### 2.10 M7B：需求变更冲击锥与无自锁对齐流（5 REQ: `153..157` · `DRW-0022` · 基准 `2246982d`）

* **总体审阅结论**：**不通过 / 存在严重演进回归（2 P0 · 3 P1 · 1 P2 · 0 P3，共 6 项）**。纯域测试 `test_gate_decoupling`（9/9）、`test_impact_cone`（15/15）、`test_slice_digest`（11/11）全绿，但 8 个测试模块（93 例）整体出现 **11 Failures**（5 个模块变红），且唯一图纸 `DRW-0022 rev2` 自身已无法通过 `drawing check`（报 `E_LAYER_VIOLATION`）。
* **五维审查判定**：① **PRD/图纸对齐**：不通过（`DRW-0022` 自检退 `2`，5 个测试套件失败）；② **架构设计对齐**：不通过（`DRW-0022` `T04` 在 `ARCH rev74` 下触发 `domain -> service` 分层违规）；③ **架构纪律**：有隐患（5 个核心模块 0 余量贴顶，4 模块含 119 处 `;` 压行）；④ **代码与测试卫生**：不通过（`test_slice_digest_backfill` 硬编码真仓图纸数 `58 != 64` 且单测跑 `114.4s`）；⑤ **实际运行阻塞**：`drawing check DRW-0022.md` 与 `closure check M7B` 双双退 `2`。
* **M7B 全量问题清单（6 项）**：
  1. **`M7B-P0-1` [P0 | 已收口图纸分层违约 · `ARCH rev74` -> `FIX-06, FIX-16`]**：执行 `codist.drawing check drawings/DRW-0022.md --root .` 返回 exit `2`，报 `E_LAYER_VIOLATION /tasks/3/deliverables/0/consumes/0: domain 不得依赖 service`。**修复**：核查 `DRW-0022` `T04` 真实源码若存在 `domain -> service` 反向调用则立即反转；同时对已收口历史图纸按其注册锚定 `ARCH` 版本只读隔离校验。
  2. **`M7B-P0-2` [P0 | 全仓能力基线失守 -> `FIX-12`]**：`tests/test_code_capability_trace.py` 18 例中 5 处失败（冻结哈希 `92a35bba... != 009ee5b0...` 及大量未认领代码触发 `E_DELIVERABLE_NO_REQ`）。**修复**：同 `M3-F01 / FIX-12`。
  3. **`M7B-P1-1` [P1 | 无自锁对齐流回归 · `REQ-155` -> `FIX-13`]**：`tests/test_alignment_flow.py`（31 例）3 处失败——`test_c4` 多出错误码、`test_p1_7_and_p2_4...` 实得 `['E_ALIGN_RETIRE_REQUIRED', 'E_ALIGNMENT_REQUIRED']`（预期仅前者）、`test_r1_p1_6...` 误报 `gap=True` 的 L1 gap。**修复**：修正 `alignment.py` / `closure.py` 中 `E_ALIGNMENT_REQUIRED` 重复叠加与 L1 gap 误判。
  4. **`M7B-P1-2` [P1 | 三大跨仓回归套件全败 -> `FIX-13`]**：`test_six_ac_tightening_e2e`（`test_c6` 因 `M2 closure check` 连坐失败）、`test_slice_digest_backfill`（`test_c5` 硬编码真仓图纸数 `58 != 64`，耗时 `114.4s`）、`test_gate_liveness`（`test_c5` 在 `W_ARCH_PRE_EFFECTIVE_FIXTURE` / `W_ARCH_PRD_BEHIND_CLEAN` 处码表顺序漂移）全部失败。**修复**：回填测试改用固定快照夹具消除硬编码与长耗时，同步码表顺序并解耦历史收口。
  5. **`M7B-P1-3` [P1 | 历史复核阻断与进度矛盾 -> `FIX-03, FIX-06`]**：`closure check --milestone M7B` 被 `DRW-0056` 刷屏阻断退 `2`；`PROGRESS.md` 标 `M7B`“已收口”，却标 `DRW-0022`“6 个，全部未开工”、标 `REQ-154`“当前任务 T02 T06”。**修复**：同 `FIX-03/FIX-06`。
  6. **`M7B-P2-1` [P2 | 0 余量贴顶与分号压缩 · `R1` -> `FIX-17`]**：`drawing_checks`（2358）、`arch_impact`（1571）、`prd_revision`（1491）、`drawing_schema`（1011）、`impact`（613）5 模块 0 余量贴顶；`review_checks`（75）、`closure`（36）、`slice_digest`（7）、`drawing`（1）共 119 处 `;` 单行压缩。**修复**：拆分千行模块并清退 `;` 压缩。
* **M7B 修复优先级**：先修复 `DRW-0022` `E_LAYER_VIOLATION` 与全仓能力基线（P0）→ 再修 `test_alignment_flow`、3 个跨仓套件与历史收口隔离（P1）→ 最后拆千行模块并清 `;` 压缩（P2）。

### 2.11 M8：Worker 标准工具化与评审收口（16 REQ · 18 AC · `DRW-0023, 0024, 0055` · 基准 `2246982d`）

* **总体审阅结论**：**不通过（2 P0 · 3 P1 · 1 P2 · 0 P3，共 6 项）**。M8 新建的 14 个模块做到 0 `domain` I/O、0 `service` `argparse`、12/14 ≤400 行且 `ledger view --tier 1` 仅 750B；但 12 个测试模块（153 例）实跑 **11 Failure、1 Skip**。
* **五维审查判定**：① **PRD/图纸对齐**：不通过（`REQ-158/AC-184` 6 份历史评审报告 SHA-256 失配，`REQ-168` Linux 适配失败，`REQ-12/160` 2 项回归）；② **架构设计对齐**：总体良好（`worker.py:121` 直引 `current.jsonl`，`channel_adapter.py:21,25` 写死 `parents[2]`）；③ **架构纪律**：仅 `channel_adapter`（`475L`）与 `worker`（`464L`）略超 400 行；④ **跨平台兼容**：Linux 可执行位与打包路径缺陷；⑤ **实际运行阻塞**：4 个单测模块红灯 + `DRW-0055.candidate*` 污染。
* **M8 全量问题清单（6 项）**：
  1. **`M8-F01` [P0 | 历史评审快照失配 · `REQ-158/AC-184` -> `FIX-06`]**：`tests.test_arch_rubric` 7 项失败——6 份历史报告（`ARCH-0001.rev21`、`DRW-0012.rev2`、`DRW-0020.rev2`、`DRW-0021.rev2`、`DRW-0022.rev2`、`MILESTONES.rev23`）磁盘 SHA-256 与基线全部失配，且 `missing_arch` `9 != 8`。**修复**：恢复历史只读快照字节并配 `.gitattributes` 锁 LF。
  2. **`M8-F02` [P0 | Linux 跨平台与打包路径 · `REQ-168/AC-194` -> `FIX-11`]**：Linux 下 `test_channel_adapter` 2 项失败（夹具脚本缺 `0o755` 致 `_direct_executable` 返 `None`、`actual_index = None != 0`）；`channel_adapter.py:21,25` 用 `Path(__file__).resolve().parents[2]` 定位 `scripts/dispatch_session.py` 与 `run/channel-probes.jsonl`，wheel 安装后失效。**修复**：补 `0o755` 权限，路径改为 `root / "run"` 注入。
  3. **`M8-F03` [P1 | 单测回归 · `REQ-12/160` -> `FIX-13`]**：`test_review_lenses.py:209` 断言 `"不得覆盖"` 与实际 `"报告目标已有多个硬链接"` 失配；`test_worker_entry.py:391` 在 DSH 提示词清理失败时 `stderr` 为空吞错。**修复**：恢复清理失败 `stderr` 告警并同步硬链接断言文案。
  4. **`M8-F04` [P1 | 单读面与行数 · `REQ-47 / R1` -> `FIX-15, FIX-17`]**：`worker.py:121-127` 硬编码 `{"ledger/current.jsonl", "ledger/HEAD.json"}`；`worker.py`（`464L`）与 `channel_adapter.py`（`475L`）超 400 行。**修复**：封装进 `Ledger` 接口并压回 400 行内。
  5. **`M8-F05` [P1 | 收口复核阻断 -> `FIX-03`]**：`closure check --milestone M8`（`seq=411`）退 `2`。**修复**：同 `FIX-03`。
  6. **`M8-F06` [P2 | 候选草稿污染与告警 -> `FIX-06, FIX-18`]**：`DRW-0055.candidate*.md` 入库阻断 `prd_revision scan`；`DRW-0023/24` 留告警；`AC-23` 含 `readonly_command` 债。**修复**：删除候选草稿，清告警并将 `review check` 加入只读白名单。
* **M8 修复优先级**：先恢复 6 份历史评审快照哈希与 Linux `channel_adapter` 兼容（P0）→ 再修 `worker` `stderr`、`current.jsonl` 耦合与历史收口（P1）→ 最后清 `DRW-0055.candidate*` 与 `AC-23`（P2）。

### 2.12 M9：机器督导常驻运行时（15 REQ · 17 AC · `DRW-0025..0047` · 基准 `2246982d`）

* **总体审阅结论**：**全线瘫痪（3 P0 · 3 P1 · 0 P2 · 1 P3，共 7 项）**。因 `supervisor_bundle.py:6` 强导入缺失的 `supervisor_resume`，整个 `codist.supervisor` CLI 连 `--help` 均以 `ImportError` 退 `1` 崩溃，18 个 M9 测试模块中 **15 个加载失败（23 Error、1 Failure）**；且检出 L4 隔离违约、3 个 `domain` 写盘及 7 模块用 `;` 压行强卡 400 行红线。
* **五维审查判定**：① **PRD/图纸对齐**：严重不通过（`codist.supervisor` 全面瘫痪，普通派工越界读 L4 `arch/ratchet.json`）；② **架构设计对齐**：严重不通过（`supervisor_budget`/`queue`/`reconcile` 3 个 `domain` 模块直接读写磁盘，6 模块直引 `current.jsonl`）；③ **架构纪律**：正面违反 `M1/R1/R2/R9/R16`（`supervisor.py:4` 单行 33 个 `import` 强卡 `400/400` 行）；④ **代码质量**：`;` 单行挤压严重恶化可读性且含 2 处 `E_PORT_SECRET`；⑤ **实际运行阻塞**：督导主链路 100% 不可运行。
* **M9 全量问题清单（7 项）**：
  1. **`M9-F01` [P0 | 督导全线崩溃 · `REQ-08/11/AC-13/16` -> `FIX-01`]**：`supervisor.py:4 -> supervisor_wake.py:10 -> supervisor_bundle.py:6` 执行 `from . import ..., supervisor_resume` 抛 `ImportError`，致 `codist.supervisor` 所有子命令与 15 个 M9 单测模块（23E）崩溃。**修复**：立即补合 `supervisor_resume.py` 并在 CI 强卡导入冒烟。
  2. **`M9-F02` [P0 | L4 读权越界 · `REQ-169/AC-195` -> `FIX-15`]**：`test_ledger_query.test_close_projection_no_self_waiver`（`L1359`）失败——普通 M8 派工 `worker.prepare() -> doctor.preflight()`（`doctor.py:336,54`）执行 `write-set-margin` 时读取了 L4 专属文件 `arch/ratchet.json`。**修复**：隔离普通 worker 预检与 L4 清债文件读权（或剥离 `write-set-margin` 数据源并同步契约）。
  3. **`M9-F03` [P0 | Domain 读写磁盘 · `Arc §3 / R2/R16` -> `FIX-16`]**：标为 `domain` 的 `supervisor_budget.py`（`396L`）、`supervisor_queue.py`（`392L`）、`supervisor_reconcile.py`（`400L`）直接调用 `mkdir/open/os/read_bytes`。**修复**：将 `run/supervisor/queue.json` 等持久化迁入 `io` 层。
  4. **`M9-F04` [P1 | 分号压行对抗 · `M1/R1` -> `FIX-17`]**：`supervisor.py`、`supervisor_adhoc`、`authority`、`loop`、`preview`、`reconcile`、`wake` 7 个模块全部精准停在 `400` 行，内部充斥 `;` 拼接超长单行；`supervisor_judge.py` 达 `706L`。**修复**：按职责拆分模块，AST 门禁禁 `;` 压行。
  5. **`M9-F05` [P1 | 单读面、时钟与密钥命中 -> `FIX-05, FIX-15, FIX-18`]**：6 个督导模块直引 `current.jsonl`；`supervisor_preview.py` 调 `now()` 未入时钟白名单；`supervisor.py:311` 与 `supervisor_adhoc.py:274` 命中 `E_PORT_SECRET`。**修复**：收敛至 `Ledger` API、显式注入时钟并清理敏感字面量。
  6. **`M9-F06` [P1 | 收口复核阻断 -> `FIX-03`]**：`closure check --milestone M9`（`seq=1281`）退 `2`。**修复**：同 `FIX-03`。
  7. **`M9-F07` [P3 | 临期契约债 -> `FIX-18`]**：`AC-13`（`supervisor dry-run` 未入只读白名单）与 `AC-17/45`（`manual` 缺三要素）共 7 条告警 `2026-12-31` 到期。**修复**：补只读白名单并转正单测验收。
* **M9 修复优先级**：先补 `supervisor_resume.py` 恢复督导可运行并修复 L4 隔离违约（P0）→ 再剥离 3 个 `domain` 模块磁盘 I/O 与消除 `;` 压行（P0/P1）→ 最后清临期债（P3）。

### 2.13 M10A：止血与解锁——发布卫生、预检、豁免与仪式命令化（12 REQ · 12 AC · `DRW-0048, 0049, 0054, 0057, 0060` · 基准 `2246982d`）

* **总体审阅结论**：**不通过（3 P0 · 3 P1 · 2 P2 · 0 P3，共 8 项）**。21 个测试模块（248 例）实跑 **11 Failure、4 Error**（3 个模块导入崩溃）；`closure check M10A`、`grant list`、`doctor --preflight worker` 三道门禁在实机仓全败。
* **五维审查判定**：① **PRD/图纸对齐**：不通过（`M10A` 于 `seq 1610` 收口后又在 `seq 1631` 挂靠未开工且缺 3 个源文件的 `DRW-0060`；`AC-208/211/218/219/222` 失败或崩溃）；② **架构设计对齐**：部分通过（运行期模块图缺恢复与收口扩展文件）；③ **架构纪律**：有隐患（5 模块 0 余量，15 模块含大量 `;` 压行）；④ **测试卫生**：含裸 `cmd /c mklink` 与实时 `PROGRESS.md` 硬编码；⑤ **实际运行阻塞**：`grant list`（exit 1）与 `doctor --preflight`（exit 2）阻断。
* **M10A 全量问题清单（8 项）**：
  1. **`M10A-P0-1` [P0 | 已收口里程碑事后挂图缺件 -> `FIX-03, FIX-06`]**：`M10A` 已在 `seq 1610` 收口，却在 `seq 1631` 注册归属 `M10A` 的 `DRW-0060`（4 任务全未开工，声明的 `closure_exception_checks.py`、`closure_review_debt.py`、`debt_extension.py` 均不存在），且 `closure check M10A` 退 `2`。**修复**：将 `DRW-0060` 迁至 `M10B/M10C` 或走 `milestone.reopened` 正规重开交付。
  2. **`M10A-P0-2` [P0 | 测试导入崩溃 · `AC-219/222` -> `FIX-01`]**：因缺 `supervisor_resume.py`，`test_m10_dispatch_wiring`、`test_m10_rituals`、`test_m10_runtime` 加载即 `ImportError`。**修复**：同 `FIX-01`。
  3. **`M10A-P0-3` [P0 | 授权冲突与预检阻断 · `REQ-192/201` -> `FIX-01, FIX-06`]**：`codist.grant --root . list` 返回 exit `1`（`ARCH rev25/30/31/46` 共 4 组重复 `grant_ids` 冲突）；`doctor --preflight worker` 返回 exit `2`（缺可用代码评审通道 + `supervisor_recovery_projection.py` 缺失）。**修复**：`grant revoke` 清历史冲突，补齐恢复源码并明确离线预检配置指引。
  4. **`M10A-P1-1` [P1 | 篡改豁免短路 · `REQ-185/AC-211` -> `FIX-08`]**：`test_m10_waiver.py:923`（`test_waiver_bound_to_finding_hash`）失败——篡改候选图 1 字节后，`drawing.py:420-421` 因 `is_blocking(receipt_findings)` 提前返回列表，短路了 `L427` 的 `_verify_drawing_waiver` 强校验（未抛预期 `LedgerError(E_LEDGER_SCHEMA)`）。**修复**：传入 `waiver_seq` 时优先执行豁免哈希强验抛异常。
  5. **`M10A-P1-2` [P1 | 预检项契约漂移 · `REQ-192/AC-218` -> `FIX-12`]**：`doctor.preflight()` 新增第 9 项 `'arch-fixture-option'`，致 `test_m10_preflight.py:150` 全部 8 个 `subTest` 因固定 8 项元组不匹配全红。**修复**：对齐 `AC-218` 与 `test_m10_preflight` 契约或按生效条件注入。
  6. **`M10A-P1-3` [P1 | 桥接冷重建防 DoS 退化 · `REQ-182/AC-208` -> `FIX-10`]**：`test_review_bridge.py:2183`（`F-02`）失败，放置 >128 个垃圾文件后冷重建仍索引了其后的 `round 33`，突破 `_BRIDGE_MAX_DIR_ENTRIES = 128`。**修复**：在文件名过滤前对 `os.scandir` 总扫描条目做硬截断。
  7. **`M10A-P2-1` [P2 | 0 余量与分号压行 · `R1` -> `FIX-17`]**：`review_debt`/`doctor`/`ledger_core`/`supervisor_judge`/`plan_model` 5 模块 0 余量；15 个模块大量用 `;` 压行（`supervisor.py` 265 处、`supervisor_converge.py` 257 处）。**修复**：禁 `;` 压行并拆大文件。
  8. **`M10A-P2-2` [P2 | Windows 硬编码与进度断言 -> `FIX-11, FIX-13`]**：`test_m10_debt.py:711` 裸调 `cmd /c mklink /J` 在 Linux 抛 `FileNotFoundError`；`test_m10_hygiene.py:542` 硬编码断言真仓 `M10A` 为“当前实施”（收口后必败）。**修复**：POSIX 分支用 `os.symlink`，进度断言改为结构不变量。
* **M10A 修复优先级**：先补恢复模块、闭环 `DRW-0060` 归属并清 `grant` 冲突（P0）→ 再修豁免校验短路、`preflight` 第 9 项与 `F-02` 上限（P1）→ 最后修跨平台单测与 `;` 压行（P2）。

### 2.14 M10B：门禁说真话——钉 Basis、红绿配对、证据豁免与文档评审桥（10 REQ · 6 图 · 基准 `2246982d`）

* **总体审阅结论**：**不通过（3 P0 · 3 P1 · 2 P2 · 0 P3，共 8 项）**。M10B 处于未收口状态：9 个门禁/配对单测模块全绿，但 13 个测试模块（240 例）整体 **8 Failure、11 Error**；`arch check`、`DRW-0061..0063` `drawing check`、`closure check M10B` 全败，`test_doc_review_run` 在 POSIX 下大面积失效，且 `submit.py` 硬超棘轮上限。
* **五维审查判定**：① **PRD/图纸对齐**：不通过（`REQ-187/206` 未出图，`DRW-0061..0063` 检查退 `2` 且未开工，`DRW-0059` 仅完 2/6 任务）；② **架构设计对齐**：不通过（缺 `supervisor_resume`、`supervisor_recovery_projection`、`supervisor_dispatch_wiring`）；③ **架构纪律**：不通过（`submit.py` `720 > 712` 硬超限，13 模块含 487 处 `;` 压行）；④ **代码与测试卫生**：`test_native_pytest_integration` 缺可选依赖守卫；⑤ **实际运行阻塞**：文档评审执行面 POSIX 7F+9E。
* **M10B 全量问题清单（8 项）**：
  1. **`M10B-P0-1` [P0 | 蓝图与源码断裂 -> `FIX-01`]**：`ARCH rev74` 与 `DRW-0059` 声明的 `supervisor_resume.py`、`supervisor_recovery_projection.py`、`supervisor_dispatch_wiring.py` 及 3 个恢复测试缺失，致 `arch check` 退 `2`、`test_supervisor_bundle*` 导入崩溃。**修复**：落地 `DRW-0059` 补齐恢复链源码与测试。
  2. **`M10B-P0-2` [P0 | 3 张 Repair 图纸自检失败与缺图 -> `FIX-01`]**：已入账的 `DRW-0061/0062/0063` 引用缺失的 `tests/test_supervisor_recovery_boundaries.py` 且无 `created` 声明，`drawing check` 全报 `E_CREATED_COVERAGE` 退 `2`；`REQ-187` 与 `REQ-206` 尚未出图。**修复**：补齐恢复测试或 `created` 声明，并为 `REQ-187/206` 出图交付。
  3. **`M10B-P0-3` [P0 | 文档评审 POSIX 失效 · `REQ-207..209` -> `FIX-10`]**：`tests/test_doc_review_run.py`（82 例）出现 **7F + 9E**——POSIX 下有效 `0o755` 桩被误判 `no_channel`，探针全败分支丢弃了 CLI 传入的 `--at` 误报 `E_FIELD_MISSING: 没有注入时钟`，且 `L1824` `receipt["exits"]` 少记尝试次数。**修复**：修复 `channel_adapter`/`doc_review` POSIX 探针路由、`review.py` 全败分支 `--at` 透传及 `exits` 计数。
  4. **`M10B-P1-1` [P1 | 棘轮硬超限 · `R1` -> `FIX-04`]**：`src/codist/submit.py` 物理行数 `720` 行硬超 `arch/ratchet.json` `712` 行上限（`+8` 行）；另有 `drawing_checks`/`ledger_core`/`dispatch`/`review_model` 0 余量。**修复**：立即拆分 `submit.py` 回落至 `< 650` 行并硬阻断超限提交。
  5. **`M10B-P1-2` [P1 | 缺 `pytest` 守卫 -> `FIX-11`]**：`test_m10_gate_hardening.py:304-338`（`test_native_pytest_integration`）无 `find_spec("pytest")` 守卫，在纯标准库环境直接失败。**修复**：加 `@unittest.skipUnless` 并在 CI 可选集成任务装 `pytest`。
  6. **`M10B-P1-3` [P1 | 债务重复刷屏 -> `FIX-03`]**：`closure check --milestone M10B` 连续打印 7 遍 `DRW-0056` `E_REVIEW_DEBT_COVERAGE`。**修复**：同 `FIX-03`。
  7. **`M10B-P2-1` [P2 | 487 处分号压行 · `R1` -> `FIX-17`]**：`review_channel`（138）、`supervisor_loop`（95）、`review_checks`（75）、`supervisor_wake`（61）、`doc_review`（47）等 13 模块共 487 处 `;` 压行。**修复**：AST 门禁禁 `;` 并按职责拆模块。
  8. **`M10B-P2-2` [P2 | 架构预算未校准 -> `FIX-18`]**：`arch check` 持续输出 `W_ARCH_BUDGET_UNCALIBRATED /drivers/7/calibrated`。**修复**：M10B 收口前实测校准 `/drivers/7`。
* **M10B 修复优先级**：先补 `DRW-0059` 恢复模块、修 `DRW-0061..0063` 覆盖与 POSIX `doc_review`（P0）→ 再拆 `submit.py` 超限、加 `pytest` 守卫并补 `REQ-187/206` 图纸（P1）→ 最后清 `;` 压行与校准预算（P2）。

### 2.15 M10C：收敛地基、通道与教学——单调账本、谱系止损与决策收件箱（8 REQ · `DRW-0064` · 基准 `2246982d`）

* **总体审阅结论**：**不通过（3 P0 · 2 P1 · 2 P2 · 1 P3，共 8 项）**。PR `#2` 仅合入文档与账本基线而漏同步恢复源码，致使当前活动图 `DRW-0064`、`ARCH rev74` 与 `doctor --preflight worker` 全部退 `2` 自检失败；M10C 8 条 REQ 仅 25% 出图、0% 功能交付；4 个关联单测模块 3 个导入崩溃，仅存 `test_review_bridge` 出现 2 处防线退化。
* **五维审查判定**：① **PRD/图纸对齐**：不通过（仅 `REQ-210/211` 出图 `DRW-0064` 且未开工，其余 6 条 `REQ-183/189/191/194/199/200` 无图无实现）；② **架构设计对齐**：不通过（`ARCH rev74` 裂脑缺 2 个 `existing` 模块）；③ **架构纪律**：不通过（`submit.py` `720/712` 超限，5 模块 0 余量，21 个关联模块累计 **1,466 处 `;` 压行**）；④ **代码与测试卫生**：3/4 测试模块崩溃，`test_review_bridge` `F-02`/`F-12` 失败，`next` 缺 `--root`；⑤ **实际运行阻塞**：四条核心门禁全红。
* **M10C 全量问题清单（8 项）**：
  1. **`M10C-P0-1` [P0 | 主干裂脑致活动图自检失败 -> `FIX-01`]**：`DRW-0064` 引用缺失的 3 个恢复测试报 3 条 `E_CREATED_COVERAGE`（exit 2）；`ARCH rev74` 报 2 条 `E_ARCH_MODULE_MISSING_FILE`（exit 2）；`doctor --preflight worker` 报 `supervisor_recovery_projection.py` 缺失（exit 2）。**修复**：立即补合 PR `#2` 遗漏源码与测试，并在 GitHub Actions 强卡合并门禁。
  2. **`M10C-P0-2` [P0 | M10C 功能 0% 交付 · `REQ-183..211` -> `FIX-27`]**：`DRW-0064` 声明的 `ledger_time_view.py` 与 `supervisor_lineage.py` 未创建；其余 6 条核心易用性需求（`fastlane@1`、设计阶段 adhoc 派工、统一错误封套与 `TROUBLESHOOT.md`、教学遥测、`codist inbox`、需求访谈引导）全未出图。**修复**：止血后先交付 `DRW-0064/T01..T02`，再按序出图落地其余 6 条 REQ。
  3. **`M10C-P0-3` [P0 | 测试崩溃与桥接容量防线失守 -> `FIX-01, FIX-10`]**：`test_m10_rituals`、`test_supervisor_bundle`、`test_supervisor_converge` 导入崩溃；`test_review_bridge`（28 例）2 处失败——`F-02`（>128 垃圾文件冷重建上限失效）与 `F-12_peak_257_live_shrinks_after_close`（关闭后活跃运行态表 `257` 未收缩至 `<= 256`）。**修复**：补恢复模块，修复 `review_channel.py` 128 条目上限与 256 容量淘汰收缩逻辑。
  4. **`M10C-P1-1` [P1 | 棘轮超限与消费者 0 余量阻塞 -> `FIX-04, FIX-17`]**：`submit.py`（`720/712`）超限；且即将接入 `ledger_time_view` 的 5 个消费者（`dispatch` `791`、`doctor` `1380`、`ledger_core` `1102`、`next` `637`、`supervisor_judge` `706`）全部 0 余量贴顶，直接动工必撞棘轮。**修复**：施工前先拆分 `submit.py` 并为 5 个消费者腾出棘轮空间。
  5. **`M10C-P1-2` [P1 | 收口检查债务刷屏 -> `FIX-03`]**：`closure check --milestone M10C` 重复刷屏 `DRW-0056/0058/0059/0064` 债务缺失。**修复**：同 `FIX-03`。
  6. **`M10C-P2-1` [P2 | 1,466 处分号压行 · `R1` -> `FIX-17`]**：21 个 M10C 关联模块累计 **1,466 处 `;` 单行压缩**（前五：`supervisor` 265、`supervisor_converge` 257、`supervisor_adhoc` 193、`supervisor_bundle` 173、`supervisor_authority` 130）。**修复**：禁用生产 `;` 拼接并以职责拆分替代。
  7. **`M10C-P2-2` [P2 | 预算驱动未校准 -> `FIX-18`]**：`ARCH-0001 /drivers/7/calibrated` 未校准告警。**修复**：地基交付后实测闭合。
  8. **`M10C-P3-1` [P3 | `codist.next` 缺 `--root` -> `FIX-23`]**：`codist.next` 仅接受 `[-h] [--preflight] [--json]`，传 `--root .` 报 `unrecognized arguments`（exit 2）。**修复**：补齐可选 `--root`（默认 `.`）与其他 CLI 对齐。
* **M10C 修复优先级**：先补合恢复链源码解除主干裂脑（P0）→ 修复 `test_review_bridge` `F-02/F-12` 并为 `submit.py` 及 5 个 0 余量消费者拆出空间（P0/P1）→ 落地 `DRW-0064` 与其余 6 条 M10C 需求（Wave 5）。
