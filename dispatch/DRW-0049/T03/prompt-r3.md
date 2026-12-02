# DRW-0049 / T03 第三轮：补 c2 的生效配置反例，并按 rev18 的新接线补一条单元级契约

首轮评审（`dispatch/DRW-0049/T03/astra-r1.md`）判：**七条用例都调了生产代码、没有 mock 判定**，但暂不受理，三条里两条是图纸说谎（我已用 rev18 修掉），一条是你的代码问题。

## 你要做的（只有一条是改代码，其余是复核）

**1（必修，P1）：c2 锁不住「生效配置」这条权威。**

现在 `tests/test_m10_ratchet.py:130` 把配置、分配 payload、回放参数**都**设成 421，所以"按文件当前 450 行算一半"这种错误能抓到，但"`ledger_store._approve_ratchet` 不核对生效配置"这种错误抓不到。

**修法**（评审给的探针，照做）：配置保持 `421`、文件 450 行，用**普通授权**提交一条 `limit=422, to=661` 的分配——
- 自报口径（错）：`450 + 211 = 661` 会被放行；
- 生效口径（对）：`450 + 210 = 660`，661 必须拒。

断言：**`E_LEDGER_SCHEMA`**、账本字节不变（没有落事件）；同时**保留现有合法边界与单次授权正例**（650 过、651 拒；660 过、661 无单次授权拒、有匹配授权过）。

**2（按 rev18 的新接线补一条断言）：`arch_ratchet.allocation_valid` 的单元级契约。**

rev18 把 W-07 改绑到真实回放路径（`check_repository → arch_headroom.pick_allocation`），并新增 W-13：EP-02 → `arch_ratchet#allocation_valid`，要求用 c1 的正例和 c4 的到期/撤销反例**直接**钉它的契约，避免它沦为只被旧测试引用的死代码。

在 c1 与 c4 里各加一小段（不要另起方法、不要改名）：有效分配上 `allocation_valid(events, allocation, now)` 为真；到期后与撤销后为假。用你已经在用的临时账本事件，别另造数据。

## 不许做

- 不许改 AC-210 七个方法名、不许新增/删除用例、不许把断言改成 `in` / `>=` / 只查不抛。
- 不许为了让 c2 绿去改 `src/**`（写集只有测试文件与本任务目录）；发现生产代码真错就写 `blocked.md` 报数。
- 不许把图纸里的接线当"已证明"——rev18 的接线是否成立由督导在验收时确认，不是你自述。

## 写集（rev18）

只允许：`tests/test_m10_ratchet.py`、`dispatch/DRW-0049/T03/**`。

## 证据（每条真跑，退出码如实写）

```
py -X utf8 -m unittest tests.test_m10_ratchet
py -X utf8 -m unittest tests.test_m10_ratchet.Ratchet.test_allocated_inside_headroom
py -X utf8 -m unittest tests.test_m10_ratchet.Ratchet.test_over_half_requires_single_grant
py -X utf8 -m unittest tests.test_m10_ratchet.Ratchet.test_hundred_percent_is_hard_cap
py -X utf8 -m unittest tests.test_m10_ratchet.Ratchet.test_expired_allocation_turns_red
py -X utf8 -m unittest tests.test_m10_ratchet.Ratchet.test_headroom_is_authoritative
py -X utf8 -m unittest tests.test_m10_ratchet.Ratchet.test_line_limit_config_takes_effect
py -X utf8 -m unittest tests.test_m10_ratchet.Ratchet.test_invalid_line_limit_rejected
py -X utf8 -m unittest tests.test_m10_ratchet_engine tests.test_m10_ratchet_config tests.test_m10_provisional
git diff --check
```

回执 `dispatch/DRW-0049/T03/report.md`（覆盖上一轮，首行 `STATUS: done`）。写清：c2 新反例的三条读数（自报口径为何错、生效口径为何对）、`allocation_valid` 单元断言加在哪两处、七条单跑与 58 条相邻回归的退出码。

不要写账本、不要跑 `scripts/review.py`、不要开宿主 Goal。
