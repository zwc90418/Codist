STATUS: blocked

# DRW-0049 rev13 / T04 回执

**申请 repair，不申请受理。** 临时映射规则已下沉到 domain，追加、回读与薄委派均通过离线测试，未引入越层依赖或环。全绿仍卡在两条旧闭集断言和一条实仓 ARCH 增长门禁。

## 已实现

- `src/codist/ledger_core.py:240` 是唯一映射判定：未知层和正式 ARCH 已登记的模块分别拒绝。事件已登记到类型闭集、仅 `supervisor` 权限及三项非空字符串形状；三段式命名仅豁免 `arch.module.provisional`，`GOOD` 已补正例。
- `src/codist/ledger_store.py:26` 持账本锁读取已校验的前序事件，验快照路径、字节 SHA-256 和 ARCH 内容哈希后直接调领域规则，在切段、写事件或写 `HEAD` 之前拒绝。`src/codist/ratchet_inputs.py:117` 按 seq（含跨段）以各条映射前最近的注册事件验真并直接调同一规则，不用后续或工作区正文倒推历史。
- `src/codist/arch_headroom.py:78` 只委派，保留原签名及 `HeadroomError` 文案、`fix` 和错误优先级；额度算术与分配回放不变。`tests/test_m10_provisional.py:80` 验证同输入同结论并断言实际调用领域函数，保留三条反例，另验证快照篡改拒写及跨段回放。

## 实测证据

`py -0p` 无解释器登记；用本机 CPython 3.12.9 执行下列参数（`-X utf8`、`PYTHONPATH=src`，禁写字节码）。

| 命令参数 | 实测 |
|---|---|
| `-m unittest tests.test_m10_provisional` | 0：8 通过 |
| `-m unittest tests.test_event_payload_shapes` | 0：22 通过 |
| `-m unittest tests.test_arch_schema_versions tests.test_ledger_core_closure` | 1：24 条中 22 通过，2 条旧闭集断言失败 |
| `-m unittest tests.test_m10_ratchet_engine tests.test_m10_ratchet_config` | 0：45 通过 |
| `-m unittest tests.test_arch_review tests.test_arch_v4_gates tests.test_arch_ratchet_anchor` | 0：35 通过 |
| `-m codist.arch headroom --json` | 0：生效行限 400；158 文件逐项吻合 `splitlines()`，51 个超限，默认剩余额度逐项复算吻合 |
| `-m codist.arch check arch/ARCH-0001.md --json` | 2：仅 `E_ARCH_RATCHET_GROWTH` 阻断；无 `E_ARCH_LAYER_IMPORT`，另有既有 `W_ARCH_BUDGET_UNCALIBRATED` |

补测 `tests.test_ledger_read tests.test_ledger_split tests.test_ledger_recover tests.test_ledger_head`：0，60 通过。静态导入图复核两处 IO 可达 `ledger_core`、不可达 `arch_headroom`，涉及的新依赖均无反向可达路径。`git diff --check` 通过。实测行数/派工上限：`arch` 169/400，`arch_headroom` 191/400，`ledger_core` 1070/1070，`ledger_shapes` 580/580，`ledger_store` 410/545，`ratchet_inputs` 327/400。

## 需要裁定

- `tests/test_arch_schema_versions.py:150` 固定为 45 类，实际 46 类；`tests/test_ledger_core_closure.py:158` 的历史基线差集未列新事件。独立复算：唯一新增 `arch.module.provisional`，无删除。请授权这两处只追加新类型预期，不改其他闭集断言。
- `src/codist/arch_headroom.py:178` 的现行规则跳过 `from > anchor` 的分配。`ledger_core` 的锚点为 1039；seq 1459 的 `from=measured_from=1046`、`to=1070`。实仓只读复算：不带锚点选到 1070，带锚点仅选到 seq 1425 的 1052，挡住实测 1070。请督导按现行流程补有效分配：审批实测须与 `from` 一致、`from` 不高于锚点、`to` 至少覆盖 1070；或按已注册的基线流程处理。不要改旧事件或放宽回放规则。

实仓 `ledger/current.jsonl` 与 `ledger/HEAD.json` 验证前后 SHA-256 一致；未写账本、ARCH、白名单、注册制品或 Git，未运行外部评审或宿主 Goal。
