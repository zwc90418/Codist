# 派工：DRW-0049 / T04 施工（AC-210 c5 的两个生产面）

你是施工 worker（codex `gpt-6.2-sol`，high，工作区 `F:\codist`）。图纸 rev11 已注册，T04 已激活（seq 1456）。

## 背景：T03 停工报告

T03 在临时根里实证了两件事都不存在：

- `codist.arch.main(["headroom", ...])` → 退出 2，`invalid choice: 'headroom'`；
- `Ledger.append("arch.module.provisional", ...)` → `CapabilityError / E_CAPABILITY`（未登记的事件类型）。

`arch_headroom.validate_provisional_layer` 只有内存校验，**生产路径没调用它**。C-05 要求的是"headroom 行数同实际 splitlines + 新模块只能挂既有层并记 `arch.module.provisional` + 借临时映射新增层或换层必须拒绝"。所以 T04 补这两个面。

## 要做什么

1. **`codist.arch headroom`**（只读子命令，加到既有 `arch` 命令组）：
   - 输出逐文件的 `splitlines()` 实测行数、当前生效 `arch.line_limit`、以及超限文件的剩余额度；
   - 支持 `--json`；不写账本、不改任何文件、不做审批。
2. **`arch.module.provisional` 事件**（新类型）：
   - 写者只有 `supervisor`；payload `{module, layer, reason}`；
   - 校验：`module` 不得已在**已注册** ARCH 的 `modules` 里；`layer` 必须在已注册 ARCH 的 `layers` 内；三者都是非空字符串，未知键拒；
   - `ledger_core` 事件闭集 + 角色表 + payload 校验；`ledger_shapes` 形状 + 深校验；
   - 消费：`arch_headroom.validate_provisional_layer` 接到真实读取路径上（不要只留内存函数）。
3. **`tests/test_m10_provisional.py`**（类名 `Provisional`），至少四个方法，名字会被 wiring 引用，务必逐字：
   - `test_headroom_matches_splitlines`
   - `test_new_layer_is_rejected`
   - `test_provisional_records_and_reads_back`
   - `test_existing_layer_module_allowed`

   全部离线、临时根、固定时钟，不读实仓账本。

## 写集

只允许改/建：`src/codist/arch.py`、`src/codist/ledger_core.py`、`src/codist/ledger_shapes.py`、`tests/test_m10_provisional.py`、`dispatch/DRW-0049/T04/**`。

禁止：`ledger/**`、`arch/**`、`prd/**`、`drawings/**`、`reviews/**`、`.codist/**`、`ratchet_inputs.py`、`arch_ratchet.py`、`arch_headroom.py`（要接它就用它的公开函数，不许改它）、其他源码、Git 写操作。

行数：`arch.py ≤400`（129）、`ledger_core.py ≤1052`（1046，**只剩 6 行**）、`ledger_shapes.py ≤580`（现 ~578，**只剩 2 行**）。**如果超，先在回执里报"要多少、为什么"，我来记额度，不许先斩后奏**；也可以把新事件的形状校验写得极简。

## 证据（四条都得给）

```
py -X utf8 -m unittest tests.test_m10_provisional
py -X utf8 -m unittest tests.test_m10_ratchet_engine tests.test_m10_ratchet_config
py -X utf8 -m unittest tests.test_event_payload_shapes tests.test_arch_schema_versions tests.test_ledger_core_closure
py -X utf8 -m codist.arch headroom --json
py -X utf8 -m codist.arch check arch/ARCH-0001.md --json
```

`arch check` 不许出现 `block`。注意 `tests.test_event_payload_shapes` 有"闭集每一类各一条正例"的派生断言——**新事件必须同时补一条 `GOOD` 正例**，否则那组会红；该文件不在你写集，**遇到就报**，我来扩写集，不要自己改。

回执 `dispatch/DRW-0049/T04/report.md`。不要写账本、不要跑 `scripts/review.py`、不要开宿主 Goal。
