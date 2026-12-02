# DRW-0057 / T18 独立代码评审复审委托（R2，只读、不跑测试套件）

你是独立评审员（`gpt-6.2-astra`）。**严格只读，不修改任何文件，不运行测试套件或任何写盘命令**。

本轮为针对 `dispatch/DRW-0057/T18/astra-r1.md` 全部 P1/P2 发现的定向复审。R1 中已确认通过的项（#3 digest 幂等、#4 `DebtDue.test_c3` 跨时区确定性、#5 preflight 诊断文案）保持未回退；本轮重点复核 R1 指出的 1 条 P1 与 2 条 P2 是否彻底闭环。

## R1 发现与本轮修复对照

1. **R1 P1（`src/codist/closure.py:538-549`）—— 证据子进程继承父进程 Git 路由变量**
   - **修复**：新增 `_GIT_ENV_STRIP`（L538-542）并在 `_env(root)`（L543-549）中按大小写无关（适配 Windows 环境变量）剥离：
     `GIT_DIR`、`GIT_COMMON_DIR`、`GIT_WORK_TREE`、`GIT_INDEX_FILE`、`GIT_OBJECT_DIRECTORY`、`GIT_ALTERNATE_OBJECT_DIRECTORIES`、`GIT_REPLACE_REF_BASE`、`GIT_NAMESPACE`、`GIT_SUPER_PREFIX`、`GIT_CONFIG_PARAMETERS`、`GIT_CONFIG_COUNT`、`GIT_CONFIG_GLOBAL`、`GIT_CONFIG_SYSTEM`，以及所有 `GIT_CONFIG_KEY_*` / `GIT_CONFIG_VALUE_*`。
   - 同时显式注入 `GIT_OPTIONAL_LOCKS="0"`、`GIT_CONFIG_NOSYSTEM="1"`、`GIT_CEILING_DIRECTORIES=str(resolved.parent)`（阻止 Git 越过 staged 向上攀爬到父仓库 `.git`）。
   - **新增回归测试**：`tests/test_closure_evidence_boundary.py:135-160`（向父进程 `os.environ` 注入全部上述 7 个 Git 路由变量 + `GIT_CONFIG_PARAMETERS` 指向真实源仓库 `.git`，以 `close_evidence=True` 运行真实 unittest 子进程，断言环境变量均被剥离、`git update-ref`/`git add` 均非零拒绝、且源仓库 `.git/refs/heads/escaped` 未被创建）。

2. **R1 P2-1（`src/codist/closure.py:1089-1153`）—— staged Git 视图符号链接与 alternates 校验**
   - **修复**：新增 `_real_git_path(path)`（L1089-1094），拒绝 `is_symlink()` / `is_junction()` 并要求 `normcase(abspath(path)) == normcase(resolve(strict=True))`（杜绝中间路径与末段符号链接/目录联结）。
   - `_stage_git_view`（L1095-1153）对 `.git`、`gitdir:` 目标、`commondir` 及其目标、`common/objects`、`git_dir/HEAD`、`objects/info`、`config`、`packed-refs`、`refs` 根目录逐一走 `_real_git_path` 校验；拒绝 `alternates` 路径含 `\n`/`\r`/`\x00` 或以 `#`/`"` 开头；拒绝源仓库存在嵌套 `objects/info/alternates`（文件或符号链接）；`refs/` 复制继续跳过 `replace`、`*.lock` 及符号链接/联结；失败路径仍调用 `_unprotect_git_view(dst)` 再抛出。
   - **新增回归测试**：
     - `tests/test_closure_evidence_boundary.py:92-134`：真实 linked worktree（`gitdir:` + `commondir`）与 packed `refs/replace/`（含 peeled `^` 行）过滤校验，全文件 184 行（≤ 200）。
     - `tests/test_m10_debt.py:672-695`：`test_staged_git_view_rejects_nested_alternates_and_links`（嵌套 `objects/info/alternates` 拒绝、Windows junction `.git/objects` 拒绝）。

3. **R1 P2-2（工作区存在前序未提交修改的归属说明）**
   - T18 施工合同严禁执行任何 Git 操作（`不 Git`）。本仓自 M9 收口提交（`87e85b7c`）后处于 M10A 无人值守连续施工期，因此工作区包含前序已受理任务（DRW-0048/0049/0054/0057 T01–T14 及并行 T04）与督导注册动作（`arch/`、`drawings/`、`ledger/`、`prd/`、`reviews/`、`tests/test_m10_preflight_margin.py` 等）的未提交改动；它们均非 T18 触碰。
   - T18 本轮实际写入仅限于合同声明的 7 个文件 + 本任务评审目录 `dispatch/DRW-0057/T18/`：
     1. `src/codist/closure.py`（1493 行，棘轮上限 1500，余量 +7）
     2. `src/codist/doctor.py`（1380 行，净增 0，余量 0）
     3. `tests/test_closure_evidence_boundary.py`（184 行，≤ 200）
     4. `tests/test_m10_runtime.py`（397 行，仅新增接缝用例）
     5. `tests/test_m10_debt.py`（695 行，仅新增 staged Git 视图正反例）
     6. `tests/test_gate_decoupling.py`（958 行，仅新增接缝用例）
     7. `tests/test_m10_preflight.py`（632 行，仅新增接缝用例）

## R2 复审追问（请逐条正面回答）

1. **R1 P1 是否彻底闭环**：`_env` 剥离的 Git 路由与配置覆盖变量清单（含大小写无关、前缀匹配、`GIT_CONFIG_NOSYSTEM=1`、`GIT_CEILING_DIRECTORIES`）是否还有可绕过 staged `.git` 写入真实仓库的残留变量？
2. **R1 P2-1 是否彻底闭环**：`_real_git_path` + `_stage_git_view` 是否堵住了 `.git`/`gitdir:`/`commondir`/`objects`/`HEAD`/`config`/`packed-refs`/`refs` 的符号链接与 junction、嵌套 alternates、`alternates` 换行/注释/引号注入、以及 packed `refs/replace/`？是否存在正常合法仓库被误拒的缺陷？
3. **无新引入回归**：本轮 `_print_text` 行数压缩与 `_env` / `_stage_git_view` 修改是否引入任何新的语法、行为或边界缺陷？

## 输出格式要求

- 首行严格给出：`verdict: pass` 或 `verdict: fail`（仅在零 P0 且零 P1、且无阻断级 P2 时给 `pass`）。
- 逐条回答上述 3 个复审追问。
- 按 `P0` / `P1` / `P2` 列出所有发现（无则写 `无`）。
