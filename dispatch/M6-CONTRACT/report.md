STATUS: done

# M6-CONTRACT 报告

## 结论

已注册 PRD rev31 的 AC-141 契约债做成**可枚举的棘轮基线 + 新增即阻断**：117 条存量
block 降级为逐条带 `owner`/`due`/`reason` 的 warn（`E_PRD_CONTRACT_DEBT`），
`prd check` 恢复 **exit 0**（block=0）；基线按 `(PRD-0001, rev31, f90f4a5e…)` 钉版本，
PRD 升版即 `E_PRD_BASELINE_PIN`，基线条目被修好必须删除（否则
`E_PRD_BASELINE_STALE`）。没有给存量开豁免，也没有重写 M1–M5 已收口的验收形态。

## 证据（`dispatch/M6-CONTRACT/run/`，逐条与 `gates.log` 一致）

| # | out | 结果 |
|---|---|---|
| 01 | `run/01-prd-check.out` | **exit 0**；190 findings = **117 warn `E_PRD_CONTRACT_DEBT` + 73 warn `E_AC_UNREACHABLE`，block = 0** |
| 02 | `run/02-prd-strict.out` | **exit 2（设计如此）**：`--strict` 是“所有 warning 升 error”的既有开关，有 190 条 warn 就退 2；输出与 01 逐字节相同（`sha256=cf11a1bd…`） |
| 03 | `run/03-baseline-tests.out` | exit 0，`Ran 12 tests … OK` |
| 04 | `run/04-manual-policy.out` | exit 0，`Ran 5 tests … OK`（`ManualPolicy` 五条断言未改） |
| 05 | `run/05-unittest-all.out` | exit 0，`Ran 2604 tests … OK`（T01 后 2592 + 本轮新增 12） |
| 06 | `run/06-drawing.out` | exit 0 |
| 07 | `run/07-plan.out` | exit 0 |
| 08 | `run/08-claims.out` | exit 0 |
| 09 | `run/09-registry.out` | exit 0 |
| 10 | `run/10-review-debt.out` | exit 0 |

`gates.log` 由 `run/evidence.py` 追加：每行 `NN name exit=… out=… sha256=<64 位>
cmd=…`，无人工补记。

## 基线计数（与落盘一一对应）

`docs/prd-contract-baseline.json`：57 条 = `manual_fields` 30（对应 90 条 finding）
+ `two_criteria` 12 + `readonly_command` 15；真实 findings 117 条。用独立脚本重算
`PRD-0001.md` 的 `(ac_id, rule)` 集合，与基线**逐个相等**（无 stale、无新增）。
M6 的 4 条 manual（AC-40/43/46/47）due=`2026-11-30`，其余 53 条
due=`2026-12-31`。细节见 `receipt.md` §2。

## 只读能力表

本轮新增放行 **0 条**：`codist.plan --check` 会创建 `ledger/.lock`
（`ledger_store.py:435` `O_CREAT`），且 `ManualPolicy` 的 AC-141/c4 已验收断言把它
列为必须拒绝；`findings`/`rules`/`review`/`supervisor` 模块尚不存在；`drawing check`
不带 `--stage list` 会经 `_commit` 写产物/事件/registry；`rotate`/`recover`/`init`/
`prd confirm`/`claims init --write` 真写盘。以上全部进基线，逐条 file:line 见
`receipt.md` §3。派工 §2.3 与 §2.6 的冲突（放行 plan vs 不改弱 `ManualPolicy`）按
硬规矩 6 取舍为“不改验收、不放行”，请督导裁决。

## 自评审

- `dispatch/M6-CONTRACT/codex-r1.md`：**P0/P1/P2 = 0/0/0**，P3 记录 3 条。
- P3 要点：评审环境 `py.exe` 报 “No installed Python found”，所以评审者**没有复跑
  测试套件**（按派工要求也不该跑），只读既有收据；它核对 57 条基线 / 117 条 finding /
  0 block / 2604 tests 与 `run/` 落盘一致。本报告引用的计数与 `gates.log` 中的
  `exit=`/`sha256=` 行一致。
- 无 P0/P1/P2 需要修，故未发起 r2；`codex-r1.md` 已落盘后才写本报告。

## 剩下未做（按派工）

- PRD rev32 补 M6 的 4 条 manual（AC-40/43/46/47）字段由**督导安排**；清完必须从
  基线删这 4 条，否则 `E_PRD_BASELINE_STALE`。
- 5 个基线码并入 `codist.codes.CODES` + `docs/PRD.draft.md` §5.2：需改 `docs/`，
  超出本轮写入范围（硬规矩 1），留待督导允许的轮次。
- 117 条债的逐条清退（owner=supervisor，2026-11-30 / 2026-12-31 到期）。

## 没碰的目录 / 没 Git

- 未改：`prd/`、`arch/`、`drawings/`、`ledger/`、`reviews/`；`tests/test_m5b_checks.py`
  的 `ManualPolicy` 五条断言。
- 只写：`src/codist/`、`tests/`、`docs/prd-contract-baseline.json`、
  `dispatch/M6-CONTRACT/`。
- 全程未执行任何 Git 写操作（无 add/commit/reset/checkout/clean）。
