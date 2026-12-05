**P0**　未发现。

**P1**　两条路径仍能放行施工。

- **P1-2 注册前置只修复了首次激活。** 首次 `activate` 会按图号和版本核对 `drawing.validated`，缺注册时拒绝且账本字节不变，归档中的注册也能放行。但已有同键激活时，`activate` 在检查注册前直接返回，`require_active` 也只查激活事件。r1 收据已有实际例子：账本第 1 条就是 `DRW-0021@1` 的激活。用这种前态调用 r2，同版本仍能通过代码派工的激活门。[首次激活检查](F:/codist/src/codist/activation.py:79) · [归档用例](F:/codist/tests/test_worker_contract.py:1210) · [重放提前返回](F:/codist/src/codist/activation.py:76) · [派工读取](F:/codist/src/codist/activation.py:24) · [r1 收据](F:/codist/dispatch/DRW-0021/T03/run/CLI-smoke.out:6)
- **无三轴入口能启动全新的代码派工。** 现有用例从 `code/code/build` 的施工 spec 出发，保留 `drawing_id` 和 `drawing_revision`，清空三轴后，在空账本上调用 `once(root, spec=spec, runner=run)`，省略 `expected_stage`。用例明确断言 runner 调用一次，并写入 `requested → started → ended`。同一调用形状提供施工 `command` 时，`once` 会选用真实命令 runner。这条路径能首次启动施工，超出历史重放的兼容边界。[施工 spec](F:/codist/tests/test_worker_contract.py:1974) · [首次派工断言](F:/codist/tests/test_worker_contract.py:2133) · [runner 选择](F:/codist/src/codist/dispatch.py:620) · [激活门条件](F:/codist/src/codist/dispatch.py:637)

**P2**　W-14 的收据仍不能定位拒绝点。探针在调用 `once` 前已损坏账本，前置的 `_check_existing` 会先读取账本。直接调用 `require_active` 的断言有效，但派工断言只能证明损坏账本阻止启动。[探针](F:/codist/tests/activation/require_active/probe.py:39) · [前置读取](F:/codist/src/codist/dispatch.py:608)

**已修复**　P1-1 的两种目标写法 `DRW-0022/T03`、`DRW-0022` 均有断言：借用已激活的 `DRW-0021@1` 会被拒，每次只留下 `requested`，runner 共调用 0 次。W-06 的 CLI 收据确认缺 `--revision` 输出 `E_FIELD_MISSING`、退出 2，账本字节不变。以上为只读核对，`Activation` 10 项通过取自 r2 运行记录。[错图号断言](F:/codist/tests/test_worker_contract.py:1273) · [CLI 收据](F:/codist/dispatch/DRW-0021/T03/run/r2-CLI-smoke.out:3) · [10 项运行记录](F:/codist/dispatch/DRW-0021/T03/run/r2-Activation.out:14)

REVIEW: block