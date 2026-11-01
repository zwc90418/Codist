# 派工记录：DRW-0002 / T08

| 项 | 值 |
|---|---|
| 合同 | `drawings/DRW-0002.md` rev15（`drawing_hash = 3e0cc28c…`，账本 seq 61），钉 PRD-0001 rev11 |
| 任务 | T08「PRD 侧契约：术语、闭集名字、锚点基线」（REQ-28/41/52/53/60；AC-38/39/57/68/69/76） |
| 前置 | T01–T07 已收口；**757 tests OK / 0 skip**；`prd check` = 0 退出、17 条 warning（全 `E_AC_UNREACHABLE`） |
| 派工时 HEAD | `2f60443` |
| 任务书 | `dispatch/DRW-0002/T08/prompt.md` |
| 施工者 | DSH 子代理（本机无外部桥脚本；用 harness 原生子代理 = 干净上下文的新会话）。id 待督导第一次收工后补记 |
| 派工时间 | 2026-11-01 16:20 +08 |

## 为什么现在派

T07 之后注册锁已打开，T08 是 M1 收口前唯一还缺机器收据的任务：AC-57（术语表）没有判定，`docs/anchors.baseline.json` 不存在，`sources baseline --write` 不存在。T08 交付后 M1 的 `blocked_by` 只剩旧机凭据一条外部项。

## 写权限（任务书 §3）

- `authority_of` → `prd#main`（`prd.py`）、`prd_checks#check_glossary`（`prd_checks.py`）、`sources#check_baseline`（`sources.py`）。
- `created` → `docs/anchors.baseline.json`、`tests/test_anchor_baseline.py`、六份夹具。
- **督导批准的最小越权（R1）**：`codes.py` 只加 `E_TERM_UNDEFINED`/`E_TERM_NO_SOURCE` 两条；`sources_model.py` 只加 `SOURCE_CODES["E_ANCHOR_MISSING"]` 一行。理由：这两处是"码表登记"而非逻辑，合同把它们算在 T08 的码上却没给写权；先按 R1 放行，合同缺口挂 G-49 到 rev16。
- 禁止：`prd/**`、`drawings/**`、`ledger/**`、`reqdiscuss/**`、`docs/**`（除基线文件）、`prd_schema.py`、`prd_consistency.py`、别的任务的文件。

## 期望的 C 表（合同原文）

| C | 命令 | 退出码 |
|---|---|---|
| C-01 | `{python} -m unittest tests.test_anchor_baseline` | 0 |
| C-02 | `{python} -m codist.sources baseline --write` | 0（真仓库落盘） |
| C-03 | `{python} -m codist.sources check --prd prd/PRD-0001.md` | 0 |
| C-04 | `{python} -m unittest tests.test_prd_checks` | 0 |
| C-05 | `{python} -m unittest tests.test_sources` | 0 |
| C-06 | `{python} -m codist.prd check prd/PRD-0001.md` | 0，warning 仍 17 条 |

## 督导额外钉的口径（任务书 §5）

- **术语表**：PRD 正文「术语表 / glossary」段落里的第一张表；表头必须有术语/定义/来源三列；使用侧按"反引号 + 全大写 token"判；**没有该段落就整段跳过**（rev11 因此仍绿，PRD rev12 由 operator 补表）。
- **锚点基线**：`docs/anchors.baseline.json`（`codist/anchors-baseline@1`）；`sources check --prd` 默认加载、缺文件硬拒；重建前按旧基线做单调性校验（丢锚点 / `prd`→`undecided` 降级 → 拒）；拒时旧字节保留；同内容不重写。
- **D-02/D-03 已存在**（`prd_consistency.py`），本任务只补收据，不改实现、不放宽判据。

## 已知风险

- 基线硬拒会让 `tests/test_sources.py` 里所有 `--prd` 的临时 root 用例变红；处置是给临时 root 造基线夹具，**不是**放宽判据。
- 术语表判定对真实 PRD 是"惰性"的（rev11 无表）；这是刻意过渡，收据里必须写明，不许说成"已在真实 PRD 上生效"。
- `E_ANCHOR_MISSING` 与两个术语码的登记点在未声明模块里，`scope_drift` 会把 R1 的两个文件点名；收据里必须单列。
