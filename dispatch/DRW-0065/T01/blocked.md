STATUS: blocked

# DRW-0065/T01 · 宿主第 1 轮自审落盘但命中宿主管控累计包 P1（`F-01 / BREAK_FORBIDDEN_HIT`）

原生 Codex 主评审通道（`openai/gpt-6.2-sol`，`effort=high`，`priority=1`）已成功完成本班第 1 轮宿主自审，正式报告已落盘并通过官方 `codist.review check`（`reviews/D-44fc6f054ab24ba8a82d3a4f7b5d6b3c.json`，`records=ok`）。

评审结论为 `fail`：**T01 声明实现三文件零 P0、零 P1**，全部 `AC-238/c1–c5` 断言核验通过；唯一阻断项 **P1 `F-01`（`BREAK_FORBIDDEN_HIT`）** 指向宿主生成的累计包 `dispatch/DRW-0065/T01/code-bundle.json` 与 `dispatch/DRW-0065/T01/task.diff` 混入了首轮施工期间随提交 `7b47672d` 入库的 30 个禁写路径（29 个 `.tmp/**` + 1 个 `dispatch/M10/**`）。由于 `code-bundle.json`、`task.diff`、`.tmp/**`、`dispatch/M10/**` 与 `.git/**` 均在禁止写集内，worker 无写权修复或重打包，亦不可自行裁决豁免；按工人协议停止本轮并发布 `propose_pending`（`run/workers/0c25d95c599245178b68cac799356c3a/terminal.json`），交督导裁决并重建洁净累计包。

## 本班标识与范围

- Dispatch ID：`D-44fc6f054ab24ba8a82d3a4f7b5d6b3c`
- Run ID：`0c25d95c599245178b68cac799356c3a`
- 目标：`DRW-0065/T01`（`fix-only`，`worker_type=code`，`attempt=5`）
- 按 `dispatch/DRW-0065/T01/adjudication-r5.md` 保留既有 T01 三份声明文件且字节未改，与累计包 `dispatch/DRW-0065/T01/code-bundle.json`（`sha256=dacf8bdd26cd0806767fcf341d25d7549055b98898166072a8424b49e21ee602`）一致：
  - `src/codist/claims.py`（220 行，8998 字节，`sha256=074c6f68ca924cb3332fc768e1ff34999c9842e6159546b831af19942118cdc2`，关键实现 `:51-56`、`:172-216`）
  - `src/codist/claims_check.py`（334 行，17002 字节，`sha256=a14a9267cee1416c2fe4e9f61e22d19937671b33faee6582c88f92ccb98b3fb6`，关键实现 `:95-99`、`:117-130`）
  - `tests/test_remediation_claims.py`（218 行，11108 字节，`sha256=b36fdc54e1ddf87529012e5a88a6611676f0aebb0fb4b0699483022fd56b459d`）
- `tests/test_claims_strict.py` 未改动（26227 字节，`sha256=d2c57a1a64d551c71c701e8e4b77fc7ae0760680d993a4330513ec800cf9eba5`）。
- 只读核验 `python -X utf8 -m codist.arch check arch/ARCH-0001.md` 退出码 `0`（`arch.line_limit: 400`，仅既有 `W_ARCH_BUDGET_UNCALIBRATED` 告警）。
- 未触碰 `ledger/**`、`prd/**`、`arch/**`、`drawings/**`、`reviews/**`、`docs/claude/**`、`.git/**`、`.codist/**`、`.tmp/**`、`dispatch/M10/**`、`dispatch/DRW-0065/T01/code-bundle.json`、`dispatch/DRW-0065/T01/task.diff` 及其他禁止写集；**没 Git**。

## 门禁证据

全部 17 个注册门禁均满足预期退出码，已登记在 `run/workers/0c25d95c599245178b68cac799356c3a/gate-results.json`：

- 6 项红门禁（`C-01`/`C-02`/`C-03`/`C-11`/`C-12`/`C-09`，`exit_code=1`）：保留首轮实现前原始红收据（均为 `Ran 1 test` + `FAILED (failures=1)`，`dispatch/DRW-0065/T01/run/C-*.out` 原字节与 mtime 未动），原字节复制到 `run/workers/0c25d95c599245178b68cac799356c3a/command-output/`。
- 11 项绿门禁（`C-04`/`C-05`/`C-06`/`C-07`/`C-08`/`C-10`/`C-13`/`C-14`/`C-15`/`C-16`/`C-17`，`exit_code=0`）：本班逐条实跑通过，输出落盘至 `run/workers/0c25d95c599245178b68cac799356c3a/command-output/C-*.out` 并同步至 `dispatch/DRW-0065/T01/run/C-*.out`。

| 门禁 | 阶段/退出码 | 命令 | 输出 | sha256 |
|---|---|---|---|---|
| C-01 | red 1（沿用） | `{python} -m unittest tests.test_remediation_claims.ClaimsTargetNormalization.test_prd_string_trim_and_single_element_list` | `run/C-01.out` | `8a7c5145a5657f4f45e889a635c773372681d9893780262c636fb0c5bcb30698` |
| C-02 | red 1（沿用） | `{python} -m unittest tests.test_remediation_claims.ClaimsTargetNormalization.test_to_prd_single_element_list_not_claimed` | `run/C-02.out` | `817a25bcb1eb298e13d759c49293c2a69e6e95faa49a1db0f9eee29d031bf564` |
| C-03 | red 1（沿用） | `{python} -m unittest tests.test_remediation_claims.ClaimsTargetNormalization.test_invalid_shapes_report_claim_shape` | `run/C-03.out` | `4100275094fc60fb343cac8bb952b7c58adfa33d5cc228eb4cf598c2a1200b21` |
| C-11 | red 1（沿用） | `{python} -m unittest tests.test_remediation_claims.ClaimsTargetNormalization.test_invalid_shapes_red_probe` | `run/C-11.out` | `87e8f21a4e841836392bc3fc77c68dbfc34fa0711f9d980ac8a560f5d90b9c93` |
| C-12 | red 1（沿用） | `{python} -m unittest tests.test_remediation_claims.ClaimsTargetNormalization.test_claims_cli_stderr_red_probe` | `run/C-12.out` | `e0ccab98e827dffb829d7605647205a454c5b3429b859ae597ebc3d395df75ca` |
| C-09 | red 1（沿用） | `{python} -m unittest tests.test_remediation_claims.ClaimsTargetNormalization.test_unknown_target_after_normalization` | `run/C-09.out` | `55d6c81b2ddb38f201dc63257093cb5f68b2160a6949a77597a77c244bd09539` |
| C-04 | green 0（实跑） | `{python} -m unittest tests.test_remediation_claims.ClaimsTargetNormalization.test_prd_string_trim_and_single_element_list` | `run/C-04.out` | `1a52ff93b2b7c8bc576900f70c9062f5baedb573cf55507ec33070c999cd9b12` |
| C-05 | green 0（实跑） | `{python} -m unittest tests.test_remediation_claims.ClaimsTargetNormalization.test_to_prd_single_element_list_not_claimed` | `run/C-05.out` | `1a52ff93b2b7c8bc576900f70c9062f5baedb573cf55507ec33070c999cd9b12` |
| C-06 | green 0（实跑） | `{python} -m unittest tests.test_remediation_claims.ClaimsTargetNormalization.test_invalid_shapes_report_claim_shape` | `run/C-06.out` | `2bee70bf50ed48fc449d847e0280b37d9463d63d8dce8c6f056462685a2326b6` |
| C-07 | green 0（实跑） | `{python} -m unittest tests.test_remediation_claims.ClaimsTargetNormalization.test_strict_and_merged_regression tests.test_claims_strict` | `run/C-07.out` | `73ca6e7870c9eeafa7ed10663f213134eebbeea6aab1863342974be1763a8908` |
| C-08 | green 0（实跑） | `{python} -m unittest tests.test_claims_check tests.test_claims_gate tests.test_claims_e2e tests.test_claims_backfill tests.test_anchor_claims` | `run/C-08.out` | `9a6d9b89eea656a26924597d0959666e77573840eb1964aec0b5f32aa9d79c74` |
| C-10 | green 0（实跑） | `{python} -m unittest tests.test_remediation_claims.ClaimsTargetNormalization.test_unknown_target_after_normalization` | `run/C-10.out` | `cf9c5edd49bfdff9b3aa3fb70a62126130c3449ab1d5eb978cab96dca2c486f5` |
| C-13 | green 0（实跑） | `{python} -m unittest tests.test_remediation_claims.ClaimsTargetNormalization.test_invalid_shapes_red_probe` | `run/C-13.out` | `1a52ff93b2b7c8bc576900f70c9062f5baedb573cf55507ec33070c999cd9b12` |
| C-14 | green 0（实跑） | `{python} -m unittest tests.test_remediation_claims.ClaimsTargetNormalization.test_claims_cli_stderr_red_probe` | `run/C-14.out` | `fa4943baeec2072d9523dda489126eaa6e68ea7cf9e94963e7411185d75a589f` |
| C-15 | green 0（实跑） | `{python} -m unittest tests.test_remediation_claims` | `run/C-15.out` | `1c01d72be74424726de10884861a2a9cfff1d511a13a300652c3b84fea434bfb` |
| C-16 | green 0（实跑） | `{python} -m unittest tests.test_remediation_claims.ClaimsTargetNormalization.test_invalid_shapes_permanent_negative` | `run/C-16.out` | `1a52ff93b2b7c8bc576900f70c9062f5baedb573cf55507ec33070c999cd9b12` |
| C-17 | green 0（实跑） | `{python} -m unittest tests.test_remediation_claims.ClaimsTargetNormalization.test_claims_cli_stderr_permanent_negative` | `run/C-17.out` | `3084e108996dcaba01045a2b5032246428da54d16e0b2498f6d55d1532efcaee` |

## 第 1 轮宿主自审结果与阻塞根因

- 请求：`dispatch/DRW-0065/T01/review-request-1.json`（`request_sha256=1384aedad3b6049d9f02e1a0bf7eb887b69747cdbca80226cec90dfb7489bd4b`）
- 回执：`dispatch/DRW-0065/T01/review-result-1.json`（`status=completed`，`ok=true`，`exit_code=0`，完整匹配 `bound_dispatch_id`、`bound_run_id`、`round=1`、`request_sha256`）
- 报告：`reviews/D-44fc6f054ab24ba8a82d3a4f7b5d6b3c.json`（40902 字节，`sha256=3b8f39d33fe83a8c7938485255b31661ab551e495cd19c159f098110ebc8aea9`），`python -X utf8 -m codist.review check reviews/D-44fc6f054ab24ba8a82d3a4f7b5d6b3c.json` 输出 `review check: type=code root=. records=ok`
- 发现计数：**P0 = 0，P1 = 1，P2 = 3，P3 = 29**
  - **P1（1 条，阻塞）**：
    - `F-01`（`BREAK_FORBIDDEN_HIT`，`dispatch/DRW-0065/T01/task.diff:2`）：累计包混入施工期间提交的 30 个禁写路径（29 个 `.tmp/**` + `dispatch/M10/REMEDIATION-V3/drw0065-first-pin-recovery-note.md`），无法直接用作 T01 实际写集的验收依据。报告建议由宿主核对前置阶段同步与施工的独立字节基线，重新生成或正式裁决累计包的实际写集，保留原包和原始门禁收据。
  - **P2（3 条，交督导落账或酌情授权修补）**：
    - `F-32`（`BIZ_AC_MISMATCH`，`src/codist/claims.py:190`）：不可解析 `claims.json` 的重检修法强制带了 `--project` 且未转发 `--strict` / `--json`。
    - `F-33`（`BIZ_WIRING_STRICT_PARSE_MISSING`，`src/codist/claims.py:178`）：缺失文件的 `init` 修法用独立 token 传 `--claims '<path>'`，若文件名以 `-` 开头会被 argparse 当成选项。
    - `F-34`（`ARCH_DUPLICATE_TRUTH / R22`，`.tmp/recover_drw0065_first_pin.py:142`）：前置阶段历史首钉恢复脚本将事后快照同时用作 before/after，未纳入零写证据判定（属 `.tmp/**` 禁写集）。
  - **P3（29 条）**：`F-02`–`F-30`（`BREAK_UNDECLARED_FILE`），对应随提交 `7b47672d` 混入累计包的 29 个未声明前置阶段路径。

### 根因补充（含 `_verify_red_evidence` 连锁风险）

1. 首轮运行时间为 `2026-12-07T08:22:09Z`–`08:30:18Z`；宿主于 `08:25:20Z` 执行 V3 基线同步提交 `7b47672d`，将原本未入 Git 索引的 30 个 `.tmp/**` 与 `dispatch/M10/**` 文件纳入跟踪；`08:26:59Z` 生成累计包时 `_extract_snapshot` 将这 30 个新增跟踪文件一并打入 `code-bundle.json` 与 `task.diff`。
2. 除 `F-01` 外，只读核查 `src/codist/worker_receipt.py:397-400` 发现：提交门 `_verify_red_evidence` 用 `min(mtime of non-tests files in bundle.changed)` 与红收据 `C-01.out` 比对先后。实测：
   - `dispatch/DRW-0065/T01/run/C-01.out`：`mtime_ns=1796631935450724100`
   - `src/codist/claims.py`：`mtime_ns=1796631974083534000`（晚于红收据 38.6s，符合先红后绿）
   - `src/codist/claims_check.py`：`mtime_ns=1796631974082994700`（晚于红收据 38.6s，符合先红后绿）
   - `.tmp/register_drw0065.py`：`mtime_ns=1796624370970373300`（早于红收据约 2 小时）
   因此只要这 30 个前置 `.tmp/**` 路径仍留在 `code-bundle.json` 的 `changed` 中，不仅 `F-01` 无法通过代码评审，后续验收阶段也会在 `_verify_red_evidence` 上误报 `red evidence is not older than implementation`。

## propose(continue)

建议督导按以下方案处置后执行一次有界续派：

- **方案 A（推荐）**：宿主保留原包与原始红/绿门禁收据作为审计留痕，核对 `7b47672d` 基线与当前 T01 三份声明文件字节后，由宿主重新生成仅包含 `src/codist/claims.py`、`src/codist/claims_check.py`、`tests/test_remediation_claims.py` 三份实际改动的洁净 `code-bundle.json` 与 `task.diff`（并在最新 ledger head 暂存），再有界续派完成宿主自审与 `report.md` 落盘。（如需同时顺手消除 `F-32`/`F-33` 两项 `claims.py` 的 P2，可在裁决中明确授权续派修改 `claims.py` 与 `tests/test_remediation_claims.py`，由续派按标准重打包并复审；若保持冻结三文件字节，则 `F-32`/`F-33`/`F-34` 由督导按 P2 落账。）
- **方案 B**：不重新打包而仅对 `F-01` 做正式裁决；但须注意该方案仍无法绕过 `_verify_red_evidence` 对 `bundle.changed` 最小 `mtime` 的校验，故推荐方案 A。
