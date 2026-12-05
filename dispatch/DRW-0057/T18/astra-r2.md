verdict: fail

1. **R1 P1：未彻底闭环**
   - `_env` 已正确做到大小写无关匹配、`GIT_CONFIG_KEY_*`/`GIT_CONFIG_VALUE_*` 前缀剥离，并强制设置 `GIT_OPTIONAL_LOCKS=0`、`GIT_CONFIG_NOSYSTEM=1`、`GIT_CEILING_DIRECTORIES`，见 `src/codist/closure.py:526-536`。
   - 但清单遗漏了 `GIT_CONFIG`。父进程若设置：
     `GIT_CONFIG=<真实仓库>/.git/config`
     收口 unittest 仍可执行 `git config key value`，把写入导向真实仓库的配置文件；`GIT_CONFIG_NOSYSTEM=1` 不会覆盖该变量。
   - 同时未清理 `GIT_TRACE`、`GIT_TRACE2_*` 等可指定输出文件的 Git 环境变量；它们也可能令 Git 子进程向真实仓库路径追加 trace 文件。
   - 回归测试 `tests/test_closure_evidence_boundary.py:143-160` 只覆盖了 7 个路由变量和 `GIT_CONFIG_PARAMETERS`，没有覆盖上述残留变量。因此 P1 仍存在。

2. **R1 P2-1：源 Git 元数据边界基本闭合，但存在兼容性缺陷**
   - `_real_git_path` 对自身及中间路径进行 canonical 校验，能够拒绝 `.git`、`gitdir:` 目标、`commondir`、objects、HEAD、config、packed-refs、refs 根目录中的符号链接与 junction，见 `src/codist/closure.py:1074-1079`、`1080-1106`。
   - loose refs 复制时跳过 `replace`、`.lock`、符号链接和 junction；packed refs 会连同其 peeled `^` 行一起过滤，见 `src/codist/closure.py:1115-1131`。按正常 packed-refs 格式，`refs/replace/` 过滤逻辑成立。
   - 生成的 alternates 路径来自已 canonicalize 的 objects 目录，且检查换行、回车、NUL、起始 `#`/引号；现有注入路径已被堵住。
   - 但是，任何合法的 `objects/info/alternates` 都被整体拒绝，见 `src/codist/closure.py:1102-1103`。因此 shared clone、对象池、部分 partial/shared 仓库等合法仓库会被拒绝。这是非安全绕过，而是 P2 兼容性缺陷；若本工具合同明确只支持单层对象库，应在合同/诊断中明确“不支持嵌套 alternates”，否则应改为验证并限制其目标边界。

3. **无新引入回归**
   - `_print_text` 的压缩主要是表达式和单行语句改写；静态检查未发现新的语法错误或明显的输出控制流变化，见 `src/codist/closure.py:1273-1309`。
   - `_stage_git_view` 的失败路径在实际创建目标后会调用 `_unprotect_git_view(dst)` 再抛出，见 `src/codist/closure.py:1107-1137`；linked worktree、packed replace-ref 和源侧链接的新增覆盖与实现一致。
   - 但 `_env` 的遗漏是本轮新增边界缺陷，且测试未覆盖 `GIT_CONFIG`/trace 输出变量，因此不能判定本轮无回归。

**P0**
- 无。

**P1**
- `src/codist/closure.py:526-536` 未剥离 `GIT_CONFIG`，可通过 `git config` 将写入导向真实仓库。
- 未剥离 `GIT_TRACE`/`GIT_TRACE2_*` 文件输出变量，存在向真实仓库路径写 trace 的旁路。

**P2**
- `src/codist/closure.py:1102-1103` 将所有嵌套 alternates 视为非法，误拒合法 shared/partial/object-pool 仓库。