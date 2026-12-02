# DRW-0049 / T01 第四轮：P0-2 改成"继承"而不是"必须同值"

你上一轮的实现没问题，**是我给的口径太严**。`tests/test_m10_grant.py` 属于已受理的 `DRW-0048/T01`，那 13 条夹具不能改（改已受理任务的文件会被 `amend --reason repair` 的 `E_AMEND_DROPS_ACCEPTED` 门挡下，也不该拿改测试去迎合新规则）。所以改口径，不改夹具。

## 唯一改动：里程碑范围判定

把"分配的 `milestone` 必须与授权同值或同时省略"改成**继承**语义：

```
effective_milestone = allocation.milestone if "milestone" in allocation else grant_scope.milestone
```

判定规则（三条，缺一不可）：

1. 分配**带** `milestone`、授权也带：两者必须**相等**，否则不授予额度；
2. 分配**带** `milestone`、授权**不带**：不授予额度（点了名的范围必须有对应的授权范围背书）；
3. 分配**不带** `milestone`：**继承**授权的 `milestone`（授权带则跟着带，授权不带则同为不限范围）。

这条要同时落到两处，且判据只写一次（放 `arch_headroom`，`ledger_store` 与 `arch_ratchet` 都调它）：

- 消费端（`arch_headroom.pick_allocation` / `allocation_valid` 路径）；
- 追加端（`ledger_store` 的引用完整性校验）。

注意：**"继承"不等于"放行到无关里程碑"**——`M10A` 授权背书标了 `M10B` 的分配仍然必须拒。这是评审那条 P0 的原意，别在放宽时不自觉地把洞又打开。

## 补一条用例

`tests/test_m10_ratchet_engine.py` 加：授权 `M10A` + 分配**不带** `milestone` → 授予额度（继承）；同一授权 + 分配带 `M10B` → 不授予。原有用例里凡是按"必须同值"写的断言，按继承语义改正。

## 其余不动

上一轮的 P0-1（`allowed_to` 上限）、P1-3（跳过坏引用取最新有效 + 追加端引用完整性）、P1-4（45 类与扣除清单）保持现状。`tests/test_m10_grant.py` 一行都不要改——它是别人的已受理证据。

## 证据（四组必须全绿）

```
py -X utf8 -m unittest tests.test_m10_ratchet_engine
py -X utf8 -m unittest tests.test_event_payload_shapes tests.test_arch_schema_versions tests.test_ledger_core_closure
py -X utf8 -m unittest tests.test_m10_grant tests.test_arch_review tests.test_arch_v4_gates tests.test_arch_ratchet_anchor
py -X utf8 -m codist.arch check arch/ARCH-0001.md --json
```

第三组上一轮是 54 项 / 13 failures，这轮必须 **54 项 0 failure**；`arch check` 仍是 `findings: []`。

回执覆盖 `dispatch/DRW-0049/T01/report-r4.md`，并明确写一句"没有改 `tests/test_m10_grant.py`"。不要写账本、不要改 `arch/`、不要跑 `scripts/review.py`、不要开宿主 Goal。
