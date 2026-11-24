STATUS: done

# M9-RENUM 施工报告（PRD rev42 → rev40 单调重编号）

## 1. 结论摘要

已按 `dispatch/M9/RENUM/prompt.md` 完成 `prd/PRD-0001.md` 的两处定点修改，保持与账本已注册最大版本（rev39，seq 418）单调递增：

- 机器块仅修改 `"revision": 42 → 40`（现 L103），其余全部 JSON 字段逐字节未动；`prd_hash` 变为 `54fae0aff72f32e36cdd1bfa88491ec106980b3c5c6408368ec4cfddf70284cd`。
- 版本记录区原 rev42 / rev41 / rev40 三行（原 L3–L5）已合并为单行 `> 版本记录：**rev40**（2026-11-25）M9 立项定稿…`（现 L3），并浓缩保留 r1–r3 全部具体修法描述。
- `verify_prd.py prd/PRD-0001.rev39.json` 退出 **`0`**：`rev=40 reqs=181 acs=207 max_stmt=300`、`criterion/cases bijective: True []`、changed 仍是 M9 的 `REQ-172…REQ-181` 与 `AC-198…AC-207`、`top-level fields otherwise same`。
- `codist.prd check prd/PRD-0001.md` **不再报 `E_REVISION_NOT_MONOTONIC`**；当前仅剩 `E_PRD_BASELINE_PIN`（1 条 block：基线 `docs/prd-contract-baseline.json` 仍钉 `rev42 c9e6b72dfb38…`，重冻为 `rev40 54fae0aff72f…` 后连带的 109 条 `E_AC_UNVERIFIABLE` 将回落为 `E_PRD_CONTRACT_DEBT` warn）以及 51 条 `E_AC_UNREACHABLE` warn（含 M9 46 条）。
- 需提示督导：`E_CONFIRMATION_STALE` 未触发（0 条），原因是文件中已有 rev42 时签过的 `confirmation`（`digest = 5f84903d…` 未变），但其 `authorization` 字串仍为 `operator@2026-11-25:supervisor-handover#PRD42`，建议督导重签时一并更新。

## 2. 修改落点（`prd/PRD-0001.md`）

| # | 位置 | 改动内容 |
|---|---|---|
| 1 | L3–L5 → L3（`+1/-3` 行） | 将原 rev42 / rev41 / rev40 三行合并为指定的一行 `rev40` 定稿记录，并在行尾浓缩保留 r1（消除与 REQ-08/38/72/142 冲突、补齐 criterion/cases 一一对应）、r2（REQ-172 改新事件 `dispatch.reconciled` 不碰 `dispatch.ended`、AC-200 零次口径与风险 note、AC-206 旧消费者读同一事件、AC-204 分 stage 验 L4、REQ-179 计数去重）、r3（REQ-179 修轮去重键 `dispatch_id ↔ run_id` 映射、AC-205 c5 判据）全部修法。 |
| 2 | 原 L105 → 现 L103（`+1/-1` 行） | `"revision": 42` → `"revision": 40`（仅此一处数字）。 |

## 3. 验收实测结果

| 命令 | 退出码 | 结果摘要 | 原始输出 |
|---|---:|---|---|
| `py -X utf8 dispatch/M9/verify_prd.py prd/PRD-0001.rev39.json` | **0** | `rev=40 reqs=181 acs=207 max_stmt=300`；`criterion/cases bijective: True []`；changed 仍是 M9 10 REQ + 10 AC；`top-level fields otherwise same`。 | `run/01-verify-prd.out` |
| `py -X utf8 -m codist.prd check prd/PRD-0001.md` | **2** | `E_REVISION_NOT_MONOTONIC=0`、`E_CONFIRMATION_STALE=0`；`block=110`（`E_PRD_BASELINE_PIN×1` + 连带 `E_AC_UNVERIFIABLE×109`）；`warn=51`；**M9 条款 0 block**（仅 46 条预期 `E_AC_UNREACHABLE` warn）。 | `run/02-prd-check.out` |
| `py -X utf8 -m codist.sources check --prd prd/PRD-0001.md` | **0** | `codist：全部章节都有判定`。 | `run/03-sources-check.out` |

## 4. 禁区核对

- 唯一受管修改：`prd/PRD-0001.md`；本轮产物：`dispatch/M9/RENUM/{receipt.md, report.md, gates.log, run/*}`。
- 未触碰其它目录、未执行任何 Git 操作、未跑全量测试套件。
- 详细哈希与原始命令流水见 `dispatch/M9/RENUM/receipt.md` 与 `dispatch/M9/RENUM/gates.log`。
