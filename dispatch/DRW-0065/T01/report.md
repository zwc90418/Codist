STATUS: done

# DRW-0065/T01 · 普通 claims target 归一化与非法形态拒绝

本班按 `dispatch/DRW-0065/T01/adjudication-r6.md` 与 `dispatch/DRW-0065/T01/resume-request-r6.json` 使用洁净累计包（`dispatch/DRW-0065/T01/code-bundle.json`，`sha256=91fb3d465e640ec25323f63593d35cf7afa01e182a938884e1e90a2ecf80d097`）完成全部 17 项注册门禁核验与第 1 轮宿主自审。正式评审报告 `reviews/D-50d9b5853ede4264bb8c66ea157a0671.json` 结论为 **`pass-with-notes`**（**P0 = 0，P1 = 0，P2 = 4，P3 = 0**），已通过官方 `codist.review check`。

## 本班标识与实现范围

- Dispatch ID：`D-50d9b5853ede4264bb8c66ea157a0671`
- Run ID：`45382f5143c8474f903b5cae450044d6`
- 目标：`DRW-0065/T01`（`fix-only`，`worker_type=code`，`attempt=6`，`REQ-212` / `AC-238`）
- 累计包：`dispatch/DRW-0065/T01/code-bundle.json`（1047 字节，`sha256=91fb3d465e640ec25323f63593d35cf7afa01e182a938884e1e90a2ecf80d097`）与 `dispatch/DRW-0065/T01/task.diff`（16103 字节，`sha256=0965b281fdc310d03544b6a9a4cbce673858bc69a4221df2c1001181ba2aa49d`），`changed == declared`，`undeclared=[]`。
- 本班保持既有 T01 三份声明文件字节与 mtime 不变（不改动冻结实现，未声称修复 P2）：
  - `src/codist/claims_check.py`（334 行，17002 字节，`sha256=a14a9267cee1416c2fe4e9f61e22d19937671b33faee6582c88f92ccb98b3fb6`）
    - `src/codist/claims_check.py:95-99`：`_ordinary_target(raw)` 普通路径唯一 `target` 归一化入口（字符串 `strip()` 判空；单元素字符串列表展平并 `strip()` 判空；其余非法形态返回 `None`）。
    - `src/codist/claims_check.py:117-129`：普通 `prd` / `to_prd` 分支共用 `_ordinary_target`；非法形态返回专属 `E_CLAIM_SHAPE` `message` 与 `fix`（不改全局 `CLAIM_FIX["E_CLAIM_SHAPE"]`）；合法未知编号仍报 `E_CLAIM_TARGET_UNKNOWN`；仅 `prd` 且摘要未漂移时计入 `claimed`，`to_prd` 不认领。
    - `check_strict` 与 `_strict_targets` 及 `merged` 链未改动。
  - `src/codist/claims.py`（220 行，8998 字节，`sha256=074c6f68ca924cb3332fc768e1ff34999c9842e6159546b831af19942118cdc2`）
    - `src/codist/claims.py:15`、`src/codist/claims.py:51-56`：`CLAIM_SHAPE_CODE` 与 `_fix_arg` 参数引用。
    - `src/codist/claims.py:172-192`：缺失 `claims.json` 与不可解析 `claims.json` 两类提前拒绝均退出 2，stderr 首行写入 `E_CLAIM_SHAPE: <detail> | fix: ...`，普通与 `--json` 模式保留原 stdout 文本。
    - `src/codist/claims.py:207-216`：普通/严格 `check` 发现阻塞项时将首条拒绝码、`path`、`message` 与 `fix` 写入 stderr 首行，保留既有 stdout 文本与 `--json` 输出契约并退出 2。
  - `tests/test_remediation_claims.py`（218 行，11108 字节，`sha256=b36fdc54e1ddf87529012e5a88a6611676f0aebb0fb4b0699483022fd56b459d`）
    - `tests/test_remediation_claims.py:27-218`：`ClaimsTargetNormalization` 覆盖 `AC-238/c1–c5`、W-01/W-02 永久负例与红探针包装、缺失/不可解析文件 CLI 双模式提前拒绝、`strict` fix golden 与 `tests/test_claims_strict.py` 字节基线锁定。
- `tests/test_claims_strict.py` 未改动（26227 字节，`sha256=d2c57a1a64d551c71c701e8e4b77fc7ae0760680d993a4330513ec800cf9eba5`）。
- 只读核验 `python -X utf8 -m codist.arch check arch/ARCH-0001.md` 退出码 `0`（`arch.line_limit: 400`，仅既有 `W_ARCH_BUDGET_UNCALIBRATED` 告警）。

## 门禁证据

全部 17 项注册门禁均满足预期退出码，已登记于 `run/workers/45382f5143c8474f903b5cae450044d6/gate-results.json`：

- 6 项红门禁（`C-01`/`C-02`/`C-03`/`C-11`/`C-12`/`C-09`，预期退出 `1`）：沿用首轮实现前原始红收据（均为 `Ran 1 test` + `FAILED (failures=1)`，`dispatch/DRW-0065/T01/run/C-*.out` 原字节与早于实现文件的 mtime 未动），原字节复制到 `run/workers/45382f5143c8474f903b5cae450044d6/command-output/`。
- 11 项绿门禁（`C-04`/`C-05`/`C-06`/`C-07`/`C-08`/`C-10`/`C-13`/`C-14`/`C-15`/`C-16`/`C-17`，预期退出 `0`）：本班逐条实跑通过，输出落盘至 `run/workers/45382f5143c8474f903b5cae450044d6/command-output/C-*.out`，并在宿主自审完成后同步至 `dispatch/DRW-0065/T01/run/C-*.out`。

| 门禁 | 阶段 | 退出码 | 命令 | 输出 | sha256 |
|---|---|---|---|---|---|
| C-01 | red | 1 | `{python} -m unittest tests.test_remediation_claims.ClaimsTargetNormalization.test_prd_string_trim_and_single_element_list` | `run/C-01.out` | `8a7c5145a5657f4f45e889a635c773372681d9893780262c636fb0c5bcb30698` |
| C-02 | red | 1 | `{python} -m unittest tests.test_remediation_claims.ClaimsTargetNormalization.test_to_prd_single_element_list_not_claimed` | `run/C-02.out` | `817a25bcb1eb298e13d759c49293c2a69e6e95faa49a1db0f9eee29d031bf564` |
| C-03 | red | 1 | `{python} -m unittest tests.test_remediation_claims.ClaimsTargetNormalization.test_invalid_shapes_report_claim_shape` | `run/C-03.out` | `4100275094fc60fb343cac8bb952b7c58adfa33d5cc228eb4cf598c2a1200b21` |
| C-11 | red | 1 | `{python} -m unittest tests.test_remediation_claims.ClaimsTargetNormalization.test_invalid_shapes_red_probe` | `run/C-11.out` | `87e8f21a4e841836392bc3fc77c68dbfc34fa0711f9d980ac8a560f5d90b9c93` |
| C-12 | red | 1 | `{python} -m unittest tests.test_remediation_claims.ClaimsTargetNormalization.test_claims_cli_stderr_red_probe` | `run/C-12.out` | `e0ccab98e827dffb829d7605647205a454c5b3429b859ae597ebc3d395df75ca` |
| C-09 | red | 1 | `{python} -m unittest tests.test_remediation_claims.ClaimsTargetNormalization.test_unknown_target_after_normalization` | `run/C-09.out` | `55d6c81b2ddb38f201dc63257093cb5f68b2160a6949a77597a77c244bd09539` |
| C-04 | green | 0 | `{python} -m unittest tests.test_remediation_claims.ClaimsTargetNormalization.test_prd_string_trim_and_single_element_list` | `run/C-04.out` | `1a52ff93b2b7c8bc576900f70c9062f5baedb573cf55507ec33070c999cd9b12` |
| C-05 | green | 0 | `{python} -m unittest tests.test_remediation_claims.ClaimsTargetNormalization.test_to_prd_single_element_list_not_claimed` | `run/C-05.out` | `1a52ff93b2b7c8bc576900f70c9062f5baedb573cf55507ec33070c999cd9b12` |
| C-06 | green | 0 | `{python} -m unittest tests.test_remediation_claims.ClaimsTargetNormalization.test_invalid_shapes_report_claim_shape` | `run/C-06.out` | `aa159611c21dd7128c27f5a560f14035309a60547d1f13a169659a4441cfbb91` |
| C-07 | green | 0 | `{python} -m unittest tests.test_remediation_claims.ClaimsTargetNormalization.test_strict_and_merged_regression tests.test_claims_strict` | `run/C-07.out` | `73b3d5855b12e86cdde155f4a13d7f10c17b134467683a8b0f22d1c026fdda29` |
| C-08 | green | 0 | `{python} -m unittest tests.test_claims_check tests.test_claims_gate tests.test_claims_e2e tests.test_claims_backfill tests.test_anchor_claims` | `run/C-08.out` | `3935d1bb26df90f4d1b7c1b04ae18f8ff4b956a5dadd2ebb79f750ff9e0de0ff` |
| C-10 | green | 0 | `{python} -m unittest tests.test_remediation_claims.ClaimsTargetNormalization.test_unknown_target_after_normalization` | `run/C-10.out` | `725204ecc3e40946126c9f07f3a5da8da646be67397101dd184829cb0a5f6243` |
| C-13 | green | 0 | `{python} -m unittest tests.test_remediation_claims.ClaimsTargetNormalization.test_invalid_shapes_red_probe` | `run/C-13.out` | `1a52ff93b2b7c8bc576900f70c9062f5baedb573cf55507ec33070c999cd9b12` |
| C-14 | green | 0 | `{python} -m unittest tests.test_remediation_claims.ClaimsTargetNormalization.test_claims_cli_stderr_red_probe` | `run/C-14.out` | `e324182186ab37e3b6a28f8927d757e6e8c7329d00dddb81845005230f097550` |
| C-15 | green | 0 | `{python} -m unittest tests.test_remediation_claims` | `run/C-15.out` | `7bfdbd63ebf0e6a29471ff9510b5661a6a824aa45409624a73f06a32647e26e4` |
| C-16 | green | 0 | `{python} -m unittest tests.test_remediation_claims.ClaimsTargetNormalization.test_invalid_shapes_permanent_negative` | `run/C-16.out` | `1a52ff93b2b7c8bc576900f70c9062f5baedb573cf55507ec33070c999cd9b12` |
| C-17 | green | 0 | `{python} -m unittest tests.test_remediation_claims.ClaimsTargetNormalization.test_claims_cli_stderr_permanent_negative` | `run/C-17.out` | `156f3e5509d1efefffc65f643db9ba9170b2da9a58a3e97c13c405e73e5eedaa` |

## 轮内自审结果（第 1 轮，通过）

- 请求：`dispatch/DRW-0065/T01/review-request-1.json`（`round=1`，`request_sha256=02fbe439a849cde447676432fc080bed79a2cb0107a0471aa75cc5f749a28bea`）
- 回执：`dispatch/DRW-0065/T01/review-result-1.json`（`status=completed`，`ok=true`，`exit_code=0`，匹配 `bound_dispatch_id=D-50d9b5853ede4264bb8c66ea157a0671`、`bound_run_id=45382f5143c8474f903b5cae450044d6`、`round=1`、`request_sha256`）
- 报告：`reviews/D-50d9b5853ede4264bb8c66ea157a0671.json`（`sha256=e51a33cb627cfb5b1e72e133d04bda08c8435edd57b9cbabd542b453aec66f4a`），`python -X utf8 -m codist.review check reviews/D-50d9b5853ede4264bb8c66ea157a0671.json` 输出 `review check: type=code root=. records=ok`（退出码 0）。
- 结论：`pass-with-notes`；计数：**P0 = 0，P1 = 0，P2 = 4，P3 = 0**；`AC-238/c1–c5` 与 `REQ-212` 全部覆盖。
- P2 完整清单（按规则完整交督导落账，worker 不自挂债）：
  1. `F-01`（`P2`，`BIZ_AC_MISMATCH`，`src/codist/claims.py:177`）：缺失 claims 文件的修复命令（及第 190 行不可解析文件的复查命令）将 `--claims` 与文件名输出为两个独立参数，以连字符开头的文件名（如 `-draft.json`）在去引号后会被 argparse 误判为选项。
  2. `F-02`（`P2`，`BREAK_API_CHANGED`，`src/codist/claims.py:190`）：修复不可解析文件后建议的复查命令省略 `--strict`，且在原调用省略 `--project` 时强制指定文件父目录，可能切换检查模式或覆盖文件内 `project` 设置。
  3. `F-03`（`P2`，`BIZ_AC_MISMATCH`，`src/codist/claims.py:209`）：条款键中包含换行符（LF）时原样拼入 stderr，会把 `| fix:` 移出 stderr 首行。
  4. `F-04`（`P2`，`BIZ_AC_MISMATCH`，`src/codist/claims.py:170`）：PRD 不可用或条款目录不存在时，`claims check` 的内置 `E_INPUT` 提前退出分支（退出 3）仍只写 stdout，缺 stderr 首行与修法。

## 边界与禁止写集核对

- 未碰目录与路径：`ledger/**`、`prd/**`、`arch/**`、`drawings/**`、`reviews/**`、`docs/claude/**`、`.git/**`、`.codist/**`、`.tmp/**`、`dispatch/DRW-0064/**`、`dispatch/M10/**`、`dispatch/briefs/**`、`run/supervisor/**`、`run/inbox/**`、`run/channel-probes.jsonl`、既有只读测试（`tests/test_claims_*.py`、`tests/test_anchor_claims.py`）、`dispatch/DRW-0065/T01/code-bundle.json`、`task.diff`、`review-result-*.json`、`adjudication-*.md`、`resume-request-*.json` 及所有其他禁止写集。
- **没 Git**：未执行任何写 Git 操作。
- 未宣告验收、未改账本、未改注册表、未启用宿主 Goal 或自循环。
