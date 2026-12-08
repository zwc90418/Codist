# drive-review-watch

把「Google Drive 上出现新的 review 报告」变成「督导会话收到一条消息」。

```
gws drive files list（只读）  ->  state.json 去重  ->  POST /api/session/prompt
```

一次通知就是一条投进督导会话的用户消息。**通知不是停机指令**：督导立即读取报告并按 A/B/C 判定，不得仅因本次审查决策中断推进。只有督导明确决定暂停时才暂停；修复、裁决或 PR 推送完成后必须立即重启本地督导，不等下一份云端报告。合并门未过只阻断对应 PR 合并，不阻塞本地计划。

> 配套技能：`$env:DSH_HOME\skills\drive-review\SKILL.md`
> 技能负责**工作流规则**（读取报告与 A/B/C 裁决、findings 修完合并 PR、处理后续推），本目录负责**轮询与通知**。

## 文件

| 文件 | 说明 |
|---|---|
| `watch.py` | 主脚本，纯 Python ≥ 3.12 标准库（零第三方依赖） |
| `config.json` | 本机配置（**已 gitignore**，含本机路径与会话 id） |
| `config.example.json` | 配置模板，入库 |
| `state.json` | 已通知文件的 `id -> modifiedTime` 快照（已 gitignore） |
| `logs/watch.log` | 运行日志（已 gitignore） |
| `run.cmd` | 计划任务入口：跑一次就退出 |

## 命令

```powershell
python -X utf8 watch.py --check                    # 自检：gws 鉴权 + DSH 鉴权 + 目标会话
python -X utf8 watch.py --once --dry-run            # 扫一次，只打印要发什么
python -X utf8 watch.py --once                      # 扫一次并发送
python -X utf8 watch.py --loop --interval 300       # 常驻轮询
python -X utf8 watch.py --once --baseline           # 静默重建基线
python -X utf8 watch.py --once --notify-existing    # 首轮连已有文件一起通知
python -X utf8 -m unittest -v test_watch             # 通知契约离线回归
```

首次运行（无 `state.json`）默认**静默建立基线**，避免把历史报告一次刷给督导。

## 常驻方式

Windows 可用当前用户的启动项常驻运行（具体 Python 路径按本机环境填写）：

```
HKCU\Software\Microsoft\Windows\CurrentVersion\Run\DriveReviewWatch
  -> "pythonw.exe" -X utf8 "<工作区>\tools\drive-review-watch\watch.py" --loop
```

移除：

```powershell
Stop-Process -Id (Get-CimInstance Win32_Process -Filter "Name='pythonw.exe'").ProcessId
Remove-ItemProperty 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Run' -Name DriveReviewWatch
```

## 鉴权：两个独立的东西

1. **gws（Google）**：只读 scope，凭据在 `%USERPROFILE%\.config\gws\credentials.enc`。
   应用处于「测试中」时 refresh token **7 天到期**（Google 硬规则），到期后本脚本会发一条
   `【告警】Google 鉴权失效` 给督导，24 小时内只发一次。恢复：

   ```powershell
   gws auth login --scopes "https://www.googleapis.com/auth/drive.readonly,https://www.googleapis.com/auth/userinfo.email"
   ```

2. **DSH**：用 `$DSH_HOME\.credentials.yaml` 里 `client-connection/browser-session` 的 secret
   本地签 cookie，密钥只在内存里，不落盘、不进日志。cookie 绑定 `127.0.0.1:61681`，
   **DSH 换端口后要改 `config.json` 的 `dsh_base`**，否则 401。

## 已知限制

- 文件夹内超过 100 个文件时只扫最近的 100 个（`pageSize` 可调）。
- 只认「文件被新建或 modifiedTime 变化」，不解析文档内容；findings 严重度由督导自己读。
- 督导会话 id 写死在 `config.json`，换督导会话要改配置（改完下次运行生效）。
- 机器关机 / DSH 未启动时不会通知；DSH 没起来时脚本会报 `E_DSH_UNREACHABLE` 并记日志。
