verdict: fail

1. **隔离门有没有被整体放行？**
   - **条件本身严格**：`src/codist/closure.py:654-657` 同时限定 `close_evidence`、非 `waiver`、`argv[0] == sys.executable`、无 unsupported Python 选项、入口为 `-m unittest`。
   - `_run_command` 仅在该条件成立时跳过 `test_isolation.command`：`src/codist/closure.py:665-670`。普通状态、unsupported 选项、`waiver=True`、写命令和 `drawing check --stage full` 仍走隔离路径；`check_align_retires` 与普通 `run_cases` 的 state 也没有 `close_evidence`。
   - 收口证据仍在 staged 根执行：`src/codist/closure.py:1137-1156`，子进程 `cwd=run_root`：`src/codist/closure.py:687`；`check_identity` 与收口后的复扫漂移检查仍在：`src/codist/closure.py:1151-1159`。
   - **但不能判定为无真实工作树泄漏**：`_env` 直接复制父进程环境，只新增 `GIT_OPTIONAL_LOCKS=0`，没有清理 Git 路由变量：`src/codist/closure.py:538-540`。因此 staged unittest 可继承 `GIT_DIR`、`GIT_INDEX_FILE`、`GIT_WORK_TREE`、`GIT_OBJECT_DIRECTORY` 等变量，绕过 staged `.git` 写入真实仓库。

2. **staged Git 视图是否真的只读？**
   - 正常环境下实现方向正确：不复制 `objects`，只写 `objects/info/alternates`：`src/codist/closure.py:1100-1103`；复制 `HEAD`、最小 `config`、过滤后的 `packed-refs` 和 loose refs。
   - `.git` 被 `ledger_store._waiver_tree` / `waiver_snapshot` 排除，且不进入 `before_files` 身份；收口最终仍在 `finally` 调用 `_unprotect_git_view`：`src/codist/closure.py:1160-1162`。
   - `.git` 目录、`gitdir:` 指针和 `commondir` 均有处理：`src/codist/closure.py:1086-1098`；Windows 使用 `chmod` 加 `icacls`，POSIX 使用 `0444/0555`：`src/codist/closure.py:1124-1133`。
   - `refs/replace/` 的 loose refs 和普通 `packed-refs` 行过滤逻辑存在；`*.lock` 与符号链接文件也不会复制。
   - **但是“真正只读”仍不成立**：Git 元数据和对象路径大量使用 `resolve()`、`is_dir()`、`is_file()`，会跟随符号链接；`alternates` 直接写入未经校验的绝对路径：`src/codist/closure.py:1089-1102`。没有拒绝对象库/`HEAD`/`packed-refs` 的符号链接，也没有验证 alternates 路径或嵌套 alternates。
   - `GIT_OPTIONAL_LOCKS=0` 会随 `_env` 传给证据子进程及其子进程，但它只关闭可选锁，不能阻止显式 `git add`、`git update-ref`、`git hash-object -w` 等写操作；临时夹具中的显式 Git 命令使用自己的环境，不受 `_env` 改写。

3. **digest 幂等语义是否同时满足 AC-222/c1 和 AC-211？**
   - **静态判断为满足**。`_confirm_matches` 先接受当前完整 decision digest：`src/codist/closure.py:1248-1249`。
   - 只有在没有 `waived`、R1 `ratchet_exceptions`、`adjudicated` 时才允许历史 legacy digest 兼容：`src/codist/closure.py:1250-1251`。
   - 因此纯历史场景不会重复追加；存在 M10 新决策面时，legacy digest 不会误判 confirm 幂等；当前新 digest 相同仍可正常幂等。
   - 未发现该处 P0/P1 逻辑错误。

4. **`DebtDue.test_c3` 与跨时区修复是否完备？**
   - **静态判断为满足**。`check` 使用显式 `--now` 自身携带的 offset 日历日：`src/codist/closure.py:1369-1373`。
   - `confirm` 的收集日和锁内提交日对显式 `now` 都使用 `arch_impact.clock_arg(...).date()`：`src/codist/closure.py:1425-1426`、`src/codist/closure.py:1441-1443`；缺省 `now` 仍走 `verdict_day`。
   - `check_debt_tables` 仍调用 `arch_model.check_completeness(..., allow_planned_on_disk=False)`：`src/codist/closure.py:777-779`。
   - 未发现会把 `+08:00` 再折算到主机本地时区的新增路径。按委托未运行测试套件，因此这是静态结论。

5. **preflight 诊断文案是否保住 fix 且不泄露敏感信息？**
   - **静态判断为满足**。候选通道通过 `dict.fromkeys` 去重并保持首次出现顺序：`src/codist/doctor.py:177-179`。
   - 空组会显示 `candidates=none` 并继续走失败路径；成功和失败路径都包含候选列表。
   - TLS 后缀只输出固定标签 `UnknownIssuer` / `other TLS failure`，不回显 probe 原文：`src/codist/doctor.py:152-182`。
   - 通道配置本身经过允许集合校验，未见凭据、token、路径参数被拼进该诊断文案。新增用例 `tests/test_m10_preflight.py:620-632` 覆盖了多通道去重与 fix 存在性。

6. **测试真实性与契约遵守**
   - 三个用例名与本轮要求一致：
     - `tests/test_closure_evidence_boundary.py:32` `test_close_evidence_unwrapped`
     - `tests/test_closure_evidence_boundary.py:96` `test_staged_git_view_read_only`
     - `tests/test_closure_evidence_boundary.py:170` `test_isolation_denial_still_enforced`
   - 三条用例均包含真实执行：真实 unittest 子进程、真实 Git 初始化/提交/读取/写入拒绝、真实隔离拒绝；不是只断言 mock 返回值。`EP-15` 指向整个模块，`W-15` 的 negative 指向第三条用例：`drawings/DRW-0057.md:4349-4355`、`drawings/DRW-0057.md:4576-4586`。
   - 目标禁区文件未出现在本轮指定目标 diff 中，但当前工作区并不干净，存在大量 `arch/`、`drawings/`、`ledger/`、`prd/` 的既有修改；另有未列入 T18 写集的 `tests/test_m10_preflight_margin.py:1` 未跟踪文件。因此无法仅凭当前工作区证明“本轮严格只有 7 个文件”。

**P0**
- 无。

**P1**
- `src/codist/closure.py:538-540`  
  - **问题**：收口 unittest 取消 `test_isolation` 后继承整个父进程环境，未清理 `GIT_DIR`、`GIT_INDEX_FILE`、`GIT_WORK_TREE`、`GIT_OBJECT_DIRECTORY`、`GIT_ALTERNATE_OBJECT_DIRECTORIES` 等 Git 路由变量。
  - **复现路径**：设置 `GIT_INDEX_FILE=<真实仓库>/.git/index` 或 `GIT_DIR=<真实仓库>/.git`；收口证据中执行 `{python} -m unittest`，测试内调用 `git add` 或 `git update-ref`。Git 会绕过 staged `.git`，写入真实索引或真实 refs。`GIT_OPTIONAL_LOCKS=0` 不阻止这些显式写入；`check_identity` 也不会发现，因为 `.git` 不在快照中。
  - **修复建议**：为证据环境显式删除所有 Git 仓库路由和写入变量，至少包括 `GIT_DIR`、`GIT_COMMON_DIR`、`GIT_WORK_TREE`、`GIT_INDEX_FILE`、`GIT_OBJECT_DIRECTORY`、`GIT_ALTERNATE_OBJECT_DIRECTORIES`、`GIT_REPLACE_REF_BASE`；必要时隔离 Git 全局/system config，并增加带这些环境变量的真实回归测试。

**P2**
- `src/codist/closure.py:1089-1102`  
  - **问题**：staged Git 视图跟随 Git 元数据和对象目录符号链接，并把未经验证的绝对对象路径直接写入 `alternates`；无法证明不会发生对象库逃逸或 alternates 注入。
  - **复现路径**：构造 `.git`/`gitdir`/`commondir` 指向外部目录，或令 `common/objects`、`HEAD`、`packed-refs` 为指向外部位置的符号链接；再执行 staged 下的 Git 证据命令。另可使用包含换行的 POSIX 路径测试 `alternates` 的逐行解析。
  - **修复建议**：对 Git 元数据文件和目录拒绝符号链接/junction，逐级 canonicalize 并验证允许边界；只生成经过校验的单一 alternates 路径，明确拒绝换行、NUL 和额外 alternates，补充真实 linked-worktree、符号链接、packed replace-ref 和异常清理用例。

- `tests/test_m10_preflight_margin.py:1`  
  - **问题**：当前工作区出现未列入用户声明 T18 七文件写集的额外未跟踪文件；同时工作区还存在 `arch/`、`drawings/`、`ledger/`、`prd/` 的修改，无法证明这些不是本轮变更。
  - **复现路径**：运行 `git status --short --untracked-files=all` 即可看到额外文件和禁区修改。
  - **修复建议**：以干净的 T18 基线重新核对；只暂存声明的七个文件，或提供明确的任务基线/前序变更清单后再复审。