STATUS: done

## 实现

- `src/codist/supervisor_bundle.py:97` 保留 Git 索引枚举和 mode 校验。索引路径使用 Git `-z` 输出中的原始分隔符，交给现有路径校验。
- `src/codist/supervisor_bundle.py:104` 保留非 Git 工作树的 `os.walk`、codist 元数据排除和目录错误检查。
- `src/codist/supervisor_bundle.py:117` 合并 Git 已跟踪文件与 `git ls-files --others --exclude-standard -z` 返回的未跟踪文件，排序后逐个调用 `_inspect_file`。Git 工作树扫描绕过 Python 目录遍历。文件数、单文件大小和累计字节预算仍由扫描计数和既有检查执行。
- `tests/test_supervisor_bundle.py:216` 和 `:274` 对真实候选 `src/thing.py` 注入读取元数据失败，验证基线和发布均拒绝，发布失败后清单仍未生成，评审调用为零。
- `tests/test_supervisor_bundle.py:359` 的大仓回归覆盖深层忽略文件、已跟踪的 `dist/tracked.py`、基线中的未跟踪源码，以及新建和修改的未跟踪源码进入 `changed`。测试同时确认扫描未遍历目标工作树。

忽略范围由目标项目的 Git 标准规则决定，包括 `.gitignore`、`.git/info/exclude` 和 Git 配置的全局忽略规则。项目可以使用任意目录名或通配模式。`_is_excluded` 继续处理既有 codist 运行期元数据，缓存与构建目录名只出现在测试夹具中。

## 证据

命令在仓库根执行，设置 `PYTHONPATH=src`。下表中的 `.out` 文件保留同一命令的 stdout 和 stderr 原始输出。

| 命令 | 退出码 | 原始输出 |
|---|---:|---|
| `python -m unittest tests.test_supervisor_bundle -v`（红测，修改生产代码前） | 1 | [`run/00-unittest-bundle-red.out`](run/00-unittest-bundle-red.out) |
| `python -m unittest tests.test_supervisor_bundle -v`（首轮验证） | 1 | [`run/00b-unittest-bundle-first.out`](run/00b-unittest-bundle-first.out) |
| `python -m unittest tests.test_supervisor_bundle -v` | 0 | [`run/01-unittest-bundle.out`](run/01-unittest-bundle.out) |
| `python -m unittest tests.test_supervisor_bundle_state -v` | 0 | [`run/02-unittest-bundle-state.out`](run/02-unittest-bundle-state.out) |
| `python -c "from pathlib import Path; print(len(Path('src/codist/supervisor_bundle.py').read_text(encoding='utf-8').splitlines()))"` | 0 | [`run/03-line-count.out`](run/03-line-count.out) |
| `git diff --check -- src/codist/supervisor_bundle.py tests/test_supervisor_bundle.py` | 0 | [`run/04-diff-check.out`](run/04-diff-check.out) |

红测在基线中检出了 10 个应忽略的路径。首轮验证通过了忽略路径断言，随后 `os.walk` 监控记录到了 Windows 清理 Git 子进程临时目录的调用。把监控断言限定为目标工作树后，主套件 3 个测试和状态套件 6 个测试均通过。源文件 400 行。测试原始输出保留了 Git 换行符和 Python 临时目录清理提示。

## 施工边界

代码和测试仅改派工指定的两个文件。证据和说明均在 `dispatch/M10/toolfix-b26/`。没碰 `prd/`、`arch/`、`drawings/`、`ledger/`、`reviews/`、`.codist/`，没写 Git。测试所需的 Git 写操作只发生在一次性临时夹具。没跑全仓套件，没起督导进程，没调用 codex/agy 自评审，没创建 `report.md`。
