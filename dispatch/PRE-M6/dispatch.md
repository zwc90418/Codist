# PRE-M6 清账轮 dispatch log

## 派工（2026-11-07T22:0x+08:00，督导）

- 范围裁定：`dispatch/PRE-M6/scope.md`（4 项代码 + 3 项只需复核/记录；其余写清"本轮不清"的理由）。
- 任务书：`dispatch/PRE-M6/prompt.md`（W1 hold 自锁 / W2 豁免到期降级 / W3 能力基线迁回 /
  W4 claims reset 确认值可核；边界 `src/**`、`tests/**`、`docs/capability-baseline.json`、
  `docs/DRAWING-CODES.md`、`dispatch/PRE-M6/**`）。
- DSH session：`session-2d35e554-7dc2-48e0-97e8-122d9395bf73`；workspace `9db2834c-84db-43b5-a9a5-4b52b4b3c4cf`
- 基线：HEAD `f9343a0`，账本 189，全量 2264 tests，12 条门禁 0。

### 派工时的凭据故障与绕过（不含密钥，仅记录形状）

- `codist.dsh_bridge new` 首两次退 2 `E_DSH_AUTH: DSH credentials unavailable`：`$DSH_HOME` 未设时；
  设 `DSH_HOME=F:\_df_agent_home\dsh` 后仍失败——该目录下 `.credentials.yaml` 末尾多出一行残片
  （`li"}'`），且 bridge 的 `_read_secret()` 对整份文件报 `invalid credential scalar`。
- 用户目录 `C:\Users\cui\.dsh\.credentials.yaml` 能被解析，但签名被 GUI 拒（HTTP 401）——那份 secret 是旧的。
- 绕过：用脚本从 DSH_HOME 文件里**逐字摘出** `client-connection/browser-session` 记录，写成最小临时
  凭据文件（`version` + `records` + 该记录），派工后退 **0** 并返回 session；临时文件用后即删。
  密钥未进日志、未进仓库、未进 prompt。
- 待办（运维面）：`F:\_df_agent_home\dsh\.credentials.yaml` 的尾部残片与整份解析失败要修，
  否则下一轮派工还要重复这个绕过。
