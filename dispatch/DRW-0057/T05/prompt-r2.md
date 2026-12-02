# DRW-0057 / T05 重跑（r2）：把容差判定从 `Ledger.append` 搬到入口

**先说结论性事实（2026-12-01T15:12 实测）**：入口侧的守卫已经由 **T08** 落地并受理（`dispatch/DRW-0057/T08/report.md`），所以你现在**不再缺写权**：

- `src/codist/activation.py` 的 `activate()` 已接受 `now` 注入时钟，并在拿锁/append 之前拒绝越界 `at`（`E_FIELD_OUT_OF_RANGE`、文案含 `future tolerance`）。
- `tests/test_m10_tolerance.py`（T08 新建）已钉住入口两侧边界，**不要改它**。
- `tests/test_gate_decoupling.py` 已恢复两份冻结摘要（`C-32` 已绿），**不要改它**；除非你跑出来它是红的。
- `E_TEST_ISOLATION` 已进生产码表与文档（D-36/D-37），不是你的活了。

因此本班只剩一件事：**把 `Ledger.append` 里的墙钟读取去掉，并把 AC-219/c2 的口径换成走入口**。做完写 `dispatch/DRW-0057/T05/report-r2.md`。

## 0. 先读

1. `drawings/DRW-0057.md`（rev4）的 T05 段（C-18/C-19、D-17..D-21、`must_not`）。
2. 上一轮 blocked 的证据：`dispatch/DRW-0057/T05/blocked.md`（尤其第 11 行那条"删守卫会把反例换绿"的实测）。
3. `src/codist/activation.py:63-95`（T08 新增的入口守卫，含 `now` 形参与 `FUTURE_AT_TOLERANCE` 比较）。
4. `src/codist/ledger_store.py:217-245`（`append` 里的旧守卫：`instant - clock.utc_now() > FUTURE_AT_TOLERANCE`）。
5. `tests/test_m10_rituals.py:115-130`（`test_future_event_rejected`：现在是裸 `store.append` + `patch(clock.utc_now)`）。

## 1. 写集（越界即废）

- 修改 `src/codist/ledger_store.py`（净变化 ≤ 0）
- 修改 `tests/test_m10_rituals.py`（只许把 AC-219/c2 的夹具口径换成入口，**不许放宽断言**）
- 修改 `tests/test_m10_repair.py`（上一轮你已建好；若某条判据与搬家后的事实不符，只许改判据的实现路径，不许删断言）
- `src/codist/drawing_rituals.py`、`tests/test_gate_decoupling.py`（上一轮已改好；只在它们变红时动）
- **不许动**：`src/codist/activation.py`、`tests/test_m10_tolerance.py`、`src/codist/codes.py`、`docs/`、`tests/test_m10_grant.py`、`tests/test_m10_close_basis.py`、`tests/test_plan_segments.py`、真实账本、图纸、ARCH、`reviews/`。

## 2. 要交付的行为

### 2.1 `append` 去墙钟（D-17）

- 显式 `at` 路径**零次** `clock.utc_now()` / `utc_now_ms()` 调用；`at is None` 分支照旧取当前时刻。
- 只保留**时区**校验：`at` 无偏移 → 抛 `LedgerError(..., code=E_FIELD_OUT_OF_RANGE)`，文案改为"缺偏移"语义（**不要**再写"future tolerance is 5s"，未来容差已由入口负责，留着是假话）。
- 事件闭集、`_record_denial`、payload 校验、哈希链、行数净变化 ≤ 0。

### 2.2 AC-219/c2 夹具走入口（D-20）

`tests/test_m10_rituals.py::test_future_event_rejected` 现在用裸 `store.append` 验证容差。改成走真实入口（`activation.activate(..., now=lambda: ...)` 或 `dispatch.main(["activate", ...])`），**断言一条都不许少**：

- 容差内（`-1µs`）与等值边界写入成功；
- 越界（`+1µs`）以 `E_FIELD_OUT_OF_RANGE` 拒绝，且段/HEAD 逐字节不变（真的没追加）；
- 之后用"过去的时钟"复验，账本仍然完整（原用例的 `verify()` 断言保留）。

### 2.3 回归钉（D-21）

`tests/test_m10_repair.py` 的三条钉保持：

1. `test_no_raw_ledger_literal_in_drawing_rituals`（源码里不得出现裸 `current.jsonl`）
2. `test_append_with_explicit_at_reads_no_wall_clock`（显式 `at` 零墙钟读取）
3. `test_future_at_rejected_with_field_out_of_range`（走 `dispatch activate`，退出 2、`E_FIELD_OUT_OF_RANGE`、文案含 `future tolerance`、段/HEAD 不变）

## 3. 必须自证（命令 + 退出码贴进 report）

1. `{python} -m unittest tests.test_m10_rituals` → 0（C-18，AC-219/c1–c5）
2. `{python} -m unittest tests.test_m10_repair tests.test_gate_decoupling` → 0（C-19）
3. **搬家成功的真正证据**（上一轮的红单，现在必须全绿）：`{python} -m unittest tests.test_m10_grant tests.test_m10_close_basis tests.test_plan_segments` → 0
4. `{python} -m unittest tests.test_m10_tolerance` → 0（T08 的入口钉不许被你带红）
5. `py -X utf8 -m codist.drawing check drawings/DRW-0057.md --root . --stage list` → pass
6. `py -X utf8 -m codist.arch check arch/ARCH-0001.md` → exit 0
7. 行数表：`ledger_store.py` 净 ≤ 0，其余逐文件贴前后行数。

**跑全量套件不是你的活**，督导会跑。

## 4. 硬约束

- 不许把容差检查整体删掉；它现在住在 `activation.py`（不是你的写集）。
- 不许改基线常量/冻结测试/`activation.py`/`test_m10_tolerance.py`。
- 不许 `skip` / `expectedFailure` / 弱化任何既有断言；**不许删掉自己上一轮写下的绿色断言**。
- 不写 Git、不写账本、不注册。
- **超出写集的改动先停下问**，不许先改再报。
- 证据纪律：每条结论指向可重跑命令与真实输出；评审起不来就写 `review: unavailable (<错误摘要>)`，不许伪造。

## 5. 回执 `dispatch/DRW-0057/T05/report-r2.md`

按三条（`append` 去墙钟 / c2 夹具走入口 / 三条回归钉）写：改在哪一行 → 为什么满足既有契约 → 哪条用例能杀死"改坏了"的变异。然后贴命令与退出码、行数表、未做的事；卡住写清卡在哪条规则的哪个对象。
