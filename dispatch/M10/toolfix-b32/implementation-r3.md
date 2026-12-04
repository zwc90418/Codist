STATUS: done

# B32 F-06 实现记录

- `src/codist/supervisor_bundle.py:169`、`:171` · `authorize_cumulative_bundle` 在恢复 baseline 前校验 `bundle_sha256`，非法值报 `E_FIELD_OUT_OF_RANGE /bundle_sha256`。验签恢复后，持久化标记缺失或异值均报 `E_REVIEW_RECORD_STALE /host-state`，消息为 `cumulative digest does not match baseline marker`。该守卫先于工作树扫描及 `ca-*` 写入，测试同时核对 baseline 原始字节。
- `src/codist/supervisor_bundle.py:263` · `BundleProducer._snapshot` 核验 `ca-*` 身份后直接比较授权摘要与内存标记，缺失或异值均报 `E_REVIEW_RECORD_STALE /host-state`。

## 回归结果

修复前运行 21 项，4 个预期子用例失败。未标记 baseline 签发与未标记实例采纳均未抛错，`None` 和 `"invalid"` 均在 `/artifact` 才报错。修复后同一 bundle 套件 21 项及 state 套件 7 项全通过。

- `tests/test_supervisor_bundle.py:1029`、`:1319` 覆盖非法摘要、未标记或异值的已验签 baseline，以及面对合法 `ca-*` 的未标记或异值内存实例。测试辅助函数要求显式指定 `marked`，普通派工和累计派工用独立 fixture 或独立身份。
- `tests/test_supervisor_bundle.py:1085` 保留直接签发正例、同参字节幂等、异体冲突与跨身份拒绝。`:1339` 验证删除 `ca-*` 后，真实 delta 在热实例与恢复实例均触发标记守卫，无 admission 或 round claim，评审调用 0 次，原累计 bundle/diff 字节相同。
- `tests/test_supervisor_bundle.py:1060` 验证普通派工零改动仍报 `/changed`，真实 delta 发布后评审调用 1 次。`:845` 的正式 `cs-* → wrap_execute → ca-*`、Windows 独立进程锁探针、冷重放评审累计 1 次及 round 2/3 限制通过。请求首绑、未知结果禁重跑及门禁和快照漂移用例通过。

## 命令与证据

使用指定解释器、`-X utf8` 和 `PYTHONPATH=src`。前置检查 `-m codist.next`、`-m codist.next --json` 和 `-m codist.rules check` 均退出 0。证据文件保留合并后的原始 stdout/stderr。

| 命令 | 退出码 | 原始输出 | 输出 SHA-256 |
|---|---:|---|---|
| `-m unittest tests.test_supervisor_bundle -v`（修复前） | 1 | [45-r3-red.out](run/45-r3-red.out) | `be618f4589b262182542b7090d836c57e1b5d7b0f71172750e4c54f28e0b2447` |
| `-m unittest tests.test_supervisor_bundle -v`（修复后） | 0 | [46-r3-unittest-bundle.out](run/46-r3-unittest-bundle.out) | `af115141ad71ffdc53ee049b46de7af13378b14a4a62a2e2fbab86bcf49bac27` |
| `-m unittest tests.test_supervisor_bundle_state -v` | 0 | [47-r3-unittest-bundle-state.out](run/47-r3-unittest-bundle-state.out) | `c7b2aea22ce41a747b3e4f9ed8aa4f6abb141316838629a268edac68196aa32f` |
| `-c` 按 UTF-8 `splitlines()` 计数 | 0 | [48-r3-line-count.out](run/48-r3-line-count.out) | `e94367f4071fc1fa9b5082013c76c600d799efba08b21409867f296798e1a59d` |
| `-m codist.arch check arch/ARCH-0001.md` | 0 | [49-r3-arch-check.out](run/49-r3-arch-check.out) | `418786ed6e09fb9dae8e4e7a803af177d2805a2a82dd57a673592291dc553503` |
| `code_bundle.verify_bundle`（T02 施工前） | 0 | [50-r3-t02-before.out](run/50-r3-t02-before.out) | `3d537a702f88c44f8bbaa7623f0a97dda3d99743e75413657874c144ab4dd264` |
| `code_bundle.verify_bundle`（T02 施工后） | 0 | [51-r3-t02-after.out](run/51-r3-t02-after.out) | `3d537a702f88c44f8bbaa7623f0a97dda3d99743e75413657874c144ab4dd264` |

`supervisor_bundle.py` 为 400 行（净增 0），`supervisor_bundle_state.py` 为 398 行。ARCH 检查的行数上限为 400，输出含 3 条 planned 模块已落盘告警及 1 条预算未校准告警。

## T02 冻结材料与写入范围

施工前后各执行一次 `code_bundle.verify_bundle('.', 'dispatch/DRW-0059/T02/code-bundle.json')`。两份输出逐字节相同，七项大小和 SHA-256 如下。

| 文件 | 字节数 | 前后相同的 SHA-256 |
|---|---:|---|
| `dispatch/DRW-0059/T02/code-bundle.json` | 1492 | `0e664055a3d9263dff9e9c2ae902f44b0349798701ed25114c0c15e09ca46152` |
| `dispatch/DRW-0059/T02/task.diff` | 110451 | `10eeebe0b10d2bb80f12015edb702f4c104610d6a7b98ca19e7ca1ec3da09432` |
| `src/codist/supervisor.py` | 86249 | `ca2403aae51132016a66e12c708a1b266968354d97cc3853b72dcbcadaa7bbb7` |
| `src/codist/supervisor_authority.py` | 79557 | `cec62cd34d2246bd97f96a7d9f21535ad786e424cb46f7dcc0ab53f32cdc12e2` |
| `src/codist/supervisor_resume.py` | 17144 | `a890aa948a1403d5e022b9c64a7300b9602eb9e3fc72ed2b3578e53145dbf950` |
| `src/codist/supervisor_wake.py` | 42850 | `05ae3f13fbd321593b3161767e13bd56671232f9e200e61420018f17bd98141e` |
| `tests/test_supervisor_resume.py` | 30588 | `53c6d02059ad3835d7171f0bffab26888ff110b87468b76593bf8bfbc73b8f6f` |

仓库写入限于 `src/codist/supervisor_bundle.py` 的三行守卫、`tests/test_supervisor_bundle.py` 及本目录证据。核对 `supervisor_bundle_state.py`、`test_supervisor_bundle_state.py`、`worker.py` 的 SHA-256 与改生产代码前一致。`prd/`、`arch/`、`drawings/`、`ledger/`、`reviews/`、`.codist/` 的路径与内容摘要也相同。正式执行时序和记录 schema 沿用原实现。

仓库 Git 写入、全仓套件、正式督导进程启动、codex/agy 自评审、本仓 `report.md` 创建均为 0 次。离线端到端测试使用仓外临时 fixture。
