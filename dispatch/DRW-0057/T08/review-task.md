# 独立评审任务：DRW-0057 rev4 / T08（补齐 T05 缺写权：激活入口容差 + E_TEST_ISOLATION 登记）

你是独立评审者。只读。**不要运行测试套件**（本仓全量套件很慢，会把你挂死）；要判断"某个命令是否真能过"，读测试代码和实现代码，不要执行。唯一允许执行的是 `py -X utf8 -c` 级别的极小读取脚本，或直接读文件。

## 1. 被评审对象

| 交付物 | 路径 | 预期变化 |
|---|---|---|
| D-35 激活入口容差守卫 | `src/codist/activation.py` | 95 → 103 行（净 +8，上限 ≤ 12） |
| D-36 生产码表登记 | `src/codist/codes.py` | 276 → 280 行（`OTHER_CODES` 增 `E_TEST_ISOLATION` 一条，`E_CONFIG` 不动） |
| D-37 码表文档镜像 | `docs/DRAWING-CODES.md` | 629 → 630 行（净 +1 行，同表补 `E_TEST_ISOLATION`，与 `codes.py` 逐字一致） |
| D-38 入口侧回归钉 | `tests/test_m10_tolerance.py` | 新建 143 行（类 `Tolerance`，含 `test_within_tolerance_writes`、`test_exact_boundary_with_offset_writes`、`test_beyond_tolerance_rejected`） |
| D-39 冻结摘要恢复 | `tests/test_gate_decoupling.py` | 915 → 916 行（`M10_TEST_ISOLATION_CODES` + `M10_CONFIG_CODES` 并入 `added_codes` 并从 `other_sorted` 扣除，`PRE_T1_*` 与历史码集合一字未改） |

## 2. 合同：图纸 DRW-0057 rev4 / T08 验收要求

- **C-31 / X-31**（`tests.test_m10_tolerance` + `tests.test_m10_rituals`）：
  - 在 `activation.activate()` 里、拿锁 / `store.append` **之前**，用注入时钟校验 `at`；
  - 容差 `FUTURE_AT_TOLERANCE`（5 秒）内与等值边界可写；
  - 超出容差（含 +1 微秒）：抛 `ActivationError("E_FIELD_OUT_OF_RANGE", <含 "future tolerance" 的文案>)`，不追加任何事件，段与 `HEAD.json` 逐字节不变；
  - `at` 缺时区仍拒绝，不放宽；
  - 重复激活幂等分支、`store.locked()` 用法、`store.append` 参数、既有 `ActivationError` 码值一律不变；
  - 入口接线 W-08 指向 `tests.test_m10_tolerance.Tolerance.test_within_tolerance_writes` 与 `tests.test_m10_tolerance.Tolerance.test_beyond_tolerance_rejected`。
- **C-32 / X-32**（`tests.test_gate_decoupling` + `tests.test_drawing_codes_have_fix`）：
  - `src/codist/codes.py` 的 `OTHER_CODES` 增 `E_TEST_ISOLATION`（`group`: `9.11 测试隔离`，`owner`: `T02`，可执行 `fix`）；`E_CONFIG` 一字不动；
  - `docs/DRAWING-CODES.md` 同表补一行，字段与 `codes.py` 逐字一致；
  - `tests/test_gate_decoupling.py` 新增 `M10_TEST_ISOLATION_CODES` / `M10_CONFIG_CODES`，两者并入 `added_codes` 并从 `other_sorted` 扣除，`PRE_T1_*` 基线常量与历史码集合一字未改。

## 3. 判定重点（按重要性排序）

1. **是否真正杀死了"删入口守卫、靠 `ledger_store.append` 旧守卫蒙混"的变异**：目前 T05 尚未重跑，`ledger_store.append` 里仍有旧 5 秒守卫。核对 `tests/test_m10_tolerance.py` 是否能在 `ledger_store.Ledger.locked`/`append` 被禁用（或旧守卫删掉）时仍证明拒绝确实发生在 `activation.activate` 锁前。
2. **是否保持既有激活语义不变**：未注册拒绝、未授权 role 仍走 `store.append` 记录 `capability.denied`、幂等重复激活不写新事件、缺少时区拒绝、`dispatch.main(["activate", ...])` CLI 接缝输出 `E_FIELD_OUT_OF_RANGE: ... future tolerance ...` 并返回 2。
3. **是否改了 T05 写集或禁区**：严禁改动 `src/codist/ledger_store.py`、`src/codist/drawing_rituals.py`、`tests/test_m10_repair.py`、`tests/test_m10_rituals.py`、`tests/test_m10_grant.py`、`tests/test_m10_close_basis.py`、`tests/test_plan_segments.py`、`src/codist/test_isolation.py`、真实账本、图纸、ARCH、`reviews/`。
4. **基线与码表一致性**：`PRE_T1_KNOWN_COUNT`/`PRE_T1_KNOWN_DIGEST`/`PRE_T1_OTHER_COUNT`/`PRE_T1_OTHER_DIGEST` 与历史码集合是否一字未动；`E_TEST_ISOLATION` 与 `src/codist/test_isolation.py:16`（`DENIED = "E_TEST_ISOLATION"`）及 `docs/DRAWING-CODES.md` 是否逐字一致；`E_CONFIG` 是否未改。
5. **架构与离线约束**：`activation.py`（service 层）导入 `clock` / `ledger_store`（io 层）是否符合层规则与 `arch_clock` 规则；`tests/test_m10_tolerance.py` 是否全程注入时钟、不读墙钟、不读真实账本/图纸、不含 `skip` / `expectedFailure`。

## 4. 输出格式（必须逐节给）

```
VERDICT: pass | fail
COUNTS: P0=n P1=n P2=n P3=n

FINDINGS
- [P0|P1|P2|P3] 文件:行 — 问题一句话 — 为什么这是问题 — 建议修法

CHECKED
- D-35 activation.py …
- D-36/D-37 codes.py & DRAWING-CODES.md …
- D-38 tests/test_m10_tolerance.py …
- D-39 tests/test_gate_decoupling.py …

SCOPE
- 仅改动允许的 5 个文件：是 / 否（列路径）

COUNTS-TABLE
- activation.py / codes.py / DRAWING-CODES.md / test_gate_decoupling.py / test_m10_tolerance.py 行数
```

判定口径：**P0/P1 > 0 一律 fail**；P2 必须修复或注明阻断原因；P3 不影响 pass。
