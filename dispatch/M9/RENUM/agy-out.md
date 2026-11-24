已完成 **M9-RENUM**：将 [PRD-0001.md](file:///F:/codist/prd/PRD-0001.md) 仅做两处定点修改（`revision: 42 → 40` 与合并版本记录三行为一行），未触碰其它目录，未执行 Git 操作。

### 改动核对（[PRD-0001.md](file:///F:/codist/prd/PRD-0001.md)）
1. **版本记录区**（[PRD-0001.md](file:///F:/codist/prd/PRD-0001.md#L3)）：将原 rev42 / rev41 / rev40 三行合并为指定单行 `rev40` 定稿记录，并在行尾浓缩保留 r1–r3 全部具体修法（r1 冲突消除与 criterion/cases 一一对应；r2 `REQ-172` 新事件 `dispatch.reconciled` 不碰 `dispatch.ended`、`AC-200` 零次口径与风险 note、`AC-206` 旧消费者读同一事件、`AC-204` 分 stage 验 L4、`REQ-179` 计数去重；r3 `REQ-179` 修轮去重键 `dispatch_id ↔ run_id` 映射与 `AC-205` c5 判据）。
2. **机器块**（[PRD-0001.md](file:///F:/codist/prd/PRD-0001.md#L103)）：仅改 `"revision": 42` → `"revision": 40`，其余字段逐字节未动（`prd_hash` = `54fae0aff72f32e36cdd1bfa88491ec106980b3c5c6408368ec4cfddf70284cd`）。

### 验收真实输出

1. **`py -X utf8 dispatch/M9/verify_prd.py prd/PRD-0001.rev39.json`**（exit `0`，详见 [01-verify-prd.out](file:///F:/codist/dispatch/M9/RENUM/run/01-verify-prd.out)）：
```text
rev=40 reqs=181 acs=207 max_stmt=300
criterion/cases bijective: True []
baseline rev: 39
changed REQ: ['REQ-172', 'REQ-173', 'REQ-174', 'REQ-175', 'REQ-176', 'REQ-177', 'REQ-178', 'REQ-179', 'REQ-180', 'REQ-181']
changed AC: ['AC-198', 'AC-199', 'AC-200', 'AC-201', 'AC-202', 'AC-203', 'AC-204', 'AC-205', 'AC-206', 'AC-207']
top-level fields otherwise same
```

2. **`py -X utf8 -m codist.prd check prd/PRD-0001.md`**（exit `2`，共 161 条：`block=110`, `warn=51`，详见 [02-prd-check.out](file:///F:/codist/dispatch/M9/RENUM/run/02-prd-check.out)）：
   - `E_REVISION_NOT_MONOTONIC`：**0**（已消除）
   - `E_PRD_BASELINE_PIN`：**1**（`block`，基线仍钉 `rev42 c9e6b72dfb38…`，当前为 `rev40 54fae0aff72f…`）
   - `E_AC_UNVERIFIABLE`：**109**（`block`，因基线未重冻而暂未降级为 `E_PRD_CONTRACT_DEBT` warn 的既有存量债）
   - `E_AC_UNREACHABLE`：**51**（`warn`，含既有 5 条 + M9 46 条；M9 条款 **0 block**）
   - **顺带说明**：`E_CONFIRMATION_STALE` 未触发（0 条），因文件中既有 `confirmation`（[PRD-0001.md](file:///F:/codist/prd/PRD-0001.md#L6121-L6126)）的 `digest` 已是 `5f84903d…` 且 `requirements/acceptance` 未改；但其 `authorization` 仍写 `operator@2026-11-25:supervisor-handover#PRD42`，后续签发时可按需一并重签。

3. **`py -X utf8 -m codist.sources check --prd prd/PRD-0001.md`**（exit `0`，详见 [03-sources-check.out](file:///F:/codist/dispatch/M9/RENUM/run/03-sources-check.out)）：
```text
codist：全部章节都有判定
```

### 交付产物
- [receipt.md](file:///F:/codist/dispatch/M9/RENUM/receipt.md)
- [report.md](file:///F:/codist/dispatch/M9/RENUM/report.md)
- [gates.log](file:///F:/codist/dispatch/M9/RENUM/gates.log)（工具追加流水）
