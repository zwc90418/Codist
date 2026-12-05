# T02 r6 施工合同（DRW-0054 / T02 / revision 1）

r5 评审（`astra-r5.md`）：生命周期、旁路、既有行为、容量全部 **pass**，只剩 **1 条 P2**，而且是很窄的一个口子：

`channel_adapter.py:267` 用 `(env.kind, env.prefix) != record[1]` 直接比较。真实 probe 对象只把 `prefix` 换成 `unittest.mock.ANY`（其余合法），`ANY` 与快照字符串比较为相等 → 守卫放行。`:289` 仍取快照前缀，**不会创建错目录、不会逃出仓外**，但按合同应拒绝而没拒绝。

## 唯一要修的

比较前先确认**两个当前值的确切类型是内置 `str`**：

```
if type(env.kind) is not str or type(env.prefix) is not str or (env.kind, env.prefix) != record[1]: 拒绝
```

`type(...) is str` 同时挡掉 `str` 子类与任何自定义 `__eq__` 对象，这是这条判据能真正闭合的最小写法；不要用 `isinstance`（子类仍可通过）。

## 新增断言（`tests/test_channel_adapter.py`，无行数上限）

一例：真实、仍活动的 probe 对象，仅把 `prefix` 换成 `unittest.mock.ANY`，其余不变 → `E_FIELD_OUT_OF_RANGE`、`mkdtemp` 零、runner 零。再各一例：`kind` 换成 `ANY`、`prefix` 换成 `str` 子类（如 `class P(str)`），同样拒绝。

**反证**：把 `type(...) is not str` 检查删掉，这三例必须变红（`ANY` 例实际会 `succeeded` + 创建 1 次 + runner 1 次）。

## 预算

| 文件 | 现 | 上限 |
|---|---:|---:|
| `src/codist/channel_adapter.py` | 475 | **475** |
| `tests/test_channel_adapter.py` | 829 | 无新上限 |

适配器**不能增行**：把 `:267` 那一行改写（同一行内加两个类型判断即可），不要新增语句。若确实需要换行，先在同文件压缩等量代码并说明。

**禁写**：`supervisor_*.py`、`plan_model.py`、`ledger_*.py`、`submit.py`、`doctor.py`、`review.py`、`process_tree.py`、`tests/test_m10_preflight.py`、`tests/test_m10_dispatch_wiring.py`、ARCH、图纸、账本、`dispatch/**`（除 `report-r6.md`）。

## 必跑证据

- 8 条 C-01..C-08 原命令；`tests.test_m10_dispatch_wiring`、`tests.test_m10_preflight`、`tests.test_channel_adapter`
- `py -X utf8 -m codist.drawing check drawings/DRW-0054.md --root .` → exit 0
- 三个新反例的实跑元组 + 删类型检查后的反证
- 行数（adapter 必须仍 475）

## 回执

`dispatch/DRW-0054/T02/report-r6.md`。结论先行 → 改哪行 → 三例与反证 → 行数 → 套件与 drawing check → 未动项。
