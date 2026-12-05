# C10-M7 · DRW-0021/T03 r3：修 r2 复审的 2 条 P1

只改 `src/codist/activation.py`、`src/codist/dispatch.py`、`tests/test_worker_contract.py` 的 `Activation`/相关 legacy 用例、`tests/activation/require_active/probe.py` 与收据；不写 Git。先读 `codex-review-r2.md`。

## P1-1 既有激活也不能绕过注册

- `require_active` 必须同时找到同 `(drawing_id, revision)` 的 `drawing.validated`；只有 `drawing.activated` 没有注册 → `E_DRAWING_NOT_ACTIVE`。
- `activate` 的同键重放路径也要先核注册：已有激活但缺 `drawing.validated` → 拒绝，不得直接返回既有事件。
- 补测试：预置一条「只有 activated、没有 validated」的账本（模拟 r1 遗留），`require_active` 与代码派工都拒；补 validated 后才放行。

## P1-2 无三轴入口不得启动全新代码派工

- `once` 在 `worker_type/artifact_kind/stage` 全缺且无 `expected_stage` 时：
  - 若账本里已有同 `dispatch_id` 的历史 `dispatch.requested`/`ended`（legacy 两事件回放）→ 允许旧路径；
  - 若没有同 id 历史（空账本/全新派工）→ `E_DISPATCH_NO_STAGE`，runner 0 次、无 started。
- 更新现有 legacy 用例：先写历史 `dispatch.requested→ended` 两事件，再调用 `once`，断言只读复用、不新写 started；另加空账本 legacy spec → `E_DISPATCH_NO_STAGE`。
- 不改三轴路径与代码派工激活门。

## P2 W-14 证据

- 探针改为：先构造一条**格式合法**的 `drawing.activated`（validator 写 `drawing.validated` 后 supervisor 激活），再在激活读取前损坏账本；断言 `require_active` 返回 `E_LEDGER_SCHEMA` 且不追加。或直接单测 `require_active`，在收据里写明派工断言只覆盖前置读取。

## 验证

```
py -m unittest tests.test_worker_contract.Activation
py -m unittest tests.test_worker_contract.Activation.test_c1   # … c5
py -m unittest tests.test_worker_contract.Stage tests.test_dispatch_events
```

指定回归同 r1。不跑全量、不跑 `arch check`、不写 Git。

## 收据

在 `dispatch/DRW-0021/T03/receipt.md` 追加「r3」一节：注册前置对既有激活的重放、legacy 空账本拒绝、历史回放仍兼容、W-14 新证据。保留 r1/r2。日志追加到 `run/`。

最后一行 `STATUS: done`。
