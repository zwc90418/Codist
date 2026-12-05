STATUS: done

# B26 R2 实现回执

| 评审项 | 实现 | 回归 |
| --- | --- | --- |
| P1-1 | `src/codist/supervisor_bundle.py:93`、`src/codist/supervisor_bundle.py:99`。未跟踪枚举退出 `0` 且 stderr 非空即在 `/worktree` 拒绝，摘要只包含 stderr 字节数和固定说明。 | `test_git_scan_rejects_successful_untracked_diagnostics`（`tests/test_supervisor_bundle.py:195`）验证索引命令的成功告警可通过，未跟踪枚举的成功告警使 baseline 和发布失败，且无清单、无 diff、零评审调用。 |
| P1-2 | `src/codist/supervisor_bundle.py:39`、`src/codist/supervisor_bundle.py:101`、`src/codist/supervisor_bundle.py:164`。Git 枚举和变更提取保留 `__pycache__` 内符合项目 Git 规则的路径。非 Git 扫描仍排除该目录。 | `test_git_scan_includes_tracked_and_untracked_pycache_paths`（`tests/test_supervisor_bundle.py:247`）验证 tracked `keep.py` 和无 ignore 规则时的 untracked `new.py` 均进入 baseline，两者修改后均进入变更清单。 |
| P1-3 | `src/codist/supervisor_bundle.py:123`。Git 候选检查无结果时在 `/artifact` 拒绝当前快照。 | `test_git_baseline_rejects_disappearing_candidate`（`tests/test_supervisor_bundle.py:267`）在 Git 枚举后、`lstat` 前删除未跟踪候选，验证 `E_FIELD_OUT_OF_RANGE`，捕获未返回 baseline。 |
| P2 | `src/codist/supervisor_bundle.py:99`、`src/codist/supervisor_bundle.py:105`、`src/codist/supervisor_bundle.py:120`。逐条解析 NUL 记录并限制去重后的候选数，通过限额后再排序。 | `test_git_scan_enforces_candidate_limit_before_inspection`（`tests/test_supervisor_bundle.py:288`）覆盖 tracked 单独超限及加入 untracked 后超限，两种情况下 `_inspect_file` 调用数均为 `0`。 |

四条回归的通过证据均在 `dispatch/M10/toolfix-b26/run/20-unittest-bundle-r2.out`，退出码 `0`。

## 命令证据

Python 命令使用 `PYTHONPATH=src`。输出路径相对于本回执。

| 检查 | 退出码 | 输出和结果 |
| --- | ---: | --- |
| 修复前仅运行四条新回归 | `1` | [19-unittest-bundle-r2-red.out](run/19-unittest-bundle-r2-red.out)，四项问题均命中回归断言，共六个失败。 |
| `python -m unittest tests.test_supervisor_bundle -v` | `0` | [20-unittest-bundle-r2.out](run/20-unittest-bundle-r2.out)，7 项通过。 |
| `python -m unittest tests.test_supervisor_bundle_state -v` | `0` | [21-unittest-bundle-state-r2.out](run/21-unittest-bundle-state-r2.out)，6 项通过。 |
| `Path.read_text(...).splitlines()` 统计源文件 | `0` | [22-line-count-r2.out](run/22-line-count-r2.out)，400 行。 |
| `git diff --check -- src/codist/supervisor_bundle.py tests/test_supervisor_bundle.py` | `0` | [23-diff-check-r2.out](run/23-diff-check-r2.out)，输出为空。 |

```text
bd460d730b15dc3cb7e34c196e2368ca8c4e21eddbff13a759c8278a8c94cb7d  run/19-unittest-bundle-r2-red.out
293195011e41c81bf0da271fcb0f5e37ce24c42e61d4fed5d6e6360369841e60  run/20-unittest-bundle-r2.out
0c0d202abf166689bf6ab1890bfb393267eace3469a7f75aebdbc166793cbeab  run/21-unittest-bundle-state-r2.out
51d3b054aee5b9fd2b8e3f8cbcce6df1abc2a74f0f2c6b261ab4d6db6f69a47c  run/22-line-count-r2.out
e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  run/23-diff-check-r2.out
```

非 Git 回退在递归前剪掉排除目录，遍历遇到错误时直接拒绝。为满足行数上限，将发布锁查找移入唯一调用处，并直接定义 `ensure_host_review_hook`。测试输出保留了临时目录清理和 Git 换行告警，两套测试退出码均为 `0`。

本轮工作区写入限于指定的实现、测试及 B26 证据目录。仓库 Git 操作用于读取差异和状态。
