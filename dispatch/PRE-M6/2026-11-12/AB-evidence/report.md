STATUS: done

## 结论（≤1 屏）

- **三条判据已生效，且只对 `codist/drawing@7`**：red 真测试（`E_STEP_RED_NOT_TEST`）、
  wiring 负例绑闭集错误码（`E_WIRING_NO_NEGATIVE_CODE` / `E_WIRING_NEGATIVE_CODE_UNKNOWN` /
  `W_WIRING_NEGATIVE_REUSED`）、每条 AC 的每个 case 必须被本任务某步点名
  （`E_AC_CASE_UNPROVEN` / `E_STEP_CASE_UNKNOWN`）。六码进 `DRAWING_CODES` 与
  `docs/DRAWING-CODES.md` §8.22；没有新增 REQ/AC。
- **`@6` 零影响**：`set PYTHONPATH=src && py -m codist.drawing check drawings/DRW-0018.md`
  仍 `pass`（exit 0）；
  仓库 17 张已注册图全是 `@5`/`@6`，新判据都有“`@6` 不 emit”的单测（显式放版本 +
  仅按 schema 推导两条路径）。
- **全量**：`py -m unittest discover -s tests -t .` → **2530 条、0 失败、exit 0**
  （改动前实测 2513 条 + 本轮 `StepEvidenceContract` 新增 17 条；prompt 写的 2497
  与当前 HEAD 实测不一致，按实测报告）。
- **目标测试**：`tests.test_m5c_rules tests.test_drawing_codes_have_fix` → 46 条、0 失败、exit 0。
- **skill（B）**：阶段 4 新增「写证据」小节 + red/wiring/case 三条规则 + 一段正例
  （`unittest` + `AssertionError` + `entrypoint:EP-01` + `AC-149/c2`）+ 一段 RUN6 式反例
  （CLI 负例当 red、`expect` 只写退出码）。
- **自评审**：r1 = 2×P2 + 1×P3（case 正则 Unicode 边界、测试绕过 `run_checks`、
  skill prose 过强）；全部修复后 r2 = **P0=0 / P1=0 / P2=0**、无新增 P3。

## 未能证明（形式约束）

三条判据只约束**写法**：`unittest tests.nonexistent`、`error_code` 与真实返回码不一致、
`expect` 点名了但步骤没执行该 case，都不在本轮拒绝；目标存在性/执行归
`E_CREATED_COVERAGE` 与 `codist.closure`（`E_AC_NOT_EXECUTED`）。码表 fix 已写明这一点。
