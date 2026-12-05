# DRW-0049 / T01 第三轮：修 astra r1 的两条 P0 + 两条 P1

图纸已升到 **rev3**（`task.activated` 1412 / `drawing.activated` 1413），rev3 追加了三个写集文件：`src/codist/ledger_store.py`、`tests/test_arch_schema_versions.py`、`tests/test_ledger_core_closure.py`。额度我也抬了：`ledger_core ≤1010`、`ledger_shapes ≤560`、`ledger_store ≤510`、`agents_config ≤410`、`arch_ratchet ≤400`、`arch_headroom ≤400`（`arch check` 现为 0，别把它弄回红）。

评审原文在 `dispatch/DRW-0049/T01/astra-r1.md`，先读它。下面是**我的裁定**，照裁定实现，不要自选替代方案。

## P0-1：消费端不许相信分配自报的 `to`

现在 `arch_ratchet` 直接把 `to` 当上限。常设授权（+50%）下写 `to=801` 也能绿。

**改法**：把算术搬到 `arch_headroom`（它才是额度的唯一权威），`arch_ratchet` 只调用：

```python
def allowed_to(start: int, limit: int, *, single_grant: bool = False) -> int:
    basis = max(start, limit)            # start = 分配记录里的 from（分配前实测）
    return basis + (limit if single_grant else limit // 2)
```

消费端规则：

- 取该文件**最新一条有效**分配（见 P1-3）；
- `to` 必须 `from < to <= allowed_to(from, limit, single_grant=…)`；
- `single_grant` 从**被引用的授权**上读：给 `ratchet_headroom@1` 的 scope 加一个可选布尔 `single_grant`（默认 false），这属于 `GRANT_SCOPE_FIELDS` 的合法扩展，同时保持历史记录合法；
- `to` 超上限时**不得放行**，报 `E_ARCH_RATCHET_GROWTH`，消息里写出 `to`、`allowed_to` 与 `from`；
- `limit` 由调用方注入，缺省 `arch_review.LINE_LIMIT`（400）；T02 会把运行时 `arch.line_limit` 接进来。

`tests/test_m10_ratchet_engine.py` 补三类用例：`from=400, to=601`（无 single_grant → 拒）、`from=400, to=800, single_grant=true → 放行`、`from=400, to=801, single_grant=true → 拒`。

## P0-2：额度必须核对授权的里程碑范围

`allocation_valid` 现在只比 `scope.kind`。M10A 的授权不能给标了 `M10B` 的分配背书。

**改法**：在 `allocation_valid` 里加范围核对——
- 分配带 `milestone`：授权 `scope.milestone` 必须**等于**它；
- 分配不带 `milestone`：授权也不得带 `milestone`（不接受"省略 = 不限范围"）。

补一条用例：M10A 授权 + `milestone: M10B` 的分配 → 不授予额度。

## P1-3：坏引用不许截断更早的有效额度

现在 `arch_ratchet:195` 找到最新一条就不再看更早的；一条坏引用会让同文件更早的合法额度**也变红**。

**改法分两层**：

1. **消费端**（`arch_headroom.pick_allocation`）：按 `seq` 从新到旧扫描，跳过无效的（引用不存在 / 范围不符 / 过期 / 撤销 / `to` 超上限），取**最新一条有效**的。坏事件不授予额度，也不遮蔽旧额度。
2. **追加端**（`ledger_store`）：追加 `ratchet.allocated` 时在锁内做**引用完整性**校验——被引用的 `grant_seq` 必须已存在、必须更早、其 payload 的 `scope.kind` 必须是 `ratchet_headroom@1`、里程碑（如果有）必须与分配一致；不满足就抛错且**不落事件**。到期与撤销**不在追加端判**（那是 service 的 `allocation_valid` 的事，io 层不重复判业务）；请在 `report-r3.md` 里写明这条分层理由。

补两条用例：坏引用追加被拒（账本事件数不变）；账本里已有坏分配时，同文件更早的合法额度仍放行。

## P1-4：两条旧闭集断言显式登记新事件

- `tests/test_arch_schema_versions.py:149`：44 → 45，并在注释里写明这一次增量是 `ratchet.allocated`；
- `tests/test_ledger_core_closure.py:159`：扣除清单补 `ratchet.allocated`，恢复"历史集合等值"断言。

**不许**把断言改成 `<=`、`in`、`issubset` 之类的弱化写法——防静默增删的口径必须保留。

## 写集（rev3）

`src/codist/arch_headroom.py`、`src/codist/ledger_core.py`、`src/codist/ledger_shapes.py`、`src/codist/arch_ratchet.py`、`src/codist/ledger_store.py`、`tests/test_m10_ratchet_engine.py`、`tests/test_event_payload_shapes.py`、`tests/test_arch_schema_versions.py`、`tests/test_ledger_core_closure.py`、`dispatch/DRW-0049/T01/**`。

禁止：`ledger/**`、`arch/**`、`prd/**`、`drawings/**`、`reviews/**`、`.codist/**`、其他任何文件、Git 写操作。

## 证据（原样贴，四组必须全绿）

```
py -X utf8 -m unittest tests.test_m10_ratchet_engine
py -X utf8 -m unittest tests.test_event_payload_shapes tests.test_arch_schema_versions tests.test_ledger_core_closure
py -X utf8 -m unittest tests.test_m10_grant tests.test_arch_review tests.test_arch_v4_gates tests.test_arch_ratchet_anchor
py -X utf8 -m codist.arch check arch/ARCH-0001.md --json
```

`arch check` 允许保留 `W_ARCH_PLANNED_MATERIALIZED` 与预算未校准两条告警，**不许**出现 `block`。

回执覆盖 `dispatch/DRW-0049/T01/report-r3.md`，逐条对上 P0-1 / P0-2 / P1-3 / P1-4。不要写账本、不要改 `arch/`、不要跑 `scripts/review.py`、不要开宿主 Goal。
