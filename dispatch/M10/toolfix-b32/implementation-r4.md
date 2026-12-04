STATUS: done

# B32 F-06 双向累计授权守卫

- `src/codist/supervisor_bundle.py:259` · 缺少 `ca-*` 时，内存标记非空或同身份验签基线含 `cumulative_bundle_sha256` 键，即抛 `E_REVIEW_RECORD_STALE /host-state`，消息为 `cumulative baseline marker requires dispatch authorization`。键存在即拒绝，涵盖 `null`。普通派工的无标记基线和 `doc is None` 路径仍可提取 delta。
- `src/codist/supervisor_bundle.py:263` · 合法 `ca-*` 依次通过 `/root`、`/round`、`/identity` 后，授权摘要须与内存和验签基线标记同时一致。基线缺失、无标记或异值时报 `E_REVIEW_RECORD_STALE /host-state`，消息为 `cumulative authorization does not match baseline marker`。基线异身份沿用验签读取层的 `persisted baseline identity mismatch`。

两处守卫均先于扫描、快照物化、门禁、`adm-*` 写入、发布、round claim 和评审调用。将这两行在内存中还原后，生产文件 SHA-256 与施工前一致。`supervisor_bundle.py` 为 400 行，净增 0 行。`supervisor_bundle_state.py` 为 398 行。

## 回归结果

先改测试并运行 bundle 套件，确认 22 项中只有 7 个新增子用例失败，均为 `BundleError not raised`。替换两行守卫后，bundle 22 项、state 7 项全部通过。

- `tests/test_supervisor_bundle.py:1379` · 删除 `ca-*` 并写入真实 delta，保留带标记热实例与 `recover` 实例回归，新增同身份未标记热实例。其持久化标记同值、异值、`null` 三种状态均在扫描前拒绝。
- `tests/test_supervisor_bundle.py:1352` · 合法 `ca-*` 与同值内存标记在场，签名基线无标记、异值、被删除、异身份四种状态均在扫描前拒绝。两侧共用 `:1029` 的断言，逐案检查扫描 0 次、零 `adm-*`、零 round claim、评审 0 次、原累计 bundle 与 diff 字节相同。
- 普通派工的零改动 `/changed`、真实 delta 正常发布和无持久化基线路径全绿。正式 `cs-* → wrap_execute → ca-*`、Windows 独立进程锁探针 `winerr=32`、冷重放累计评审 1 次、round 2/3、跨身份、请求首绑、未知结果、门禁和快照隔离回归均通过。普通与累计派工通过显式 `marked` 和独立夹具构造。

## 命令与原始证据

使用指定解释器和 `-X utf8`，设置 `PYTHONPATH=src`、`PYTHONDONTWRITEBYTECODE=1`。前置 `-m codist.next` 与 `-m codist.rules check` 均退出 0。原始输出合并 stdout 与 stderr。

| 命令 | 退出码 | 输出 | 输出 SHA-256 |
|---|---:|---|---|
| `-m unittest tests.test_supervisor_bundle -v`（修复前） | 1 | [57-r4-red.out](run/57-r4-red.out) | `f16fb3abfd0a33ce360f9c20b9fb101edce16019235f58046cec95ebb4ab5f2c` |
| `-m unittest tests.test_supervisor_bundle -v`（修复后） | 0 | [58-r4-unittest-bundle.out](run/58-r4-unittest-bundle.out) | `e859e663242d927c2f1ef6a1fb66ef69d8311fa14db20864746084d3c01d1779` |
| `-m unittest tests.test_supervisor_bundle_state -v` | 0 | [59-r4-unittest-bundle-state.out](run/59-r4-unittest-bundle-state.out) | `dc03c0a926341d2dbb69e88532f732e67343d89fb79cc58538a81a0c68054c78` |
| `-c` 读取两个生产文件并按 UTF-8 `splitlines()` 计数 | 0 | [60-r4-line-count.out](run/60-r4-line-count.out) | `e94367f4071fc1fa9b5082013c76c600d799efba08b21409867f296798e1a59d` |
| `-m codist.arch check arch/ARCH-0001.md` | 0 | [61-r4-arch-check.out](run/61-r4-arch-check.out) | `418786ed6e09fb9dae8e4e7a803af177d2805a2a82dd57a673592291dc553503` |
| `code_bundle.verify_bundle`（T02 施工前） | 0 | [62-r4-t02-before.out](run/62-r4-t02-before.out) | `3d537a702f88c44f8bbaa7623f0a97dda3d99743e75413657874c144ab4dd264` |
| `code_bundle.verify_bundle`（T02 施工后） | 0 | [63-r4-t02-after.out](run/63-r4-t02-after.out) | `3d537a702f88c44f8bbaa7623f0a97dda3d99743e75413657874c144ab4dd264` |

ARCH 检查的行数上限为 400，保留 3 条 planned 模块已落盘告警及 1 条预算未校准告警。单测原始输出保留临时目录清理警告和临时 Git 夹具换行警告。

## T02 冻结材料与写入范围

施工前后各运行一次 `code_bundle.verify_bundle('.', 'dispatch/DRW-0059/T02/code-bundle.json')`。前后输出逐字节相同，七项大小和 SHA-256 均与磁盘实读一致。

| 文件 | 字节数 | 前后相同的 SHA-256 |
|---|---:|---|
| `dispatch/DRW-0059/T02/code-bundle.json` | 1492 | `0e664055a3d9263dff9e9c2ae902f44b0349798701ed25114c0c15e09ca46152` |
| `dispatch/DRW-0059/T02/task.diff` | 110451 | `10eeebe0b10d2bb80f12015edb702f4c104610d6a7b98ca19e7ca1ec3da09432` |
| `src/codist/supervisor.py` | 86249 | `ca2403aae51132016a66e12c708a1b266968354d97cc3853b72dcbcadaa7bbb7` |
| `src/codist/supervisor_authority.py` | 79557 | `cec62cd34d2246bd97f96a7d9f21535ad786e424cb46f7dcc0ab53f32cdc12e2` |
| `src/codist/supervisor_resume.py` | 17144 | `a890aa948a1403d5e022b9c64a7300b9602eb9e3fc72ed2b3578e53145dbf950` |
| `src/codist/supervisor_wake.py` | 42850 | `05ae3f13fbd321593b3161767e13bd56671232f9e200e61420018f17bd98141e` |
| `tests/test_supervisor_resume.py` | 30588 | `53c6d02059ad3835d7171f0bffab26888ff110b87468b76593bf8bfbc73b8f6f` |

写入限于 `src/codist/supervisor_bundle.py`、`tests/test_supervisor_bundle.py` 和本目录证据及说明。state 实现与测试、`worker.py`、`supervisor_wake.py` 的 SHA-256 前后一致。`prd/`、`arch/`、`drawings/`、`ledger/`、`reviews/`、`.codist/` 均无本轮写入。正式执行时序和记录 schema 沿用原实现。

本工作区 Git 写入、全仓套件、正式督导进程启动、codex/agy 自评审、`report.md` 创建均为 0 次。离线端到端与 Git 夹具位于仓外临时目录。
