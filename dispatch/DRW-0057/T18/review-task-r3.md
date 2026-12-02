# DRW-0057 / T18 独立代码评审复审委托（R3，只读、不跑测试套件）

你是独立评审员（`gpt-6.2-astra`）。**严格只读，不修改任何文件，不运行测试套件或任何写盘命令**。

本轮为针对 `dispatch/DRW-0057/T18/astra-r2.md` 遗留的 1 条 P1 与 1 条 P2 的定向复审。

## R2 发现与本轮修复对照

1. **R2 P1（`src/codist/closure.py:538-543`）—— 遗漏 `GIT_CONFIG`、`GIT_TRACE`/`GIT_TRACE2_*` 等变量**
   - **修复**：取消部分黑名单，改为**白名单机制**——`_env(root)`（L538-543）按大小写无关剥离**所有** `GIT_*` 前缀环境变量（`not k.upper().startswith("GIT_")`），再仅显式注入三条安全只读/边界变量：`GIT_OPTIONAL_LOCKS="0"`、`GIT_CONFIG_NOSYSTEM="1"`、`GIT_CEILING_DIRECTORIES=str(resolved.parent)`。由此一次性彻底堵住 `GIT_CONFIG`、`GIT_TRACE`、`GIT_TRACE2_*` 以及一切其它 `GIT_*` 路由/配置/输出旁路。
   - **回归测试**：`tests/test_closure_evidence_boundary.py:143-163`（全文件 187 行，≤ 200）在 `poisoned` 中加入 `GIT_CONFIG`、`GIT_TRACE`、`GIT_TRACE2_EVENT` 指向真实源仓库 `.git`，断言均被剥离、`git config user.name evil` / `git update-ref` / `git add` 均非零拒绝，且 `trace-escape.log` 与 `refs/heads/escaped` 均未在源仓库创建。

2. **R2 P2（`src/codist/closure.py:1089-1102, 1124`）—— 嵌套 `objects/info/alternates` 误拒合法 shared clone**
   - **修复**：新增 `_valid_alternates(objects_dir)`（L1089-1102）：
     - 若源仓库无 `objects/info` 或无 `objects/info/alternates`，直接放行；
     - 若存在 `objects/info/alternates`，校验 `info` 与 `alternates` 均通过 `_real_git_path`（非符号链接/junction），逐行解析（跳过空行与 `#` 注释），拒绝 `"` 引号或 `\x00` 注入，将相对/绝对路径解析为 `_real_git_path` 真实目录，且要求目标目录本身不再存在二次级联 `info/alternates`（单跳安全边界，兼容合法 shared clone / object-pool，同时拒绝缺失目录、符号链接/联结与多级循环级联）。
   - **回归测试**：`tests/test_m10_debt.py:673-711`（`test_staged_git_view_validates_alternates_and_rejects_links`）覆盖：① 合法单跳 shared-clone `objects/info/alternates` 放行并建视图；② 不存在路径、引号路径与二次级联 `info/alternates` 拒绝；③ `.git/objects` 目录联结拒绝。

3. **行数与门禁现状**
   - `src/codist/closure.py`：1499 行（棘轮上限 1500，余量 +1）
   - `src/codist/doctor.py`：1380 行（净增 0，余量 0）
   - `tests/test_closure_evidence_boundary.py`：187 行（≤ 200）

## R3 复审追问（请逐条正面回答）

1. **R2 P1 是否彻底闭环**：`_env` 全量剥离 `GIT_*` 后仅注入 `GIT_OPTIONAL_LOCKS=0`、`GIT_CONFIG_NOSYSTEM=1`、`GIT_CEILING_DIRECTORIES`，是否彻底阻断 `GIT_CONFIG`、`GIT_TRACE`/`GIT_TRACE2_*` 与一切 Git 环境变量写旁路？
2. **R2 P2 是否彻底闭环**：`_valid_alternates` 是否在保持符号链接/联结/注入/级联防护的前提下正确兼容合法单跳 shared-clone 仓库？
3. **无新引入问题**：R2→R3 改动是否零 P0、零 P1、无阻断级 P2？

## 输出格式要求

- 首行严格给出：`verdict: pass` 或 `verdict: fail`（仅在零 P0 且零 P1、且无阻断级 P2 时给 `pass`）。
- 逐条回答上述 3 个复审追问。
- 按 `P0` / `P1` / `P2` 列出所有发现（无则写 `无`）。
