# Worker denylist 紧急修复回执

结论：顶层 `run/` 的扫描错误已隔离，离线用例和 worker 合同套件通过；本沙箱实仓验收未通过。修复前后逐条核对均为 283 个保护对象，零增删；164 条扫描错误降至 6 条，剩余均为 `dispatch/` 下的 `WinError 5`，不能按 `282 / {}` 签收。

## 变更与断言

- `src/codist/worker.py:37`：只过滤路径位于 `root/run` 的扫描 `OSError`；`src/codist/worker.py:46` 的目录探测也按同一边界处理。路径采集、函数签名和调用方不变。
- `tests/test_m10_preflight.py:28`：模拟运行时扫描拒绝访问、目录消失与链接探测错误；断言 `errors == {}`，保护清单与正常扫描完全一致，且仍包含 `run/registry.json`。
- `tests/test_m10_preflight.py:43`：分别注入 `ledger/`、`dispatch/` 内嵌的 `run/`、顶层 `run-other/` 的拒绝访问；断言错误字典保留准确的路径和错误文案。

## 证据与退出码

下列日志均在 `dispatch/DRW-0048/T01/run/`。本沙箱 `py` 启动器找不到已安装的解释器；三条原命令均实跑并记录，再用本机 CPython 3.12.9 直调同一组参数。

| 命令 | 原退出码 / 直调 | 证据 |
| --- | --- | --- |
| `py -X utf8 -m unittest tests.test_m10_preflight -v` | 112 / 0；2 条通过 | `run-fix1-preflight.out` |
| `py -X utf8 -m unittest tests.test_worker_contract -v` | 112 / 0；运行 182 条，1 条跳过 | `run-fix1-worker-contract.out` |
| `py -X utf8 -c …`（实仓 `_protected`） | 112 / 0；打印 283 和 6 条错误 | `run-fix1-protected.out` |
| `git status --porcelain -- src/codist/worker.py tests/test_m10_preflight.py` | 0；标准输出只列目标两路径 | `run-fix1-status.out` |

`run-fix1-baseline.out`：实仓断言保护清单非空、与修复前完整相等、非运行时错误原样保留，均通过；最后断言 `282 / {}` 失败，退出码 1。六处路径详见该日志；由有权限的操作员确认其 ACL，再用实际督导身份复跑验收。

## Fail-closed 边界

只豁免顶层 `run/` 的扫描 `OSError`，不按任意层级的目录名匹配。`ledger/`、`reviews/`、`dispatch/`、`drawings/`、`arch/`、`prd/` 等其他路径仍原样记录错误，由原调用方拒派；显式链接违规与保护对象指纹校验不变。未改 ACL、图纸、账本、评审、PRD、ARCH、计划或队列，未写 Git，未写 `report.md`。
