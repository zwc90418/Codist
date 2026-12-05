# M6-CONTRACT 回执

依据：`AGENTS.md` R1（冻结现状基线、新增即阻断、例外必须有 owner + 到期日）、
`REQ-63` / `REQ-88`（存量棘轮）、`REQ-115` / `AC-141`（command/manual 边界判据）。
本轮是督导授权的修复轮，不改 `prd/`、`arch/`、`drawings/`、`ledger/`、`reviews/`。

## 1. 改动 → file:line → 依据

| 改动 | file:line | 依据 |
|---|---|---|
| 新增 `rule` 闭集常量（`manual_fields` / `two_criteria` / `readonly_command`） | `src/codist/closure_model.py:37-40` | AC-141 c1–c4；R1 基线按 `(ac_id, rule)` 匹配 |
| policy finding 自带 `rule`（判据自己产出，基线不解析 message） | `src/codist/closure_model.py:416-425` | R4 单一事实来源 |
| 三处判据写入 rule：两判据 / manual 字段 / 只读命令 | `src/codist/closure_model.py:541,550,583,604,625` | AC-141 c1/c2/c3/c4 |
| 基线 schema、`rule` 闭集、5 个基线码（含 fix/severity） | `src/codist/prd_contract_baseline.py:48-87` | R1；R6 错误分类 |
| `BaselineItem`（`due` 解析成 `date`） | `src/codist/prd_contract_baseline.py:90-99` | R1 |
| 读盘分层：`load()` 只读盘；坏 JSON/不可读按形状错交回 | `src/codist/prd_contract_baseline.py:115-135` | 纯判定/读盘分离 |
| 纯判定 `evaluate(findings, block, baseline, *, today)`：命中→warn、未命中→block、stale/overdue/shape | `src/codist/prd_contract_baseline.py:137-207` | R1；AC-141；`today` 可注入 |
| pin 判定：`(prd.id, prd.revision, prd.hash)` 不符 → `E_PRD_BASELINE_PIN`，全量不降级 | `src/codist/prd_contract_baseline.py:209-239` | R1“升版强制重估债” |
| 条目形状：owner/due/reason、rule 闭集、ISO 日期、重复键 → `E_PRD_BASELINE_SHAPE` | `src/codist/prd_contract_baseline.py:241-313` | R1 例外必须有 owner + 到期日 |
| finding → `(ac_id, rule)` 映射与 warn 文案（带 owner/due） | `src/codist/prd_contract_baseline.py:315-357` | AC-141；R1 |
| `check_file` 接线；只对 `<root>/prd/` 内 PRD 套基线 | `src/codist/prd.py:115-158` | R1；避免用项目基线误 PIN 外部夹具 |
| “今天”规范化；CLI 传 `date.today()` | `src/codist/prd.py:160-169`、`src/codist/prd.py:691` | 可注入时钟（R22） |
| 冻结基线文件（57 条） | `docs/prd-contract-baseline.json` | R1；REQ-63/88 |
| 新增 12 个测试（6 方向 + 真实 PRD 一一对应 + 码闭集） | `tests/test_prd_contract_baseline.py` | M1：实现 + 检查 + 收据 |
| 5 个既有测试改回 exit 0（不是放宽） | `tests/test_m5_gates.py:33`、`tests/test_prd_fail_on.py:138`、`tests/test_cli_exit.py:98`、`tests/test_contract_e2e.py:235,373`、`tests/test_ledger_busy_real.py:107` | 派工 §4；AC-141 基线降级 |
| 证据运行器（工具追加 `gates.log`） | `dispatch/M6-CONTRACT/run/evidence.py` | 硬规矩 5 |

## 2. 基线条目数（按 rule）与对应 findings 数

`docs/prd-contract-baseline.json`：pin = `PRD-0001` rev31
`f90f4a5efb589ede30259b73a1ad150a4f7af4aca9a497dffe167d11129f450d`；共 **57 条**。
独立重算 `PRD-0001.md` 的 AC-141 policy findings 得 **117 条**，`(ac_id, rule)` 集合与
基线**逐个相等**（无 stale、无新增、无重复）。

| rule | 基线条目 | 对应 findings | 说明 |
|---|---:|---:|---|
| `manual_fields` | 30 | 90 | 每条 AC 缺 3 个字段（why/judge/due） |
| `two_criteria` | 12 | 12 | AC-64、74、81、84、88、89、90、97、100、109、111、120 |
| `readonly_command` | 15 | 15 | AC-06、13、18、21、23、26、31、41、42、64、65、66、127、129、130 |
| **合计** | **57** | **117** | AC-64 同时命中 `two_criteria` 与 `readonly_command`，故 AC 数 56 |

`owner` 全部 `supervisor`；`due`：M6 的 4 条 manual（AC-40/43/46/47）为 `2026-11-30`，
其余 53 条为 `2026-12-31`。每条 `reason` 都写清“为什么不本轮修”（已收口里程碑不重写
验收形态 / M6 收口前由 rev32 补 / 模块未交付 / 命令真写盘）。

## 3. 只读能力表：本轮新增放行 **0 条**

逐个判断（`codist.drawing check` 特意查了不带 `--stage list` 的写盘路径）：

| 候选 | 结论 | 只读证据 / 反证 |
|---|---|---|
| `codist.plan --check`（AC-42/65） | **不放行，进基线** | `plan.py:57` 取 `Ledger(root).locked()`；`ledger_store.py:435` 用 `os.open(..., O_RDWR\|O_CREAT)` 会创建 `ledger/.lock`，无法证明“不写盘”。另有已验收断言 `tests/test_m5b_checks.py:1921` 明确把它列为必须拒绝的入口 |
| `codist.findings`（AC-26） | 不放行 | `src/codist/findings.py` 不存在（命令报 `E_AC_UNREACHABLE`），没有 file:line 可证明 |
| `codist.rules check`（AC-41） | 不放行 | `src/codist/rules.py` 不存在 |
| `codist.review check/status`、`render --check`（AC-18/21/23） | 不放行 | `src/codist/review.py` 不存在 |
| `codist.supervisor dry-run`（AC-13） | 不放行 | `src/codist/supervisor.py` 不存在 |
| `codist.drawing check`（AC-31，不带 `--stage list`） | 不放行 | full 分支在 `drawing.py:990-999` 调 `_commit`：`drawing.py:1443-1446` 写 artifact/registry 临时文件并 `ledger.append`，`:1460` 写 OWNERS。**会写盘** |
| `codist.ledger rotate`（AC-06/66） | 不放行 | `ledger_store.py:286-306` `rotate` 重命名段文件；`ledger.py` 的 CLI 走写入口 |
| `codist.ledger recover`（AC-64） | 不放行 | `ledger_store.py:492-...` 恢复段并写账本 |
| `codist init`（AC-127） | 不放行 | `bootstrap.py:58-72` 建目录并 `write_bytes` 写 `OWNERS.json` |
| `codist prd confirm`（AC-129） | 不放行 | `prd_registration.py:277` `os.replace` 写 confirmation；`prd.py:_ensure_resign_event` 写账本 |
| `codist.claims init --write`（AC-130） | 不放行 | `claims.py:77-79` 在 `--write` 时 `claims_store.save` |

结论：没有“能逐条用 file:line 证明不写盘/不写账本”的新入口，故不扩张 allow-list；
`rotate / recover / init / prd confirm / claims init --write` 全部进基线。

**需要督导裁决的一处冲突**：派工 §2.3 举例希望放行 `codist.plan --check`，但 §2.6
又禁止改弱 `tests/test_m5b_checks.py` 的 `ManualPolicy` 五条断言（AC-141 已验收），
其中 `test_single_readonly_command_accepted` 把 `codist.plan --check` 列为必须拒绝。
按硬规矩 6（验收不可删）本轮选择**不改该断言、不放行 plan**；`test_plan_segments.py`
因此保留 T01 的单条 policy block 断言（它不是“真实 PRD exit 0”的适配）。

## 4. 测试改回清单（真实 PRD 现在 exit 0）

| 文件 | 改回后的断言 |
|---|---|
| `tests/test_m5_gates.py:33` | `test_real_prd_default_exit_zero`：exit 0 + `E_PRD_CONTRACT_DEBT` + `E_AC_UNREACHABLE`，不再出现 `E_AC_UNVERIFIABLE` |
| `tests/test_prd_fail_on.py:138` | `test_real_prd_default_exit_zero`：exit 0 + 债 warn + 点名 AC-40；`--fail-on E_AC_UNREACHABLE` 仍 exit 3 |
| `tests/test_cli_exit.py:98` | 干净副本 `prd check` exit 0 + 债 warn；`PRD_CHECK` 回到 `COMMANDS` |
| `tests/test_contract_e2e.py:235,373` | EP-08 与其它入口一律 exit 0；`prd check` 0 block、warn 含 `E_PRD_CONTRACT_DEBT`/`E_AC_UNREACHABLE`、债 message 带 owner/due |
| `tests/test_ledger_busy_real.py:107` | 真实持锁下 `prd check` exit 0、无 `E_AC_UNVERIFIABLE`、仍无 `E_LEDGER_BUSY` |
| `tests/test_plan_segments.py:147-161` | **保留**单条 policy block（理由见 §3 冲突） |

`tests/test_m5b_checks.py` 的 `ManualPolicy` 五个测试未改（`run/04` 5 tests OK）。

## 5. 未做 / 留白

- PRD rev32 补 M6 的 4 条 manual（AC-40/43/46/47）字段：按派工由督导安排；清完后
  对应基线条目必须删（否则 `E_PRD_BASELINE_STALE`）。
- 5 个基线码（`E_PRD_CONTRACT_DEBT` / `E_PRD_BASELINE_PIN|STALE|SHAPE|OVERDUE`）
  目前只在 `prd_contract_baseline.BASELINE_CODES` 闭集里，**没有**并入
  `codist.codes.CODES`：硬规矩 1 不允许本轮写 `docs/PRD.draft.md`，而
  `tests/test_codes_have_fix.py` 要求 `CODES` 的每个码都出现在契约文档。并表需要
  督导在允许改 `docs/` 的轮次里做（同一轮加 §5.2 条目 + 改 `test_count_matches_contract`）。
- 若要放行 `codist.plan --check`：需同时改 `ManualPolicy` 的 c4 断言（AC-141 已验收），
  或先让 `plan --check` 不再创建 `ledger/.lock`；二者都超出本轮授权，未做。
- 117 条债按 `owner=supervisor`、到期日 2026-11-30/12-31 逐条清退；本轮只登记不修。
