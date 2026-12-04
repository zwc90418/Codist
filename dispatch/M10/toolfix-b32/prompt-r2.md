# B32 最终修复：授权漂移 fail-closed 与 Windows 持锁宿主内签发

你是本仓施工 worker。本班按 `dispatch/M10/toolfix-b32/design.md` 完成 B32 最终修复，允许写：

- `src/codist/supervisor_bundle.py`
- `src/codist/supervisor_bundle_state.py`
- `tests/test_supervisor_bundle.py`
- `tests/test_supervisor_bundle_state.py`
- 证据与说明只写 `dispatch/M10/toolfix-b32/`

不碰其它源码、T02 冻结五文件、`worker.py`、`supervisor_wake.py`、`prd/ arch/ drawings/ ledger/ reviews/ .codist/`，不写 Git，不跑全仓套件，不起督导进程，不调用 codex/agy 自评审。

## 必读

- `dispatch/M10/toolfix-b32/design.md`（最终裁定，取代此前设计）
- `dispatch/M10/toolfix-b32/astra-r2.md`
- `dispatch/M10/investigation-b32-r2.md`
- 当前四个允许文件

## 必须实现

### F-04：授权存在时任何 delta 都 fail-closed

1. `ca-*` 键改为 `_state_name("ca", task, dispatch_id, run_id)`；`bundle_sha256` 仍留在签名载荷与 `_CUMULATIVE_ID` 中。
2. `_snapshot` 在调用 `_extract_snapshot` 前先按本派工身份读取 `ca-*`。
3. 无授权时保持原普通路径：零改动报原 `/changed`，有改动走普通 delta。
4. 有授权时先核对签名身份、baseline 标记、workspace fingerprint、declared、drawing pin、bundle/diff 与 gate inputs；任何新增/删除/字节/mode 漂移都在写 admission 前拒绝。
5. 把 `cumulative_bundle_sha256` 持久进签名 persisted baseline；`BundleProducer` 与 `recover` 均保留。即使 `ca-*` 被删除，只要 baseline 标记存在，就不得回退普通 delta。
6. 累计采纳只允许 round 1；round 2/3 拒绝且不得写 admission/round claim。

### F-05：Windows 持锁宿主内签发

1. 新增 `stage_cumulative_bundle(root, *, task, bundle_sha256, state=None) -> str`：
   - 验 root/task/64-hex；
   - 读已验证账本，要求目标任务 active 且无 in-flight；
   - 严格验累计 bundle、diff、`pub-*`、工作树、declared、drawing pin 与门禁配置；
   - 写签名 `cs-(task, expected_head)`，同键同体幂等、异体冲突；返回 `expected_head`。
2. `wrap_execute` 在拍 baseline 前读取匹配当前账本头的 `cs-*`，核对 task/head/workspace/declared/drawing pin/config inputs/bundle 摘要；漂移在 `dispatch.requested` 前拒绝。
3. baseline 文档记录 `cumulative_bundle_sha256`。
4. `_wrapped` 进入 `st.lock_key_for_child(...)` 后、`execute(...)` 前：
   - 验证 `dispatch.started` 活跃；
   - 验证该 dispatch 的 `dispatch.requested.prev_hash == expected_head`；
   - 持锁宿主内调用 `authorize_cumulative_bundle(... state=st)` 签发 `ca-*`；
   - 清理已消费的 `cs-*`；
   - 再执行 worker。
5. 预授权存在时，把对应 `pub-*` 一并加入 worker 执行期 `protected_files`。
6. 外部 orchestrator 不再调用授权 API；只原样转发请求并恢复正式报告 ACL。

### 风险 6.3：Windows host_key 锁竞争

- 合并 `HostBundleState.host_key()` 的 `_STATE_LOCK` 临界区，确保 Windows 零共享打开 `host.key` 期间不会被同进程另一线程抢先进入 `lock_key_for_child`。
- 只做最小锁边界修复，不改变签名、缓存、回滚拒绝或跨进程安全语义。
- 在 `tests/test_supervisor_bundle_state.py` 增加可离线复现的回归证据；若 Windows  race 无法确定性构造，至少用受控线程/锁探针证明临界区覆盖打开动作，并保留既有 state 套件全绿。

### P3

- 将 `_cold_recover_host` 的请求筛选、数字轮次排序与重放展开为显式循环，保持语义不变。

## 测试要求

至少覆盖：

- 同一 producer 签 `ca-*` 后新增文件、修改已有文件、删除/覆盖 bundle：无 admission、评审 0 次、原 bundle/diff 字节不变。
- 删除 `ca-*` 后制造真实 delta：仍因 baseline 标记拒绝。
- Windows 独立子进程在宿主 `host.key` 独占期间不能读密钥/签授权；正式宿主内时序可签，独立转发进程只搬请求。
- 无授权零改动仍拒绝；跨 dispatch/run/task、复制 `ca-*`、旧 `cs-*` 对新账本头重放均拒绝。
- 同派工冷重放评审累计 1 次；round 2 累计采纳拒绝。
- baseline/workspace/declared/drawing pin/gate inputs/bundle/diff 漂移与预置假绿拒绝。
- 门禁仍从只读快照导入，宿主绝对 `PYTHONPATH` 不能逃逸。
- 原请求首绑、未知结果禁重跑、真实桥回据与 worker receipt 链不削弱。

## 命令与原始证据

使用仓库规定的 `{python}`（优先 `py -X utf8`，否则 `python -X utf8`），`PYTHONPATH=src`。保留原始输出：

```bat
{python} -m unittest tests.test_supervisor_bundle -v > dispatch/M10/toolfix-b32/run/40-r2-unittest-bundle.out 2>&1
{python} -m unittest tests.test_supervisor_bundle_state -v > dispatch/M10/toolfix-b32/run/41-r2-unittest-bundle-state.out 2>&1
{python} -c "from pathlib import Path; print(len(Path('src/codist/supervisor_bundle.py').read_text(encoding='utf-8').splitlines())); print(len(Path('src/codist/supervisor_bundle_state.py').read_text(encoding='utf-8').splitlines()))" > dispatch/M10/toolfix-b32/run/42-r2-line-count.out 2>&1
{python} -m codist.arch check arch/ARCH-0001.md > dispatch/M10/toolfix-b32/run/43-r2-arch-check.out 2>&1
```

若首次套件遇 Windows `host.key` 瞬态锁冲突，保留首次输出并原样重跑；最终必须有完整通过输出。不得用重跑掩盖确定性失败。

## 交付

写 `dispatch/M10/toolfix-b32/implementation-r2.md`：首行 `STATUS: done/blocked`，列 F-04/F-05/风险 6.1/6.2/6.3/P3 的 file:line 修法、测试与命令退出码、跨进程锁证据、T02 五文件/bundle 未变证明、没碰的目录与没写 Git。

**不要创建 `report.md`，不要自评审。**
