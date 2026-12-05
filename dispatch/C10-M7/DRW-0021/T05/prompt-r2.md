# C10-M7 · DRW-0021/T05 r2：教学债豁免与复跑来源

只改 `src/codist/teaching.py`、`tests/test_worker_contract.py` 的 `Teaching` 与收据/夹具；不改图纸/ARCH/根账本，不写 Git。先读 `codex-review.md`。

## P1-1 教学债 `waived` 必须有有效操作员豁免

- 教学债 `status=="waived"` 时，必须有 `waiver`：
  - `authorization` 匹配 `review_debt.WAIVER_AUTHORIZATION`；
  - `expires_at` 是带时区 ISO-8601，且传入的收口时点 `now < expires_at`；
  - 缺 waiver、格式错误、已过期 → gap（`E_REVIEW_DEBT_SHAPE`），不得清零。
- `require_increment` 增加 `now` 参数（或 `materials["now"]`），closure 传入收口时点。
- 补测试：到期日早于 now 的 waived 债 → 拒；合法未到期 waiver → 放行；缺 authorization → 拒。

## P1-2 后续里程碑不得自己和自己比

- `baseline=false` 时 `previous_run != run_id`；相等 → `E_FIELD_OUT_OF_RANGE`。
- `previous_hits` 与 `wall_hits` 必须都是非负整数；缺一拒绝（已有）。
- 补测试：`previous_run == run_id` + 两份不同计数 → 拒；不同 run → 放行。

## P2-1 W-16 错误码

- 教学债缺 `owner`/`due`/`status` → `E_REVIEW_DEBT_SHAPE`（与 P2 债同码），c4 断言同步。

## P2-2 RUN10 基线

- 在 `dispatch/C10-M7/RUN10.json` 写一份可复核的冷启动基线：`run_id`、`at`、`command`、`tests`、`failures`、`wall_hits`、`baseline:true`。若全量套件当前未绿，就写“本轮 M7 施工前的冷启动基线（f64c9d1）”，引用当时 `3220 tests OK` 的记录；不要伪造未发生的运行。
- 收据引用该文件。

## 验证

```
py -m unittest tests.test_worker_contract.Teaching
py -m unittest tests.test_worker_contract.Teaching.test_c1   # … c4
py -m codist.closure check --milestone M6 --root tests/fixtures/review/p2-debt/closed
```

指定回归同 r1。不跑全量、不跑 `arch check`、不写 Git。

## 收据

在 `dispatch/DRW-0021/T05/receipt.md` 追加「r2」一节；把 `STATUS: blocked` 改 `STATUS: done`（保留阻塞历史）。日志追加到 `run/`。

最后一行 `STATUS: done`。
