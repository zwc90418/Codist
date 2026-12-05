# T02 r4 施工合同（DRW-0054 / T02 / revision 1）

r3 评审（`astra-r3.md`）结论 **reject，但只剩 1 条 P2**：前缀安全已修（仓内绝对路径进不了 `TemporaryDirectory`），**但"篡改轮次对象后执行期必须拒绝"没闭合**——把 probe 对象的 `prefix` 从 `codist-probe-` 改成 `codist-dispatch-`，`:291` 只查"是不是两个允许值之一"，不查"是不是本轮原值"，于是仍然建目录、调 runner。

## 唯一要修的

**把执行期的前缀绑定到本轮身份**，而不只是"属于允许集合"。改法（最小）：

```
expected = PREFIX[scope.kind]          # kind 是内部身份，不是调用方可随意改的文本
if scope.prefix != expected: 拒绝 E_FIELD_OUT_OF_RANGE
```

要点：
- 拒绝必须发生在 `mkdtemp` 与 runner **之前**，码为 `E_FIELD_OUT_OF_RANGE`（与仓内路径同一码，不新增码）；
- 正常两个前缀（probe / dispatch）行为一字不变，`tests/test_m10_preflight.py:507`、`:540` 的命名与父层级断言仍绿；
- 若 `scope.kind` 不在闭集里，同样按 `E_FIELD_OUT_OF_RANGE` 拒绝（不要 KeyError 冒到顶层）。

## 新增断言（放 `tests/test_channel_adapter.py`，该文件无行数上限）

两个互换反例，各自独立：
1. probe 对象把 `prefix` 改成 `codist-dispatch-`；
2. dispatch 对象把 `prefix` 改成 `codist-probe-`。

两者都断言：`E_FIELD_OUT_OF_RANGE`、`mkdtemp` **零调用**、runner **零调用**、未留下 spool 目录。删掉"与原值相等"这条判据时，两例都必须变红（且实际会是 `succeeded` + 创建 1 次 + runner 1 次，实跑记录下来）。

## 预算（硬约束）

| 文件 | 现 | 上限 |
|---|---:|---:|
| `src/codist/channel_adapter.py` | 474 | **475**（只剩 1 行） |
| `tests/test_channel_adapter.py` | 800 | 无新上限 |
| `tests/test_m10_dispatch_wiring.py` | 1259 | 1264 |

适配器**最多 +1 行**；需要更多就在同文件内压缩等价代码（不要删既有断言）。装不下就 `propose` 报精确差几行。

**禁写**：`supervisor_*.py`、`plan_model.py`、`ledger_*.py`、`submit.py`、`doctor.py`、`review_channel.py`、`process_tree.py`、`tests/test_m10_preflight.py`、`tests/test_m10_dispatch_wiring.py`（本轮无需改它）、ARCH、图纸、账本、`dispatch/**`（除 `report-r4.md`）。

## 必跑证据

- 8 条 C-01..C-08 原命令
- `tests.test_m10_dispatch_wiring`、`tests.test_m10_preflight`、`tests.test_channel_adapter`、`tests.test_worker_contract`
- `py -X utf8 -m codist.drawing check drawings/DRW-0054.md --root .` → exit 0
- 两个互换反例的实跑输出 + 各自的反证（删判据变红）
- 行数表

## 回执

`dispatch/DRW-0054/T02/report-r4.md`。结论先行 → 改哪行 / 断言 / 反证 → 行数 → 套件与 drawing check 输出 → 未动项。独立评审由督导发起。
