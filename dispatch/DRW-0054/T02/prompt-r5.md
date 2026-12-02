# T02 r5 施工合同（DRW-0054 / T02 / revision 1）

r4 评审仍剩 **1 条 P2**：`kind` 的后备字段可写，把**真实 probe 对象**的 `kind`+`prefix` 一起改成合法 dispatch 配对，校验就通过——因为 `:288` 用对象**现在**声称的身份去查表，`:289` 再拿同一对象的两个字段互相印证，没有任何一个值来自"创建时的记录"。

我起了独立调查（`dispatch/M10/investigation-t02-prefix.md`），它的结论与收口条件已写死：**判定"这一轮是不是被改过"必须有创建时的独立记录，不能由传入对象自证**。本轮就照它给的严格方案做，**不放宽判据、不删反证**。

## 要做的

采用调查方案的 (a)：**活动期身份表 + 创建时快照**。

1. 工厂（`channel_adapter.py:49` 起的轮次上下文）在 `yield` 前把**原对象 id → (kind, prefix)** 登记进模块级表；`finally` 里按键撤销（强引用随上下文存活，撤销后不留泄漏，也不会被后续 `id` 复用误认）。
2. `execute`（`:287` 起）取 `record = 表.get(id(scope))`，**只认已登记且 `is` 同一对象**的记录；随后比较 `(scope.kind, scope.prefix) == record`，**用 record 里的前缀**去创建目录（不要用 `scope` 上的字段）。未登记、子类伪造、过期对象、双改配对，全部在 I/O 前返回 `E_FIELD_OUT_OF_RANGE`，`mkdtemp` 与 runner 零调用。
3. 保留 r3/r4 已通过的其它行为：普通请求用 `codist-spool-`、probe/dispatch 各用固定前缀与原有父层级、`:305` 把子进程三个 TEMP 覆盖为实际 spool、`:315` 的 `xb` 补建日志。

## 新增断言（放 `tests/test_channel_adapter.py`，无行数上限）

在既有互换用例旁补**一例**：真实 probe 对象**同时**把 `kind` 与 `prefix` 改成合法 dispatch 配对 → 断言 `E_FIELD_OUT_OF_RANGE`、`mkdtemp` 零、runner 零、父目录为空。

**反证**：只把"与创建记录比较"换回"比较两个当前字段"，这一例必须**单独变红**（既有两个单向互换用例即使仍绿也不能替代它）。实跑并记录实际元组。

## 预算（硬约束）

| 文件 | 现 | 上限 |
|---|---:|---:|
| `src/codist/channel_adapter.py` | 475 | **475** |
| `tests/test_channel_adapter.py` | 826 | 无新上限 |
| `tests/test_m10_dispatch_wiring.py` | 1259 | 1264 |

登记/撤销/查表大约要 +4 行，适配器**没有余量**，必须用等价压缩腾出来（优先：把 `kind` 属性与 `:288-289` 的查表+等值两行合并进 `record` 比较，让"查表→比较→取前缀"共用三行）。**不许**删既有断言、**不许**降错误码。装不下就 `propose` 报精确差几行。

**禁写**：`supervisor_*.py`、`plan_model.py`、`ledger_*.py`、`submit.py`、`doctor.py`、`review.py`、`process_tree.py`、`tests/test_m10_preflight.py`、`tests/test_m10_dispatch_wiring.py`（本轮无需改它）、ARCH、图纸、账本、`dispatch/**`（除 `report-r5.md`）。

## 必跑证据

- 8 条 C-01..C-08 原命令
- `tests.test_m10_dispatch_wiring`、`tests.test_m10_preflight`、`tests.test_channel_adapter`、`tests.test_worker_contract`
- `py -X utf8 -m codist.drawing check drawings/DRW-0054.md --root .` → exit 0
- 新用例的实跑元组 + 单独反证
- 行数表

## 回执

`dispatch/DRW-0054/T02/report-r5.md`。结论先行 → 登记/查表/撤销各改在哪 → 新用例与反证 → 行数（必须 ≤475）→ 套件与 drawing check → 未动项。
