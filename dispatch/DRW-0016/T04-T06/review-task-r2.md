# DRW-0016 / T04+T05+T06 自评审 r2（只读复审）

r1 结论：`P0=0 P1=0 P2=0`，P3-1 指出两处表述/覆盖可以更准确：

1. `tests/milestones/check/stale_pin/probe.py` 的正向对照 docstring 说“只把账本补成已注册
   rev2”，实际还写了 PRD 产物、REGISTRY 与 ARCH 注册；
2. `tests/drawing_selfproof/check_selfproof/ghost/probe.py` 的 CLI 层只筛选目标码，
   没有断言真实入口 `check_selfproof` 的首条 finding。

本轮只读复审，请只核这两点是否已修，并重新给 P0/P1/P2 计数。**只读**：不改文件、
不跑测试套件、不 Git。

## 变更点

- `tests/milestones/check/stale_pin/probe.py`
  - 正向对照 docstring 改成“在临时副本上重建账本到已注册 rev2（补产物/REGISTRY/ARCH），
    check 退 0”。
  - 新增输出：`dispatch/DRW-0016/T05/run/02b-stale-pin-probe.out` +
    `T05/run/gates.log` 的 `02b` 行（exit=0 + sha256）。
- `tests/drawing_selfproof/check_selfproof/ghost/probe.py`
  - 两条负例（DRW-0001、DRW-0002）在函数入口新增
    `findings[0]["code"] == "E_ARTIFACT_UNPRODUCED"` 断言；CLI 仍断言 exit 2 与目标码条数。
  - 新增输出：`dispatch/DRW-0016/T04/run/04b-ghost-probe.out` +
    `T04/run/gates.log` 的 `04b` 行（exit=0 + sha256）。

## 请核

1. 这两处修改是否确实解决了 r1 的 P3-1，且没有把断言变宽/变空、没有 `skipTest` /
   `assertTrue(True)`。
2. 修改后的探针是否仍然断言“真实入口 + 退出码 + 首条码”：
   - no-src：首条 `E_STEP_CMD_UNRESOLVED`；
   - ghost：真实入口 `check_selfproof` 首条 `E_ARTIFACT_UNPRODUCED`（函数级），CLI exit 2；
   - stale-pin：CLI stdout 首条 `E_MS_PRD_MISMATCH`，坏账本 stderr 首码
     `E_SEGMENT_TAMPERED`。
3. 新的 `04b` / `02b` 输出与 `gates.log` 里的 sha256 是否一致；旧的 `04` / `02` 行是否
   保留未改写（允许用 ANNOTATION 说明新行取代旧行）。
4. 是否仍没有改 `src/` 或既有测试（只读无法判历史时请明确说明）。

## 输出

逐条结论 + `P0=<n> P1=<n> P2=<n>`（最后一行）。
