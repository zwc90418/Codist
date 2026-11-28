# 评审执行位置：worker 只触发、宿主执行（2026-11-29）

## 01 背景与实测

codex 作为 worker 时，自评审一直跑不通。2026-11-28 的实测与独立调查结论：

- worker 的 codex argv 固定带 `--sandbox workspace-write`，该沙箱约束所有子进程；嵌套 codex 连不出网，实测停在
  `Responses WebSocket stage=Tls`。
- 打开 `sandbox_workspace_write.network_access=true` 后 Windows 沙箱确实从 offline 切到 online，但同一公开
  HTTPS 探针在宿主收到 401、在在线沙箱仍报 TLS 凭据错误，不足以跑通。
- 把嵌套进程的 `CODEX_HOME` 放进工作区只解决目录写权限；把认证文件放进 worker 可写目录等于向 worker 暴露凭据。
- `agents.json` 的 `argv` 只有 `custom-cli` 分支使用，原生 codex 走固定 argv，无法透传参数。

结论：让 worker 在沙箱内自己起评审这条路整体不可救，不是配置问题。

## 02 决策：执行位置移到宿主

- worker 仍**触发**评审（时机由它决定），但只投递一份绑定请求：`task`、`dispatch_id`、`run_id`、自审轮次、类型
  （缺省 `code`，为文档类预留）。
- 宿主在 worker 执行窗口内扫描请求，代跑既有 `codist.review run`：通道组、模型、rubric 仍由 `agents.json`
  决定，报告仍只读、仍与制品哈希绑定；worker 不得指定组、模型、rubric 或报告路径。
- 单次执行有硬超时，超出轮次上限或重复投递一律拒绝且不启动进程；会话退出时残留评审进程被杀。
- 结果仍落 `reviews/<dispatch>.json`（第 N 轮 `-rN`），worker 读结论继续修；通道/模型/探针/独立性判定一条不改。

## 03 边界与顺延

- 本决策只改**执行位置**，不改 REQ-151 的边界（worker 触发、配置决定通道、报告只读绑哈希、worker 不得 waive）。
- 不在本图做的事：不动 `supervisor_wake.py`、`ledger_store.py`、`.codist/agents.json`；不新增架构模块；
  不碰 PRD/ARCH/图纸的评审门。
- 文档类评审（PRD/ARCH/图纸/里程碑）的统一执行与占位退役顺延到 M10，复用同一份请求/回执协议，不另造传输。