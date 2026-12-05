STATUS: done

# B26 P2 实现回执

- `src/codist/supervisor_bundle.py:98` 在仓库根运行未跟踪枚举时传入 `-- .`，再逐一排除 `EXCLUDED_TOP_DIRS` 中的目录。有任务时追加 `:(exclude)dispatch/<task>/review-runs`。索引枚举使用 `git ls-files -z -s`。
- `src/codist/supervisor_bundle.py:93` 对未跟踪枚举的 stderr 继续在 `/worktree` 拒绝，`src/codist/supervisor_bundle.py:101` 对 Git 返回的路径继续执行 `_is_excluded`。
- `test_git_scan_excludes_metadata_before_untracked_enumeration`（`tests/test_supervisor_bundle.py:195`）检查有任务和无任务的完整 argv，验证已索引的根元数据被运行时过滤、嵌套的 `src/ledger` 仍可纳入 baseline。
- `test_git_scan_rejects_successful_untracked_diagnostics`（`tests/test_supervisor_bundle.py:222`）通过。范围内未跟踪目录的诊断使 baseline 和发布失败，索引枚举的同类诊断可通过。

## 命令证据

Python 检查使用 `PYTHONPATH=src`。路径相对于本回执。

| 检查 | 退出码 | 输出和结果 |
| --- | ---: | --- |
| 修复前单跑新增回归 | `1` | [29-unittest-bundle-p2-red.out](run/29-unittest-bundle-p2-red.out)，两个子用例均因未跟踪 argv 缺少 pathspec 而失败。 |
| `python -m unittest tests.test_supervisor_bundle -v` | `0` | [30-unittest-bundle-p2.out](run/30-unittest-bundle-p2.out)，8 项通过。 |
| `python -m unittest tests.test_supervisor_bundle_state -v` | `0` | [31-unittest-bundle-state-p2.out](run/31-unittest-bundle-state-p2.out)，6 项通过。 |
| `Path.read_text(...).splitlines()` 统计源文件 | `0` | [32-line-count-p2.out](run/32-line-count-p2.out)，400 行。 |
| `git diff --check -- src/codist/supervisor_bundle.py tests/test_supervisor_bundle.py` | `0` | [33-diff-check-p2.out](run/33-diff-check-p2.out)，输出为空。 |
| 在真实仓库为 `DRW-0059/T01` 执行 `capture_baseline` | `0` | [34-real-baseline-p2.out](run/34-real-baseline-p2.out)，Git 模式，13,282 个文件，3.704 秒，`.tmp` 条目为 0，未跟踪枚举 stderr 为 0 字节。 |

```text
5eb73664b5d9a6a0c73376296b18113b2d4deec94a2f98d0b7b14de1218977ce  run/29-unittest-bundle-p2-red.out
204e6cc5b3f6afe087e11a9fcf500c9ab49c7f6500aec7a1a60219ff9edb218f  run/30-unittest-bundle-p2.out
81067240a909ff40e712418b747d209016e4bdcde368777e8586a799f00217c2  run/31-unittest-bundle-state-p2.out
51d3b054aee5b9fd2b8e3f8cbcce6df1abc2a74f0f2c6b261ab4d6db6f69a47c  run/32-line-count-p2.out
e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  run/33-diff-check-p2.out
d5652c77f85687ad368a521591b3effda1fd1a600208543dadac7c71cbccd7a8  run/34-real-baseline-p2.out
```
