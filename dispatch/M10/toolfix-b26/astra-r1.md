FAIL

**P0：无。**

**P1：三项阻塞。**

1. **Git 枚举遇到不可读目录时会接受不完整的清单。** 我在当前工作树只读执行 `git ls-files --others --exclude-standard -z`，Git 报告 `tmpt_tesp6_/` 无权读取，退出码仍为 `0`。`_git` 将 stderr 写入临时文件，成功返回时只取 stdout。该目录中的未跟踪文件因此没有机会进入 `_inspect_file`。最小修法是在未跟踪枚举时排除 codist 元数据，对剩余范围的遍历告警拒绝本次扫描。回归应覆盖“退出码为 0 且有读取告警”，并断言不发布清单、评审调用为零。[supervisor_bundle.py:95](F:/codist/src/codist/supervisor_bundle.py:95) · [supervisor_bundle.py:119](F:/codist/src/codist/supervisor_bundle.py:119)
2. **Git 模式仍硬编码排除 `__pycache__`，会漏掉 tracked 文件。** 只要索引中存在 `src/__pycache__/keep.py`，`_git_tracked` 就会在记录路径前将其过滤。即使项目没有任何 ignore 规则，同目录的未跟踪源码也会被过滤。最小修法是把 `__pycache__` 排除移到非 Git 回退，Git 路径只额外排除 codist 元数据，并分别断言上述两类文件进入 baseline。[supervisor_bundle.py:41](F:/codist/src/codist/supervisor_bundle.py:41) · [supervisor_bundle.py:100](F:/codist/src/codist/supervisor_bundle.py:100) · [supervisor_bundle.py:120](F:/codist/src/codist/supervisor_bundle.py:120)
3. **已枚举的候选在检查时消失，baseline 仍可成功。** 若 Git 返回某个未跟踪文件名，随后该路径的 `lstat` 抛出 `FileNotFoundError`，`_inspect_file` 返回 `(None, 0)`，扫描循环直接跳过。现有回归只注入 `PermissionError`，走的是另一条分支。最小修法是在 Git 扫描层对已枚举但无法取得的候选拒绝本次快照，并覆盖 baseline 捕获时文件消失的情形。其他调用方仍可保留可选文件的缺失语义。[supervisor_bundle.py:47](F:/codist/src/codist/supervisor_bundle.py:47) · [supervisor_bundle.py:124](F:/codist/src/codist/supervisor_bundle.py:124) · [test_supervisor_bundle.py:221](F:/codist/tests/test_supervisor_bundle.py:221)

**P2：一项。**

1. **文件数上限在构造和排序完整候选集之后才生效。** 例如，Git 输出 200,001 个短文件名时，stdout 可以远低于 32 MiB。实现会先拆分全部名字、构造集合并排序，随后检查前 200,000 个文件，到第 200,001 个才拒绝。最小修法是逐条解析 NUL 分隔记录，在加入第 `MAX_SCAN_FILES + 1` 个不同候选时立即拒绝，只对限额内的集合排序。可用小限额回归断言超限时尚未调用 `_inspect_file`。[supervisor_bundle.py:119](F:/codist/src/codist/supervisor_bundle.py:119) · [supervisor_bundle.py:122](F:/codist/src/codist/supervisor_bundle.py:122)

**P3：无。**

| 判据 | 其余核对结果 |
|---|---|
| 1. Git 枚举 | 无其他问题。baseline 和发布复查共用 Git 枚举分支。另一个 `os.walk` 只复制 `ledger/`，不遍历整个工作树。 |
| 2–3. tracked、未跟踪源码和项目 ignore | 除 P1 第 2 项外无问题。回归覆盖命中 `dist/` 的 tracked 文件、已有及新增的未跟踪源码、项目 `.gitignore` 和 `.git/info/exclude`。 |
| 4. 非 Git 回退与元数据 | 无。回退保留目录剪枝、目录链接检查和 `onerror` 拒绝，codist 元数据仍从清单排除。 |
| 5. fail-closed | 除 P1 第 1、3 项外，未发现链接、非法 Git mode、单文件或累计字节上限被放宽。 |
| 6. 测试强度 | 未删除测试方法。新用例保留错误码、未发布、零评审调用断言，并检查出错路径；原有“枚举阶段无法读目录”的覆盖已丢失，见 P1 第 1 项。 |
| 7. 行数与范围 | 源文件实数 **400 行**，产品代码和测试差异仅涉及合同列出的两个文件。工作树另有 `dispatch/M10/status.md` 派工记录，符合设计第 53 行的登记要求。只读 `git diff --check` 通过。 |
| 8. 性能 | 除 P2 外无其他发现。候选枚举使用两次批量 Git 调用，每次沿用 15 秒超时和 32 MiB stdout 限制。 |

已有证据记录 bundle 套件 3 项、state 套件 6 项均为 `OK`。本次评审未运行测试套件，未写 Git。当前文件系统只读，指定的报告文件仍为 0 字节，本回复为完整评审正文。