# C10-M7 · DRW-0021/T03 r2：修 astra P1-1/P1-2、P2 W-06

只改 `src/codist/activation.py`、`src/codist/dispatch.py`、`tests/test_worker_contract.py` 的 `Activation` 与本任务夹具/收据；不改图纸/ARCH/根账本，不写 Git。先读 `codex-review.md`。

## P1-1 派工目标与激活图号必须一致

- `once` 在判激活前核对 `spec.target` 的图号前缀与 `spec.drawing_id` 一致：`target` 形如 `DRW-0021/T03` / `DRW-0021` 时，前缀必须是 `drawing_id`；不一致 → `E_DRAWING_NOT_ACTIVE`（或 `E_FIELD_OUT_OF_RANGE`，用已登记码），runner 0 次、无 started。
- 补测试：`target="DRW-0022/T03"` + `drawing_id="DRW-0021"` + 已激活 rev → 拒。

## P1-2 激活前必须有已注册版本

- `activation.activate` 在追加 `drawing.activated` 前，必须能在账本找到同 `(drawing_id, revision)` 的 `drawing.validated` 事件；没有 → `E_DRAWING_NOT_ACTIVE`（或 `E_FIELD_MISSING`），不得追加激活事件。
- 测试夹具先以 `validator` 写一条 `drawing.validated`（payload 至少含 drawing_id/revision/drawing_hash/json_hash/prd/task_ids），再调 `activate`；未注册 revision 的负例拒。
- CLI smoke 用仓库里已注册的 `DRW-0021` rev2（先确认账本有 `drawing.validated`；若没有，不要激活真实图，改用临时根夹具）。

## P2 W-06 缺参数码

- `dispatch.main activate` 缺 `--revision` 时，argparse 目前走 `E_USAGE`。在解析前检查 `--drawing-id`、`--revision`、`--at` 是否存在；缺任一 → stderr `E_FIELD_MISSING`，退出 2。
- 补 CLI 负例日志。

## 不在本轮改的

- CLI 的 supervisor actor 是工具上下文约定（与 `review`/`arch` 等既有命令相同）；worker 入口是 API，直接 actor 已由能力表拒。若你在 r2 仍认为这是 P1，请在复审中标出并给最小改法，但不要在本轮改其他命令的信任模型。
- 无三轴的 legacy spec 按 REQ-146 兼容；不要为它补激活门，避免打断历史两事件回放。

## 验证

```
py -m unittest tests.test_worker_contract.Activation
py -m unittest tests.test_worker_contract.Activation.test_c1   # … c5
py -m unittest tests.test_worker_contract.Stage tests.test_dispatch_events
```

指定回归同 r1。不跑全量、不跑 `arch check`、不写 Git。

## 收据

在 `dispatch/DRW-0021/T03/receipt.md` 追加「r2」一节：目标图号核对、注册前置、W-06、新增测试与 re-red 证据。保留 r1。日志追加到 `run/`。

最后一行 `STATUS: done`。
