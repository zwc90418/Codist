# B32 最终修复独立复审（r3）

你是只读 reviewer。评审当前工作树中的 B32 最终修复，不改文件、不跑测试套件、不写 Git。

## 必读

- `AGENTS.md`、`docs/roles/REVIEWER.md`
- `dispatch/M10/toolfix-b32/design.md`（最终裁定）
- `dispatch/M10/toolfix-b32/prompt-r2.md`
- `dispatch/M10/toolfix-b32/implementation-r2.md`
- `dispatch/M10/toolfix-b32/astra-r2.md`
- `dispatch/M10/investigation-b32-r2.md`
- `src/codist/supervisor_bundle.py`
- `src/codist/supervisor_bundle_state.py`
- `tests/test_supervisor_bundle.py`
- `tests/test_supervisor_bundle_state.py`
- `src/codist/supervisor_wake.py`、`src/codist/worker.py`（只读核对正式调用时序，禁止修改）

## 必须逐项裁决

1. **F-04**：`ca-*` 键是否只绑 `(task,dispatch_id,run_id)`；同一 producer 授权后新增/修改/删除/mode 漂移是否在普通 delta 发布前拒绝；删除/覆盖 bundle 是否仍能定位授权；原 bundle/diff 是否字节不变。
2. **baseline 持久标记**：`cumulative_bundle_sha256` 是否进入签名 baseline 并被 producer/recover 保留；删除 `ca-*` 后制造真实 delta 是否仍 fail-closed。
3. **F-05**：`cs-*` 是否按账本头签名、单次消费、不进 prompt/worker 可写面；`wrap_execute` 是否在 `dispatch.requested` 前验 cs；`_wrapped` 是否在 `dispatch.started` 后、持锁宿主内、`execute` 前签 ca；外部转发是否零密钥接触。
4. **Windows 锁**：独立子进程在宿主持锁期间不能读 `host.key`/签授权；宿主内签发不依赖跨进程窗口；`host_key` 临界区修复是否真正覆盖 Windows 零共享打开，且未削弱缓存/回滚拒绝。
5. **风险 6.1/6.2**：累计采纳禁 round 2/3；预授权存在时 `pub-*` 是否纳入 worker 执行期只读钉锁。
6. 无 `cs-*`/`ca-*` 的普通零改动仍拒绝；跨 dispatch/run/task、复制 ca、旧 cs 对新 head 重放均拒绝。
7. 同派工冷重放评审累计 1 次；未知结果禁重跑、请求首绑、material key、`adm/rd/rdc`、真实桥回据与 worker receipt 链不削弱。
8. 门禁仍从只读快照导入；baseline/workspace/declared/drawing pin/gate inputs/bundle/diff 漂移与预置假绿均拒绝。
9. 写集是否仅四个允许文件；两个生产文件是否 ≤400 行；T02 五文件与累计 bundle/diff 是否未变；是否新增模块或改 state schema/图纸/账本。
10. P3 可读性是否可接受为 pass-with-notes；若出现新 P0/P1 必须 FAIL。

## 输出

写 `dispatch/M10/toolfix-b32/astra-r3.md`。首行 `PASS` 或 `FAIL`，列 P0/P1/P2/P3 findings；每条给 file:line、可复现路径、影响与最小修法。PASS 时逐项说明上述 10 项结论，并明确 F-04/F-05 与风险 6.1/6.2/6.3 是否关闭。不要仅凭 worker 自述。
