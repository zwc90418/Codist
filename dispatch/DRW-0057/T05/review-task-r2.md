# 独立评审任务：DRW-0057 rev4 / T05 重跑（r2：Ledger.append 去墙钟 + AC-219/c2 切入口）

你是独立评审者。只读。**不要运行测试套件**（本仓全量套件很慢，会把你挂死）；要判断"某个命令是否真能过"，读测试代码和实现代码，不要执行。唯一允许执行的是 `py -X utf8 -c` 级别的极小读取脚本，或直接读文件。

## 1. 被评审对象（仅 T05 写集，r2 仅改动其中 3 个文件）

| 交付物 | 路径 | r2 变化 |
|---|---|---|
| D-17 `Ledger.append` 去墙钟 | `src/codist/ledger_store.py` | 408 → 407 行（净 -1 ≤ 0；仅改 `:221-226`） |
| D-20 AC-219/c2 夹具切入口 | `tests/test_m10_rituals.py` | 360 → 378 行（导入 `activation`，改 `test_future_event_rejected` `:115-148`） |
| D-21 回归钉 | `tests/test_m10_repair.py` | 67 → 80 行（保留全部 3 个用例及既有断言；在 `test_append_with_explicit_at_reads_no_wall_clock` `:44-60` 增补缺偏移反例断言） |
| D-18 账本段名常量（r1 已完） | `src/codist/drawing_rituals.py` | 228 → 228 行（r2 未动） |
| D-19 码表冻结摘要（T08 已完） | `tests/test_gate_decoupling.py` | 916 → 916 行（r2 未动） |

## 2. 合同：图纸 DRW-0057 rev4 / T05 与 r2 派工要求

- **D-17（`src/codist/ledger_store.py:217-240`）**：
  - 显式 `at` 路径零次 `clock.utc_now()` / `utc_now_ms()` 调用；`at is None` 分支照旧走 `utc_now_ms()`；
  - 只保留时区偏移校验：`at` 无偏移抛 `LedgerError("at must be ISO-8601 with a time zone offset", code=flow_model.FIELD_OUT_OF_RANGE)`，文案不再写过时的 `"future tolerance is 5s"`；
  - `FUTURE_AT_TOLERANCE` 常量保留（供 `activation.py` 消费）；事件闭集、`_record_denial`、payload 校验、哈希链不变；净变化 ≤ 0。
- **D-20（`tests/test_m10_rituals.py:115-148`）**：
  - `test_future_event_rejected` 改走真实入口 `activation.activate(..., now=lambda: now)`；
  - 容差内（`-1µs`）与等值边界（`+0`）各自写入新 `drawing.activated` 事件（不同 revision，非幂等空操作）；
  - 越界（`+1µs`）以 `E_FIELD_OUT_OF_RANGE` 且文案含 `future tolerance` 拒绝，段与 `HEAD.json` 及整个临时根快照逐字节不变；
  - 之后用"过去的时钟"（`now - timedelta(days=1)`）调用 `self.store.verify()` 仍返回正确事件数（5）。
- **D-21（`tests/test_m10_repair.py:1-80`）**：
  - 保留全部三条回归钉：`test_no_raw_ledger_literal_in_drawing_rituals`、`test_append_with_explicit_at_reads_no_wall_clock`、`test_future_at_rejected_with_field_out_of_range`；
  - 未删除既有断言；在 `test_append_with_explicit_at_reads_no_wall_clock` 增补缺偏移 `at` 拒绝与文案不含 `future tolerance` 校验。

## 3. 判定重点（按重要性排序）

1. **是否真正把未来容差从 `Ledger.append` 搬到入口、而不留漏洞**：`src/codist/ledger_store.py:221-226` 显式 `at` 路径是否彻底无墙钟读取、保留时区偏移拒绝且文案准确；入口 `src/codist/activation.py:64-101`（T08 落地，未改）是否仍对 `dispatch activate` / `activation.activate` 强制执行 5 秒容差拒绝。
2. **AC-219/c2 是否无放宽、无幂等假绿**：核对 `tests/test_m10_rituals.py:115-148` 是否注册了三个独立 revision（1/2/3），确保容差内与等值边界都真正追加、越界真正触发容差拒绝（而非 `E_DRAWING_NOT_ACTIVE` 或幂等返回），且断言字节不变与过去时钟 `verify()`。
3. **写集与禁区纪律**：严禁改动 `src/codist/activation.py`、`tests/test_m10_tolerance.py`、`src/codist/codes.py`、`docs/`、`tests/test_m10_grant.py`、`tests/test_m10_close_basis.py`、`tests/test_plan_segments.py`、真实账本、图纸、ARCH、`reviews/`。
4. **棘轮与离线约束**：`ledger_store.py` 407 行（净 -1 ≤ 0）；`drawing_rituals.py` 228 行；测试无 `skip` / `expectedFailure`，无真实账本/图纸访问。
5. **说明项核对**：`tests.test_plan_segments` 中 `test_current_segment_references_have_explicit_repository_allowlist` 仍有 43 条存量未登记引用，全部分布在 T05 写集外 11 个文件（`drawing_rituals.py` 与 T05 写集为 0 条），这是 r1 已记录的存量项而非本轮回归。

## 4. 输出格式（必须逐节给）

```
VERDICT: pass | fail
COUNTS: P0=n P1=n P2=n P3=n

FINDINGS
- [P0|P1|P2|P3] 文件:行 — 问题一句话 — 为什么这是问题 — 建议修法

CHECKED
- D-17 ledger_store.py …
- D-20 tests/test_m10_rituals.py …
- D-21 tests/test_m10_repair.py …
- D-18/D-19 drawing_rituals.py & tests/test_gate_decoupling.py …

SCOPE
- 仅改动允许的写集文件：是 / 否（列路径）

COUNTS-TABLE
- ledger_store.py / drawing_rituals.py / test_m10_rituals.py / test_m10_repair.py / test_gate_decoupling.py 行数
```

判定口径：**P0/P1 > 0 一律 fail**；P2 必须修复或注明阻断原因；P3 不影响 pass。
