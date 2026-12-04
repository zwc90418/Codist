STATUS: done

## 修复

- **F-01 派工身份绑定。** `src/codist/supervisor_bundle.py:172` 要求显式传入 `dispatch_id` 和 `run_id`。签署通过 `:260` 的恢复路径读取已认证的派工 `bl-*`，核对身份，解析基线文件及 gates，并由基线文件重算摘要。新版 `ca-*` 的文件键和签名载荷均绑定 `(task, bundle_sha256, dispatch_id, run_id)`。`:266` 只按当前 producer 的身份查找授权，验证签名、身份、基线、工作树、权威 declared 和活动 drawing pin，然后重新严格验包。缺少本派工授权时，普通零改动请求仍返回原 `/changed` 错误。授权在签署时已经确定归属，采纳过程没有独立的消费记录需要落盘。A 的记录丢失时 B 没有授权，记录留存或被复制时签名身份仍是 A。B 必须显式签署自己的授权。
- **F-02 首次准入前绑定门禁输入。** `src/codist/supervisor_bundle.py:178` 用已签基线中的 gates 和当前门禁输入计算 `gate_inputs_digest`。`:274`–`:278` 在取得首次 admission 前重算并与签名摘要比对。`:289`–`:292` 在只读快照中及门禁执行后复核同一个 material key，覆盖配置字节和相关账本事实。配置或门禁命令变化时，即使门禁仍返回 0，摘要不符也会拒绝。
- **F-03 快照导入隔离。** `src/codist/supervisor_bundle.py:212`–`:218` 清除子进程继承的 `PYTHONPATH`、`PYTHONHOME` 和 `PYTHONUSERBASE`，将 `PYTHONPATH` 设为快照的 `src/`，无 `src/` 时使用快照根。真实门禁继续在只读快照中执行，输出落在快照外的临时目录。`tests/test_supervisor_bundle.py:792` 使用宿主绝对 `PYTHONPATH` 上的同名模块，在两种目录布局下断言实际 `__file__` 来自快照。

端到端用例核对同派工冷重放的 bundle 字节、真实桥回执和 worker receipt，评审调用累计 1 次。反例覆盖无授权、单独更换 dispatch 或 run、复制签名、删除 A 授权后 B 尝试采纳、授权缺失或篡改、各项绑定漂移，以及首次准入前门禁输入变化。B 在获签前评审调用为 0，独立签署后可采纳。未知轮次结果继续拒绝重调。用例入口见 `tests/test_supervisor_bundle.py:844`、`:942`、`:1031`、`:1047`、`:1082` 和 `:1105`。

## 命令与原始输出

以下指定命令均以 `PYTHONPATH=src` 执行。

| 命令 | 退出码与结果 | 原始输出 |
|---|---|---|
| `python -m unittest tests.test_supervisor_bundle -v` | 首次 1，原样重跑 0，15 项通过 | [首次输出](run/20-r1-unittest-bundle-attempt1.out) · [重跑输出](run/20-r1-unittest-bundle.out) |
| `python -m unittest tests.test_supervisor_bundle_state -v` | 0，6 项通过 | [state 输出](run/21-r1-unittest-bundle-state.out) |
| `python -c "from pathlib import Path; print(len(Path('src/codist/supervisor_bundle.py').read_text(encoding='utf-8').splitlines()))"` | 0，400 行 | [行数输出](run/22-r1-line-count.out) |
| `python -m codist.arch check arch/ARCH-0001.md` | 0，保留 planned 和预算校准告警 | [ARCH 输出](run/23-r1-arch-check.out) |

首次 bundle 套件在已有并发重放用例中遇到 Windows `host.key` 独占锁冲突（`winerr=32`），原样重跑通过。旧测试输出也记录了同一用例的 Windows `host.key` 读取冲突。两组套件的临时目录 `ResourceWarning` 保留在原始输出中。[旧测试输出](run/00-draft-unittest-bundle.out)

修复前红测均退出 1。授权红测仅在进程内为旧 API 适配新增参数，实际命中缺基线仍可签署及两种首次准入漂移仍被采纳。模块红测命中门禁退出 0 却执行了宿主同名模块。[授权红测](run/18-r1-red-authorization.out) · [快照导入红测](run/19-r1-red-snapshot-import.out)

| 输出文件 | SHA-256 |
|---|---|
| `18-r1-red-authorization.out` | `397a90bb75f92ece70959e0fb75d1919c348e6a0e76865586487813fad6b99c9` |
| `19-r1-red-snapshot-import.out` | `215b3849412aedd484f6a5d8a016163ee045db9f7fa6c3350c7221de0ef91863` |
| `20-r1-unittest-bundle-attempt1.out` | `2e0ccb6f95aac3ffb3b3d22f92a1e6d3ad757f15cf61386825db21c508ccf05c` |
| `20-r1-unittest-bundle.out` | `69926fd6e5f7b9e6c0ca3222733bc6a419718f071a3abba4a3d55f9daa660301` |
| `21-r1-unittest-bundle-state.out` | `8792db2f91cdd01e26fb6907c6f9013009805ec1e3c59500421b9174a6a88338` |
| `22-r1-line-count.out` | `51d3b054aee5b9fd2b8e3f8cbcce6df1abc2a74f0f2c6b261ab4d6db6f69a47c` |
| `23-r1-arch-check.out` | `418786ed6e09fb9dae8e4e7a803af177d2805a2a82dd57a673592291dc553503` |

## 范围

源码和测试只改派工指定的两个文件，证据只写本目录。`supervisor_bundle.py` 已到 400 行上限，P3 保留原实现。未写 `prd/`、`arch/`、`drawings/`、`ledger/`、`reviews/` 或 `.codist/`，未写仓库 Git。未跑全仓套件、启动督导进程、调用 Codex 或 AGY 自评审，也未创建 `report.md`。
