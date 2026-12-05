# RUN9 r1：启动失败记录，不是模型评审结论

用户指定模型 gpt-6.1-sol、reasoning high、read-only、cwd E:\codist_run9。四次尝试均未进入模型评审；没有 P0/P1/P2/P3 评审结果或逐 AC 判定。以下为工具实际输出原文摘录，不伪装成评审者输出。

## 尝试 1：用户原命令

```powershell
Get-Content F:\codist\dispatch\RUN9\review-task-r1.md -Raw -Encoding UTF8 | codex exec -m gpt-6.1-sol -c model_reasoning_effort="high" -s read-only -C E:\codist_run9 -o F:\codist\dispatch\RUN9\codex-r1.md -
```

原生进程未启动，codex 退出码不可得。PowerShell 输出：

```text
codex : 无法加载文件 C:\Users\cui\AppData\Roaming\npm\codex.ps1，因为在此系统上禁止运行脚本。
CategoryInfo          : SecurityError: (:) []，PSSecurityException
FullyQualifiedErrorId : UnauthorizedAccess
```

## 尝试 2：同一安装的 codex.cmd

其余参数与尝试 1 相同。原生 exit 1：

```text
WARNING: failed to clean up stale arg0 temp dirs: 拒绝访问。 (os error 5)
WARNING: proceeding, even though we could not create PATH aliases: 拒绝访问。 (os error 5) at path "F:\\_df_agent_home\\codex\\tmp\\arg0\\codex-arg0tkalQJ"
Not inside a trusted directory and --skip-git-repo-check was not specified.
```

## 尝试 3：加 --skip-git-repo-check

原生 exit 1：

```text
WARNING: failed to clean up stale arg0 temp dirs: 拒绝访问。 (os error 5)
WARNING: proceeding, even though we could not create PATH aliases: 拒绝访问。 (os error 5) at path "F:\\_df_agent_home\\codex\\tmp\\arg0\\codex-arg0Lyd955"
Error: failed to initialize in-process app-server client: 拒绝访问。 (os error 5)
```

## 尝试 4：加 --ephemeral 和沙箱内临时运行目录

仍为同模型/high/read-only。只增加本次命令配置：sqlite_home/log_dir=E:/codist_run9/reviews/codex-runtime.placeholder、history.persistence=none。原生 exit 1：

```text
WARNING: failed to clean up stale arg0 temp dirs: 拒绝访问。 (os error 5)
WARNING: proceeding, even though we could not create PATH aliases: 拒绝访问。 (os error 5) at path "F:\\_df_agent_home\\codex\\tmp\\arg0\\codex-arg0Cries0"
Error: failed to initialize in-process app-server client: 拒绝访问。 (os error 5)
```

临时数据库已清理。未修改权限、工具、skill 或用户配置，没有改用其它模型。r2 未启动，因为 r1 没有产出可修复 findings。最终独立评审计数：P0/P1/P2 未评估，不能据此放行。
