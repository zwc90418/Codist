STATUS: done

## ① 改了什么

- `src/codist/closure.py:39-40`：保持总行数不变（1438 行 ≤ 棘轮上限 1440），更新 `SUITE_TIMEOUT = 1800` 上方两行注释，明确区分 `unittest discover -s tests -t .` 的历史测量（3454 tests / 970–1132s，原 600s 超时，选 1800s 依据）与 M7B 终验（3455 tests / 1202.5s，1800s ≈ 1.50×）；移除不成立的 `>1.5x` 表述。未动 `EVIDENCE_TIMEOUT = 120` 及其注释，未改任何常量或语义。
- `tests/test_closure_idempotent.py:154`、`tests/test_closure_idempotent.py:160`：更新 `test_gate_liveness_and_suite_timeouts_cover_measured_runtime` 文档串并在 `>= int(1132 * 1.5)` 断言前补充一行注释，标明 `1132s` 是当初选 1800s 时的历史防回退基线（3454 tests），非最新终验实测（M7B 3455 tests / 1202.5s）；断言表达式与常量值不变。
- 未改动 `drawings/**`、`arch/**`、`ledger/**`、`prd/**`、`docs/TODO.md`、`dispatch/M7B/OPS-LOG.md`。

## ② 证据命令与结果

环境变量：`$env:PYTHONPATH='src'; $env:PYTHONIOENCODING='utf-8'`。本机 Windows 裸 `python` 为商店占位符（退出 9009），按 `AGENTS.md` 不假定裸 `python` 的约束使用 `py`（Python 3.12）运行全部五条命令：

| # | 命令 | 退出码 | 关键输出 |
|---|---|---|---|
| 1 | `py -m unittest tests.test_closure_idempotent` | `0` | `Ran 20 tests in 1.248s` / `OK` |
| 2 | `py -m codist.arch check arch/ARCH-0001.md` | `0` | `W_ARCH_RATCHET_APPROVED /ratchet/src/codist/closure.py: src/codist/closure.py 从 1211 增到 1438，审批上限 1440`（无阻塞，closure.py ≤ 1440） |
| 3 | `py -m codist.impact_cone check` | `0` | `impact@2 校验通过（全仓）` |
| 4 | `py -m codist.portability check --all` | `0` | `清理 0 处，冻结 74 处` |
| 5 | `py -c "print(sum(1 for _ in open('src/codist/closure.py',encoding='utf-8')))"` | `0` | `1438`（≤ 1440） |

未跑全量套件（`unittest discover`），符合派工要求。

## ③ 提交哈希

- 提交：`4b61c13`（完整：`4b61c13fd6babf71244013769884f7ca2930ac67`）
- 父提交：`341bd64`（`6b68782` 之后督导已提交 `astra-r1` 与 `adjudication.md`）
- 提交信息：`M7B 收口后修补：超时注释区分历史测量与本轮终验（评审 P2）`
- 暂存文件：仅 `src/codist/closure.py`、`tests/test_closure_idempotent.py`（`2 files changed, 4 insertions(+), 3 deletions(-)`）

## ④ 未决项

- 无。
- 备注：入场前工作区已有未暂存改动 `drawings/DRW-0016.md` 及既有未跟踪派工目录，均未触碰；本次仅提交上述两文件，并在提交后落盘本回执。
