# C6-r2 收据

STATUS: done

r1 的两条 P1 已修复。真仓无新阻塞项，不需要写 blocked.md 或补基线。真仓 arch check 退出 0，0 阻塞，W_ARCH_LAYER_IMPORT_STALE=0；其余 6 条为原有告警，见 run/02-arch-check.out。指定的 7 个测试模块共 51 项全过，退出 0，见 run/04-target-tests.out。

## 六格实测

| 临时根场景 | 退出码 | 实测结果 |
|---|---:|---|
| from .pkg import store | 2 | E_ARCH_LAYER_IMPORT，arch_schema → pkg.store |
| import codist.pkg.store | 2 | E_ARCH_LAYER_IMPORT，arch_schema → pkg.store |
| pkg/__init__.py 经 from .. import ledger_store 重导出 | 2 | E_ARCH_LAYER_IMPORT，pkg → ledger_store，定位初始化文件第 1 行 |
| a/same.py 与 b/same.py 各自归层 | 2 | 扫描保留两条独立的边；仅 a.same → sibling 越层，b.same → sibling 同层放行 |
| pkg/store.py 与 pkg/store/__init__.py 并存 | 2 | E_ARCH_LAYER_IMPORT_INPUT，路径 pkg.store，列出两个候选 |
| 未归层端点；同根有不参与边的未归层文件 | 2 | 仅报告 pkg.incoming（目标）和 pkg.outgoing（来源），均为 E_ARCH_LAYER_IMPORT_INPUT，带导入源码行 |

原五格退出码依次为 0 / 2 / 2 / 0 / 0；最后一格仅有陈旧例外告警。六格及原五格的完整输出在 run/03-negatives.out。定向测试还覆盖了跨相对层级导入到包初始化文件、根初始化文件参与边、星号导入、顶层文件/包冲突以及模块 ID 冲突。

## 基线与范围

- run/01-inventory.out 由新扫描器重生成，49 条越层边逐条等于原基线；原盘点的顺序、导入位置、目标层及允许层不变，盘点文件也逐字节不变。
- arch/layers-allowlist.json 字节未变（SHA-256：587d192019f73809dce3e2394db0f100cb8d5a871cd9c2f08182a1c332fa0d05）。arch/ARCH-0001.md 字节未变，且与 rev20 注册快照逐字节相同（SHA-256：2588a2e276753414b0a9a1ecb21975176d901ff9b239b60ca78ff28ab330ad9d）。
- 本轮只修源码导入门。原 ARCH 文件集完整性门仍按顶层文件核验 existing；临时根用 target_state 中的 planned 声明给嵌套测试模块归层，不跳过或替换完整性门。该门的递归 existing 语义和 rev21 正文更新不在本轮授权范围内。
- 未注册、签字、重建、运行全量套件或发起 Codex 复审。

从仓库根设置 PYTHONPATH 含当前目录与 src，使用同一 Python 3.12+ 解释器运行 dispatch/C6/verify-r2.py，可复跑并生成四份收据。
