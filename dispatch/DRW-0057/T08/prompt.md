# DRW-0057 / T08 施工合同：补齐 T05 缺写权（repair，只加写权不加范围）

**背景事实（2026-12-01T14:52 实测，证据在 `dispatch/DRW-0057/T05/blocked.md`）**：T05 首轮 blocked，因为它要在写集外才能完成两件事：

1. 未来容差判定要搬到"能拿到写入方时钟的入口"，而 `dispatch activate --at` 走 `src/codist/activation.py`；**删掉 `Ledger.append` 的守卫却不接入口，就是把 AC-219/c2 的未来时间反例换绿**（T05 实测：删守卫后越界 `at` 从退出 2 变成功）。
2. `E_TEST_ISOLATION` 由 `src/codist/test_isolation.py` 发射，但不在生产码表 `codes.OTHER_CODES` / `code_registry.KNOWN_REJECT_CODES` 里；`tests.test_gate_decoupling` 因此红在 `added_codes <= KNOWN_REJECT_CODES`。

T05 已被 `task.activated`（seq 1536）冻结、逐字不可改，所以 rev4 新增本任务 T08 持有这部分写权。**T08 不接手 T05 的收尾**（`append` 侧去墙钟、图纸/测试夹具口径），那仍是 T05 的活，会紧接着你之后重跑。

本班职责：**只做 `drawings/DRW-0057.md`（rev4）的 T08**。做完写 `dispatch/DRW-0057/T08/report.md`。不改 T05 的写集，不改图纸，不写账本，不注册。

## 0. 先读

1. `drawings/DRW-0057.md` 的 T08 段（C-31/C-32、D-35..D-39、写集、`must_not`）。
2. `src/codist/activation.py` 全文（约 100 行）——`activate()` 现在只校验 `drawing_id`/`revision`/`at` 的格式与时区。
3. `src/codist/ledger_store.py` 的 `append`（约 217–245 行）：现在 `at` 非空时读 `clock.utc_now()` 做 5 秒未来容差。**这段守卫是 T05 要删的，你不要动 `ledger_store.py`。**
4. `src/codist/test_isolation.py:16`（`DENIED = "E_TEST_ISOLATION"`）与 `src/codist/codes.py` 的 `OTHER_CODES`（末尾有 T04 刚加的 `E_CONFIG`）。
5. `tests/test_gate_decoupling.py`：`T1_NEW_CODES` 那一族、`PRE_T1_KNOWN_COUNT`/`PRE_T1_OTHER_COUNT` 与两份摘要常量（约 85–130 行）、`test_c4`（约 870–895 行）。
6. `tests/test_drawing_codes_have_fix.py`：码表与 `docs/DRAWING-CODES.md` 的一致性规矩。

## 1. 写集（越界即废）

允许写（`declarations` 里逐条声明）：

- 修改 `src/codist/activation.py`（净增 ≤ 12 行）
- 修改 `src/codist/codes.py`（净增 1 条码）
- 修改 `docs/DRAWING-CODES.md`（净增 1 行，与码表逐字一致）
- 修改 `tests/test_gate_decoupling.py`（只登记两项 M10 增量，基线不动）
- 新建 `tests/test_m10_tolerance.py`

**不许**动：`src/codist/ledger_store.py`、`src/codist/drawing_rituals.py`、`tests/test_m10_repair.py`、`tests/test_m10_rituals.py`（都是 T05 的写集）、`tests/test_m10_grant.py`、`tests/test_m10_close_basis.py`、`tests/test_plan_segments.py`、真实账本、图纸、ARCH、`reviews/`、`src/codist/test_isolation.py`。

## 2. 要交付的行为

### 2.1 容差判定落到激活入口（D-35）

在 `activation.activate()` 里、拿锁/append **之前**，用注入时钟校验 `at`：

- 容差 `FUTURE_AT_TOLERANCE`（`ledger_store` 里已有常量，5 秒）内与边界（等值）**可写**；
- 超出容差：抛 `ActivationError("E_FIELD_OUT_OF_RANGE", <含 "future tolerance" 的文案>)`，**不追加任何事件**，段与 `HEAD.json` 逐字节不变；
- `at` 不带时区仍拒绝（现有行为，不许放宽）；
- 重复激活的幂等分支、`store.locked()` 用法、既有 `ActivationError` 码值一律不变。

**为什么不是"永不拒绝"**：`Ledger.append` 的守卫会在 T05 里被删掉（显式 `at` 不许读墙钟是既有契约：`tests.test_m10_grant` 的夹具把墙钟读取当失败）。删掉之后，`dispatch activate --at` 的越界拒绝只能由你在入口提供；这就是 AC-219/c2 要求的"明确生效的有限容差"。

### 2.2 登记 `E_TEST_ISOLATION`（D-36/D-37）

- `src/codist/codes.py` 的 `OTHER_CODES` 增一条：`E_TEST_ISOLATION`，`group` 用 `9.11 测试隔离`，`owner` 用 `T02`，`fix` 写一句可执行的人话（例如：先按隔离声明把读写挪到登记过的仓库路径，或改走工装；不要用 `skip` 绕过）。
- `docs/DRAWING-CODES.md` 同表补一行，字段与 `codes.py` 逐字一致（`tests.test_drawing_codes_have_fix` 会判）。
- `E_CONFIG` 已在表里（T04），**一字不动**。

### 2.3 恢复冻结摘要（D-39）

`tests/test_gate_decoupling.py` 里：

- 新增 `M10_TEST_ISOLATION_CODES = frozenset({"E_TEST_ISOLATION"})`、`M10_CONFIG_CODES = frozenset({"E_CONFIG"})`；
- 两者都并入 `added_codes`（因此 `len(KNOWN) == PRE_T1_KNOWN_COUNT + len(added_codes)` 成立）；
- `other_sorted` 要同时扣除这两组；
- `PRE_T1_KNOWN_COUNT` / `PRE_T1_KNOWN_DIGEST` / `PRE_T1_OTHER_COUNT` / `PRE_T1_OTHER_DIGEST` 与历史码集合**一字不改**（改基线等于删判据）。

### 2.4 入口侧回归钉（D-38，新建 `tests/test_m10_tolerance.py`）

类名必须是 `Tolerance`，且**必须**包含这两个方法名（图纸 wiring 的 e2e/negative 就指向它们，名字错了整张图不成立）：

1. `test_within_tolerance_writes`：注入时钟，容差内与等值边界各写一条 `drawing.activated` 成功，事件落盘且可验读。
2. `test_beyond_tolerance_rejected`：超出容差 1 微秒，走真实入口（`dispatch.main(["activate", ...])` 或 `activation.activate` 等价路径），断言拒绝码 `E_FIELD_OUT_OF_RANGE`、文案含 `future tolerance`、且段与 `HEAD.json` 逐字节不变（真的没追加）。

两条都离线、不读真实账本、不写工作树、不读墙钟（时钟全程注入）。

## 3. 必须自证（命令 + 退出码贴进 report.md）

1. `{python} -m unittest tests.test_m10_tolerance tests.test_m10_rituals` → 0（C-31，AC-219/c1–c5 仍绿）
2. `{python} -m unittest tests.test_gate_decoupling` → 0（C-32）
3. `{python} -m unittest tests.test_drawing_codes_have_fix` → 0（码表与文档一致）
4. `{python} -m unittest tests.test_public_codes tests.test_code_capability_trace`（若存在；不存在就跳过并说明）
5. `py -X utf8 -m codist.drawing check drawings/DRW-0057.md --root . --stage list` → pass
6. `py -X utf8 -m codist.arch check arch/ARCH-0001.md` → exit 0
7. **基线对照（不许更红）**：`{python} -m unittest tests.test_m10_repair tests.test_m10_grant tests.test_m10_close_basis` —— 当前已知红单是 2 failures（`test_append_with_explicit_at_reads_no_wall_clock` 与 grant/close-basis 的墙钟夹具），这些是 T05 的活；你只要证明**没有新增红**，把对照表贴在 report 里。

**跑全量套件不是你的活**，督导会跑。

## 4. 硬约束

- 不许把容差检查**删掉**来换绿；也不许改成"永不拒绝"。
- 不许改基线常量、历史码集合、`PRE_T1_*`。
- 不许 `skip` / `expectedFailure` / 弱化任何既有断言。
- 不写 Git、不写账本、不注册、不动真实 `ledger/current.jsonl`。
- **超出写集的改动先停下问**，不许先改再报。
- **证据纪律（T03 教训）**：每条"已修好"必须指向可重跑的命令与真实输出；不许用自己新写的断言当唯一证据，也不许删掉自己刚写的绿色断言。

## 5. 评审与回执

- 评审按仓库规矩自己发起（`py -X utf8 scripts/review.py --prompt-file <review-task.md> --out <out.md> --model gpt-6.2-astra --effort high`，评审者只读、不跑套件）。
- **若评审通道启动失败**（权限拒绝 / EOF / 空会话 id 等通道故障）：不要卡死，也不要伪造结论；在 report 里写 `review: unavailable (<错误摘要>)`，督导会在沙箱外补跑同一份评审提示。
- 回执写 `dispatch/DRW-0057/T08/report.md`，按四条（入口守卫 / 码表登记 / 摘要恢复 / 回归钉）逐条写：**改在哪一行 → 为什么满足契约 → 哪条用例能杀死"改坏了"的变异**。然后贴命令与退出码、行数表、未做的事；卡住就写清卡在哪条规则的哪个对象。
