PASS

R1 的三条 P1 和一条 P2 均可关闭。R2 新增一项 P2，建议记为收口债。

**P0：无。**

**P1：无。**

**P2：未跟踪枚举会因受审范围外的目录不可读而拒绝 baseline。** `_git_candidates` 先运行全工作树的 `git ls-files --others --exclude-standard`。只要有 stderr，第 93 行就拒绝返回，第 101 行的元数据过滤没有机会执行。因此，在项目未自行忽略 `ledger/` 的情况下，其中一个不可读的运行期子目录就足以阻断 baseline。只读对照中，Git 遇到当前工作树的一个不可读目录时退出 `0`、产生 68 字节 stderr。为该目录增加根锚定排除规则后，stderr 为 0，两次 stdout 均为 439 字节。**最小修法**是在未跟踪枚举时将已排除的元数据目录和当前任务的 `review-runs/` 作为 Git 排除规则传入，保留对其余 stderr 的拒绝。回归应分别断言范围外目录不可读时成功、范围内目录不可读时拒绝。[supervisor_bundle.py:93](F:/codist/src/codist/supervisor_bundle.py:93) · [supervisor_bundle.py:99](F:/codist/src/codist/supervisor_bundle.py:99) · [R1 原始要求](F:/codist/dispatch/M10/toolfix-b26/astra-r1.md:7)

**P3：无。**

| R1 项 | 复核依据 |
|---|---|
| P1-1　成功退出但有 stderr | 只有未跟踪枚举启用 `reject_stderr`。错误定位 `/worktree`，只含固定文案和字节数。回归向 indexed 命令注入同一告警并成功捕获 baseline，再验证未跟踪告警使捕获和发布均失败，无清单、无 diff、零评审调用。[实现](F:/codist/src/codist/supervisor_bundle.py:93) · [回归](F:/codist/tests/test_supervisor_bundle.py:195) |
| P1-2　`__pycache__` | Git 候选枚举与 `_extract_snapshot` 均传入 Git 模式。回归先断言 tracked `keep.py` 和 untracked `new.py` 进入 baseline，再修改两者，断言 `changed` 恰含这两个路径。非 Git 回退仍剪除 `__pycache__`。[过滤](F:/codist/src/codist/supervisor_bundle.py:39) · [变更提取](F:/codist/src/codist/supervisor_bundle.py:164) · [回归](F:/codist/tests/test_supervisor_bundle.py:247) |
| P1-3　已枚举候选消失 | 回归在候选第一次 `lstat` 前将其删除，断言捕获抛出 `/artifact` 的 `E_FIELD_OUT_OF_RANGE`。拒绝位于 Git 扫描层，`_read_regular_file` 对可选文件缺失仍返回 `None`。[扫描](F:/codist/src/codist/supervisor_bundle.py:123) · [可选读取](F:/codist/src/codist/supervisor_bundle.py:75) · [回归](F:/codist/tests/test_supervisor_bundle.py:267) |
| P2　候选数上限 | 每加入一个不同路径就检查上限，只有成功返回的候选集才进入排序和 `_inspect_file`。两个 tracked 加一个 untracked，分别设上限为 1、2，覆盖 tracked 单独超限及并集超限，两次均断言检查调用数为零。[计数](F:/codist/src/codist/supervisor_bundle.py:105) · [排序](F:/codist/src/codist/supervisor_bundle.py:120) · [回归](F:/codist/tests/test_supervisor_bundle.py:288) |

其余变更未发现问题。Git 的 `-z` 输出按 NUL 分记录，索引记录只在首个制表符处分隔，重名的 untracked 记录不能覆盖 tracked 的 mode 和 OID。非 Git 遍历在递归前剪枝，对保留目录检查链接，`onerror` 直接拒绝。发布锁仍按 `(resolved, task)` 在 `_ACTIVE_LOCK` 下取出，释放全局锁后才进入任务锁。`ensure_host_review_hook` 仍在锁内检查并设置一次性安装标志。[Git 解析](F:/codist/src/codist/supervisor_bundle.py:98) · [非 Git 遍历](F:/codist/src/codist/supervisor_bundle.py:107) · [发布锁](F:/codist/src/codist/supervisor_bundle.py:236) · [hook](F:/codist/src/codist/supervisor_bundle.py:340)

源文件实数 **400 行**，产品代码与测试差异仅涉及合同中的两个文件，限定路径的 `git diff --check` 退出 `0`。工作树另有 `status.md`、`defect-log.md` 和 `docs/TODO.md` 的督导跟踪记录。`run/19` 至 `run/23` 的 SHA-256 均与回执一致，已有日志显示 bundle **7/7**、state **6/6**。`run/24` 记录 Git baseline 成功返回 **13,278 个文件，`.tmp` 条目为 0，耗时 2.938 秒**，与前次 3.328 秒相近，该次运行未被 stderr 阻断。[红例](F:/codist/dispatch/M10/toolfix-b26/run/19-unittest-bundle-r2-red.out:1) · [bundle](F:/codist/dispatch/M10/toolfix-b26/run/20-unittest-bundle-r2.out:38) · [state](F:/codist/dispatch/M10/toolfix-b26/run/21-unittest-bundle-state-r2.out:33) · [真实仓库 baseline](F:/codist/dispatch/M10/toolfix-b26/run/24-real-baseline-r2.out:1)

本次复审未运行测试套件、未写 Git。当前文件系统只读，指定报告仍为 0 字节，本回复为完整报告正文。[astra-r2.md](F:/codist/dispatch/M10/toolfix-b26/astra-r2.md)