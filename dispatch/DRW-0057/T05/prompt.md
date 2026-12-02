# DRW-0057 / T05 施工合同：修 T01 打红的既有契约（repair，只修不加范围）

**背景事实（2026-12-01T12:40 实测，不是传闻）**：T01/T02 受理之后，仓库里两条既有契约被自己的新代码打红：

1. `src/codist/ledger_store.py:223` 在 `append(at=...)` 里读注入时钟做未来容差判定。既有夹具把"意外的墙钟读取"当失败，于是 `tests.test_m10_grant` **12 条**红（`AssertionError: unexpected wall clock`）；`tests.test_m10_close_basis` 报 `at requires an offset; future tolerance is 5s`。
2. `src/codist/drawing_rituals.py:143` 把 `"current.jsonl"` 写成裸字面量，`tests.test_plan_segments` 的账本段引用门红。
3. 新增错误码 `E_TEST_ISOLATION` 没登记进 `tests/test_gate_decoupling` 的新码增量集合，该测试红（`52 != 51`）。

本班职责：**只做 `drawings/DRW-0057.md`（rev2）的 T05**，把这四条修回去并留下能杀死变异的钉。做完写 `dispatch/DRW-0057/T05/report.md`。不碰 T01–T04 的任务合同，不改图纸，不写账本，不注册。

## 0. 先读

1. `drawings/DRW-0057.md` 的 T05 段（C-18/C-19、D-17..D-21、写集、`must_not`）。
2. `src/codist/ledger_store.py` 的 `append`（约 216–245 行）与模块顶部的 `utc_now_ms`、`clock` 引用。
3. `tests/test_m10_grant.py` 的 `_legacy()`（约 60–70 行）——它就是被墙钟读取打红的那条路径，**它是既有契约，不许改**。
4. `tests/test_plan_segments.py:225` 的 `test_current_segment_references_have_explicit_repository_allowlist`——看它认什么。
5. `tests/test_gate_decoupling.py` 里 `T1_NEW_CODES` 那一族集合与 `PRE_T1_OTHER_COUNT`/基线常量（约 87 行）。

## 1. 写集（越界即废）

允许写（`declarations` 里逐条声明）：

- 修改 `src/codist/ledger_store.py`（当前 413 行，净变化 ≤ 0）
- 修改 `src/codist/drawing_rituals.py`（当前 228 行，净变化 ≤ 0）
- 修改 `tests/test_gate_decoupling.py`
- 修改 `tests/test_m10_rituals.py`（只许同步时钟夹具口径，**不许放宽任何断言**）
- 新建 `tests/test_m10_repair.py`

**不许**动：`tests/test_m10_grant.py`、`tests/test_m10_close_basis.py`、`tests/test_plan_segments.py`、真实账本、图纸、ARCH、`reviews/`、`docs/`。

## 2. 要交付的行为

### 2.1 容差判定搬家（D-17）

`append(at=...)` 必须**不再读取进程墙钟**。判据：

- 显式传 `at` 时，`append` 内**零次** `clock.utc_now()` / `utc_now_ms()` 调用（既有的 `at is None` 分支可以照旧取当前时刻，那不是本次要动的）。
- 未来容差判定仍然存在，位置改为**能拿到写入方时钟的入口**（CLI 写入口 / service 入口），越界一律拒绝且不追加，错误码仍是 `E_FIELD_OUT_OF_RANGE`，文案保留"future tolerance"语义。
- `at` 不带时区仍然拒绝。
- 事件闭集、`_record_denial`、payload 校验、哈希链一律不变。

**参考事实**：`tests/test_m10_grant.py::_legacy` 通过 `grant.record(..., at=...)` 写历史事件；`tests/test_m10_close_basis.py::grant` 会写"未来到期"的授权。两条都是既有契约，你的改法必须让它们在**一字不改**的前提下变绿。

### 2.2 账本文件名走常量（D-18）

`drawing_rituals.py` 里不得再出现裸 `"current.jsonl"` 字面量：引用既有的唯一权威常量（在 `ledger_core` / `ledger_store` 里找，别新造第二个字面量）。行数净变化 ≤ 0。

### 2.3 登记新码（D-19）

把 `E_TEST_ISOLATION` 登记进 `tests/test_gate_decoupling.py` 里**语义归属的那一组**新增码集合。**基线常量与历史码集合一字不改**（该测试的规矩是"旧码冻结、新码逐条登记"，改基线等于删判据）。

### 2.4 回归钉（D-21，新建 `tests/test_m10_repair.py`）

类名必须是 `Repair`，且**必须**包含下面三个方法名（图纸 wiring 的 e2e/negative 就指向它们，名字错了整张图不成立）：

1. `test_no_raw_ledger_literal_in_drawing_rituals`：读 `src/codist/drawing_rituals.py` 源码，断言不出现裸 `current.jsonl` 字面量（应当走常量）。
2. `test_append_with_explicit_at_reads_no_wall_clock`：用"被读就报 `AssertionError: unexpected wall clock`"的 fake clock，对 `LedgerStore.append(..., at=<带时区时间>)` 断言不触发（即零次墙钟读取）；成功且事件落盘。
3. `test_future_at_rejected_with_field_out_of_range`：显式 `at` 越出容差时被拒，错误码 `E_FIELD_OUT_OF_RANGE`，且**没有追加**任何事件。这条是 negative，必须真的走拒绝分支，不许只断言"抛了某个异常"。

三条都离线、不读真实账本、不写工作树。

## 3. 必须自证（命令 + 退出码贴进 report.md）

1. `{python} -m unittest tests.test_m10_rituals` → 0（C-18，AC-219 五条仍绿）
2. `{python} -m unittest tests.test_m10_repair tests.test_gate_decoupling` → 0（C-19）
3. 回归自证（**不许改这些测试**，只跑）：`{python} -m unittest tests.test_m10_grant tests.test_m10_close_basis tests.test_plan_segments` → 全部 0
4. `py -X utf8 -m codist.drawing check drawings/DRW-0057.md --root . --stage list` → pass
5. `py -X utf8 -m codist.arch check arch/ARCH-0001.md` → exit 0
6. 逐文件行数前后（`ledger_store.py`、`drawing_rituals.py` 净 ≤ 0）

**跑全量套件不是你的活**（30 分钟），督导会跑。

## 4. 硬约束

- 不许把容差检查**删掉**来换绿；也不许把它改成"永不拒绝"。
- 不许改 `tests/test_m10_grant.py` / `test_m10_close_basis.py` / `test_plan_segments.py` 的任何一行（它们是既有契约的证人）。
- 不许改 `test_gate_decoupling.py` 的基线常量。
- 不许 `skip` / `expectedFailure` / 弱化断言。
- 不写 Git、不写账本、不注册。
- **超出写集的改动先停下问**，不许先改再报。

## 5. 回执 `dispatch/DRW-0057/T05/report.md`

按四条（容差搬家 / 字面量 / 新码登记 / 回归钉）逐条写：**改在哪一行 → 为什么这样改能满足既有契约 → 哪条用例能杀死"改坏了"的变异**。然后贴命令与退出码、行数表、未做的事、卡住就写清卡在哪条规则的哪个对象。
