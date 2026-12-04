STATUS: done

# B32 F-06 孤立签名基线守卫

[supervisor_bundle.py:259](../../../src/codist/supervisor_bundle.py#L259) 是唯一改动的生产代码行。缺 `ca-*` 时，内存标记非空立即拒绝，跳过基线读取。内存无标记时先用 `load_persisted_baseline`，仅在返回 `None` 时用 `BASELINE_SCHEMA` 和 `MAX_BASELINE_BYTES` 直接验签 `bl-*`。对取得的记录先核对 `(task, dispatch_id, run_id)`，再检查累计标记键是否存在。异身份报 `E_REVIEW_RECORD_STALE /host-state` 的 `persisted baseline identity mismatch`，累计标记报同码同路径的 `cumulative baseline marker requires dispatch authorization`。

基线读取沿用只读接口，冷恢复和第 263 行有授权守卫继续以 `mreg-*` 为提交门槛。将第 259 行在内存中还原后，整文件 SHA-256 与施工前的 `244889bd4aec241d839fa12dc883cb1e25344759f9b3d51156c4c73bfd0cb5bb` 一致。生产文件仍为 **400 行**，净增 **0 行**，state 生产文件为 **398 行**。按设计 §10，内存标记、`ca-*` 与 `bl-*` 同时灭失是现有 schema 下与普通派工不可区分的边界。

## 红到绿

- 修复前先跑完整 bundle 模块。25 项测试中 11 个孤立基线子例均因 `BundleError not raised` 失败。修复后 bundle 25 项、state 7 项全部通过。
- 孤立 `bl-*` 的拒绝矩阵覆盖同值、异值、`null` 和非法串，覆盖同仓异身份的无标记与有标记顶替，也覆盖截断、缺 MAC、伪 MAC、异 schema 和缺 `host.key`。回归断言扫描 0 次、无 admission、无 round claim、评审 0 次，原累计包与 diff 字节相同。缺 key 子例额外直接调用快照守卫，验证基线读取本身会拒绝并且不会重建 key。 [回归矩阵](../../../tests/test_supervisor_bundle.py#L1445)
- 合法 `ca-*`、同值内存标记与同值 `bl-*` 均在场时，缺 `mreg-*` 仍在扫描前拒绝。未注册、注册无基线、正常注册、仅丢 `mreg-*` 留普通 `bl-*` 四种普通派工均在零改动时返回 `/changed`，随后发布真实 delta 并评审恰好 1 次。 [有授权子例](../../../tests/test_supervisor_bundle.py#L1366) [普通派工对照](../../../tests/test_supervisor_bundle.py#L1073)
- 保留并通过既有 22+7 项回归，覆盖正式累计端到端、Windows 锁探针 `winerr=32`、冷重放、round 2/3、跨身份、请求首绑、未知结果、门禁与快照隔离。

## 命令和原始证据

下表命令使用 `E:\python\python.exe -X utf8`，环境为 `PYTHONPATH=src` 和 `PYTHONDONTWRITEBYTECODE=1`。前置 `-m codist.next`、`-m codist.rules check` 和只读 `git diff --check` 均退出 0。

| 命令 | 退出码 | 原始输出 | 输出 SHA-256 |
|---|---:|---|---|
| `-m unittest tests.test_supervisor_bundle -v`，修复前 | 1 | [69-r5-red.out](run/69-r5-red.out) | `8f7210ebbad03cc82097e09c8d00f948affb101890db131d63eaa1887605dbad` |
| `-m unittest tests.test_supervisor_bundle -v`，修复后 | 0 | [70-r5-unittest-bundle.out](run/70-r5-unittest-bundle.out) | `3916c27c36fb9855bcab8a93ba0b4068f124e1fd2397b5b1f10a8813014d99da` |
| `-m unittest tests.test_supervisor_bundle_state -v` | 0 | [71-r5-unittest-bundle-state.out](run/71-r5-unittest-bundle-state.out) | `d3285727217d1155ff2b1f4fa55c27e52596b5238b045077512844ccad1dc387` |
| `-c` 读取两个生产文件并按 UTF-8 `splitlines()` 计数 | 0 | [72-r5-line-count.out](run/72-r5-line-count.out) | `e94367f4071fc1fa9b5082013c76c600d799efba08b21409867f296798e1a59d` |
| `-m codist.arch check arch/ARCH-0001.md` | 0 | [73-r5-arch-check.out](run/73-r5-arch-check.out) | `418786ed6e09fb9dae8e4e7a803af177d2805a2a82dd57a673592291dc553503` |
| `code_bundle.verify_bundle`，T02 施工前 | 0 | [74-r5-t02-before.out](run/74-r5-t02-before.out) | `3d537a702f88c44f8bbaa7623f0a97dda3d99743e75413657874c144ab4dd264` |
| `code_bundle.verify_bundle`，T02 施工后 | 0 | [75-r5-t02-after.out](run/75-r5-t02-after.out) | `3d537a702f88c44f8bbaa7623f0a97dda3d99743e75413657874c144ab4dd264` |

ARCH 检查保留 3 条 planned 模块已落盘告警和 1 条预算未校准告警。单测输出保留临时目录清理和临时 Git 夹具换行告警。

## 冻结材料和写入范围

施工前后各执行一次 `code_bundle.verify_bundle('.', 'dispatch/DRW-0059/T02/code-bundle.json')`。两份验包输出逐字节一致，记录了五个冻结文件、累计 `code-bundle.json` 和 `task.diff` 的长度与 SHA-256。 [施工前](run/74-r5-t02-before.out) [施工后](run/75-r5-t02-after.out)

本轮写入限于 `src/codist/supervisor_bundle.py`、`tests/test_supervisor_bundle.py` 及本派工目录的原始输出和说明。state 两文件与 `worker.py` 的 SHA-256 前后一致，`supervisor_wake.py` 由 T02 验包同时核验。`prd/`、`arch/`、`drawings/`、`ledger/`、`reviews/`、`.codist/` 的路径和内容摘要一致。

本工作区 Git 零写入。全仓套件、督导进程、codex/agy 自评审和 `report.md` 创建均为 0 次。测试使用仓外临时目录中的离线夹具。
