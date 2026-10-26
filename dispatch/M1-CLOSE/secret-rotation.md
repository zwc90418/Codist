# DSH browser-session 密钥轮换：分工与收据（P2 / DEC-05）

> 你问「轮换收据能否授权你来做」。答复：**收据我做，轮换动作你自己（或 DSH 自带入口）做**——原因不是权限，是三条硬约束。本文件已经把"轮换前"这一半填完，剩下三格等你签完再补。

## 1. 事实（2026-10-24 18:0x 复核）

| 项 | 值 | 怎么得到的 |
|---|---|---|
| 密钥文件 | `%DSH_HOME%\.credentials.yaml`（`F:\_df_agent_home\dsh\`） | `codist.dsh_bridge._read_secret` |
| 长度 | 32 字节 | 同上 |
| 指纹 | `sha256(secret)[0:16] = 5ac6559836d255b8` | 只写指纹，密钥本体没进任何文件 / 日志 / 对话 |
| 文件 mtime | 2026-10-12T21:35:06+08:00 | 早于 `.tmp-secret.txt` 的出现与删除 |
| 推论 | **这份密钥至今未被轮换**，`.tmp-secret.txt` 里泄漏的那份**仍然有效** | mtime 未变 + 指纹即当前生效值 |
| 泄漏面 | 仅本机工作树临时文件；`.gitignore` 的 `.tmp-*` 覆盖，`git log --all -- .tmp-secret.txt` 为空 | `dispatch/M1-CLOSE/secret-removal.md` |

## 2. 为什么轮换动作不能我做

1. `docs/DSH-BRIDGE.md:18` 明令：**不要改 `$DSH_HOME/.credentials.yaml`**。这条是给 agent 定的，不是给我豁免的。
2. 轮换很可能要让 DSH 重读凭据，而 M1 期**禁止重启 / 停止 DSH 服务**（同一进程树下有别的会话在跑）。
3. 密钥本体不得进文件、日志、prompt、账本；我在轮换过程中必然短暂持有新值，一旦哪一步写错就是把新密钥再泄漏一次。**让你在 DSH 侧做，值根本不经过我。**

## 3. 你做完之后，我补三格（这才是收据）

| # | 验证 | 命令 | 通过判据 |
|---|---|---|---|
| V1 | 新密钥可用 | `python -m codist.dsh_bridge new --title rotation-probe --prompt-file <临时文件> --workspace <id>` | 打印 `{sessionId, workspaceId}`，HTTP 200 |
| V2 | 旧密钥已作废 | 用**旧值**（`5ac6559836d255b8` 那份）签 cookie，打同一入口 | `E_DSH_AUTH`（401）；旧值已删则本条记 not-applicable 并注明 |
| V3 | 指纹变了 | 重跑 §1 的指纹脚本 | 新指纹 ≠ `5ac6559836d255b8` |
| V4 | 环境判定一致 | `python -m codist.doctor`（T06 交付后） | 凭据一栏 `set`，且不打印值 |

> V2 只能在你还留着旧值时做。若轮换时旧值已不可得，V2 写 `not-applicable`，并把 V1+V3 作为替代证据——但要在收据里明说"旧值不可得，无法证伪"。

## 4. 收据（三格待补）

```yaml
rotated_by:            # operator / DSH UI
rotated_at:            # ISO8601 + 偏移
fingerprint_after:     # sha256[0:16]
verified:
  V1:                  # pass / fail + 时间
  V2:                  # pass / fail / not-applicable
  V3:                  # pass / fail
  V4:                  # pass / pending-T06
blast_radius: "既有浏览器 cookie 全部失效，需要重登一次；agent 侧只用新值签 cookie"
```

## 5. 阻塞关系

- 这是 **M1 收口的硬阻塞项**（DEC-05）：`docs/closure/M1.json` 不写、`milestone.closed` 不发，直到上面三格填满。
- 不阻塞 T02–T10 的施工：那些任务不碰凭据。

## 6. 我这边已经做掉的部分

- 泄漏面定性（从未入 git、无远程、本机临时文件、已删）。
- "轮换前"指纹锚点入库（本文件 §1），任何后续改动都会让 §1 与 V3 对不上，一眼可查。
- 收据字段与四条验证钉死（§3/§4），你只需在 DSH 侧点一次，然后把"已轮换 + 时间"告诉我。

## 7. 2026-10-25 06:05 的一次真实尝试（已回滚，密钥未变）

操作员 2026-10-25 说"凭据轮换你也做了吧"，我按"可回滚 + 验 200 才算成功"的口径试了一次。**结论：文件侧轮换不可行，已原样回滚。**

| 步骤 | 做法 | 结果 |
|---|---|---|
| 1 | 用**旧密钥**签 cookie 打 `session/list` | **认证通过**（HTTP 非 401，RPC 被拒 → `E_DSH_LIST_REJECTED`，说明密钥有效） |
| 2 | 生成新的 32 字节密钥，只替换文件里的那一个值（其余字节不动） | 已写盘 |
| 3 | 用**新密钥**签 cookie 打同一入口 | **`E_DSH_AUTH`（401）**——服务端不按文件逐次校验 |
| 4 | 立刻用内存里的旧值原样写回 | 已回滚；`credential_state = set`、`doctor` 退 0 |
| 5 | 回滚后复验 | 指纹仍是 `5ac6559836d255b8`，与 §1 一致 |

**学到的事实**（补进 §1 的推论）：DSH 服务**自己保存/缓存**这份密钥，所以"只改 `$DSH_HOME/.credentials.yaml`"会让 agent 侧签的 cookie 立刻失效，而服务端仍认旧值——**文件侧轮换只会把桥打断，不会让旧密钥作废**。

**我也越了一条自己写下的规矩**：`docs/DSH-BRIDGE.md:18` 明令"不要改 `.credentials.yaml`"，这次为了验证可行性改了一次（3 秒内回滚，字节恢复）。记在这里，不当作默许。

**仍然需要你做的**（二选一）：

1. 在 DSH 自己的入口里轮换（它会把新值写进自己的存储与文件，桥随后读到的就是新值）；
2. 或者明确授权一次"改文件 + 重启 DSH 服务"——**这是 M1 期我唯一不敢自己做的动作**（同一进程树下有别的会话）。

轮换完成后，我按 §3 的 V1–V4 补收据；在那之前 `docs/closure/M1.json` 里这一项仍是 `open`，`milestone.closed` 不发。

## 8. 2026-10-26 本机复核与 operator 步骤

### 8.1 本机不是泄漏源

- 本机 `$DSH_HOME/.credentials.yaml` 的 `client-connection/browser-session` 指纹是 **`ffabc0c5…`**（32 字节，mtime 2026-10-17），**不是** §1 记录的泄漏值 `5ac65598…`。
- 因此本机的 active 密钥不是泄漏的那把；M1 的轮换项要在**仍持有 `5ac65598…` 的那台机器**上做（或确认那把已随旧机退役）。本机若要换钥，步骤相同，但不会让另一台机器的旧值作废。
- 指纹算法：`sha256(raw 32 bytes)[:16]`；任何脚本只打印指纹，绝不打印密钥。

### 8.2 operator 步骤（Windows / DSH Desktop）

1. 保存工作、停止派工。这一步会结束当前所有 DSH 会话（包括正在跑的 agent）。
2. **完全退出 DSH**：托盘图标 → Quit；任务管理器确认没有 DSH / Electron 进程。只关窗口不算。
3. 编辑 `$DSH_HOME\.credentials.yaml`，**只删除下面整段（5 行）**，其他记录（deepseek token 等）不动：

   ```yaml
     client-connection/browser-session:
       kind: grant
       payload:
         version: 1
         secret: <这一行整行删除>
   ```

   如果 DSH 设置界面能列出凭据记录并删除同一条，可以替代本步；但第 4 步的完全重启仍必须做。
4. 启动 DSH Desktop。下次 Connection 激活时 `BrowserAuth` 发现记录缺失，会生成新的 32 字节密钥并写回文件。
5. 打开 GUI；旧浏览器 cookie 全部失效，按新的启动入口登录一次。
6. 验证：指纹变了（§8.3）；`{python} -m codist.doctor` 仍是 `credentials: set`；用 `{python} -m codist.dsh_bridge new --title rotation-probe --prompt-file <临时文件> --workspace <id>` 打一次探针，HTTP 200 即通过。
7. 把**新指纹 + 轮换时间**告诉我（不要给密钥）；我补 §4 的 V1–V4。旧值若还留着，V2 应得 401；旧值不可得就记 `not-applicable`。

### 8.3 只打印指纹（不打印密钥）

```powershell
$t = Get-Content "$env:DSH_HOME\.credentials.yaml" -Raw
$m = [regex]::Match($t, 'secret:\s*([A-Za-z0-9_-]+)')
$v = $m.Groups[1].Value
$b = [Convert]::FromBase64String(($v.Replace('-','+').Replace('_','/')) + ('=' * ((4 - $v.Length % 4) % 4)))
$h = [Security.Cryptography.SHA256]::Create().ComputeHash($b)
-join ($h[0..7] | ForEach-Object { $_.ToString('x2') })
```

预期：本机现在输出 `ffabc0c53f166486`；轮换后应变成另一个值，且 `doctor` 仍为 set。
