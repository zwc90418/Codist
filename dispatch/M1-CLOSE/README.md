# M1 收尾派工：投递记录

| 项 | 值 |
|---|---|
| 要求书 | `docs/M1-CLOSE-BRIEF.md`（提交 `f29b3a4`，随后补进 D6 与 T07 的两条） |
| 投给 | `session-5b2ce889-54b0-4cec-8065-659029d5093c`（工作区 `ebac8a27-758b-47e5-b321-9ecd5d362d7e` = `F:\codist`） |
| 通道 | `codist.dsh_bridge`：本地签 cookie + `POST /api/session/prompt`（REQ-55 的第一次真实使用） |
| 结果 | 已投递（`session/prompt` 返回 ok），mode=queue |
| 投递的正文 | 见本文件 §2（506 字符） |

## 1. 投递时遇到的两件事

| # | 现象 | 性质 |
|---|---|---|
| 1 | `dsh_bridge._read_secret` 找不到密钥：当前 `.credentials.yaml` 里 `records/client-connection/browser-session` 的 `kind` 是 `grant`，而代码/文档只认 `client-connection` → `E_DSH_UNREACHABLE: missing or ambiguous browser-session record` | **工具缺陷**（本仓 REQ-55 的落地），已写进要求书 D6 与 T07 的 D-03 |
| 2 | 会话 id 必须带 `session-` 前缀：列表里的 id 形如 `session-5b2ce889-…`，不带前缀时服务端按"会话不存在"拒绝 | 文档已写"从列表取"，是我投递时漏了前缀；不算缺陷 |
| 3 | 服务端拒绝时只报 `DSH operation rejected`，把 message 丢了，与 `docs/DSH-BRIDGE.md` §5 的"按 message 报"相反 | 记为待定：要么截断 message 再报，要么改措辞。已写进 T07 的 D-04 |

投递脚本（不进库）：`F:\codist-dryrun\deliver_brief2.py`；只读探针 `probe_sessions.py`。

## 2. 第二批：rev22 第一批之后的三条裁定（2026-10-23）

| 项 | 值 |
|---|---|
| 裁定书 | `dispatch/M1-CLOSE/ruling-rev23.md`（1707 字符，已投递） |
| 触发 | 会话第一批做完 6 个缺陷修复（`433 OK`，五门禁全 0），停在三条 p1 等督导裁定 |
| 裁定 | ① 自判改派生分类（手写排除清单作废）；② `plan` 加锁、退 4；③ `writes` 收紧到非模块路径 + `created` 只在新建时有效；另加 `E_REVISION_REWRITTEN` 落地 |
| 同时下达 | 需求记录恢复为 v3、施工会话对 `reqdiscuss/**` 无写权、rev23 用新号且不得再动 seq 39、判据 1 改成"每条 C-xx 一条可复跑收据" |

教训：这一批的返工全部来自**图纸与现实的断言不一致**（C-16 指向不存在的模块、X-09 说四个有锁入口而 `plan` 不持锁、`writes` 可跨属主），不是施工质量。合同里每一条断言必须能被一条命令跑出来，否则它就是散文。

## 3. 投递的正文


```text
派工：按 F:\codist\docs\M1-CLOSE-BRIEF.md 执行 M1 收尾。

顺序与边界（详见该文件 §0 与 §4）：
1) 先读 §1 的审计基线、6 个缺陷与 11 条 M1 欠账；能复跑的先复跑一遍，别信我的结论。
2) 第一批：出 DRW-0001 rev22（§2 的五个任务扩合同 + 一条冒烟 + C-14），三路评审后注册；
   派工、施工、评审，收口判据见 §5 第 1–4 条。
3) 第二批：出 DRW-0002「M1 契约收尾」（§3 的 9 个任务），REQ-37 是 entry，必须先收口。
4) PRD rev9（glossary）只能在第 3 步的 REQ-37 落地之后由操作员写；写完复跑，钉 rev8 的
   两张图必须仍然 pass。
5) 收口时按 §8 给一张 55 条需求 × 实现状态的对照表。

禁区：不实现 M2 的范围（REQ-34/35/36/38/39）；不改旧合同让新码变绿；不把新码设为 warn；
不用 codist.drawing amend（未实现）。遇到"不做就补不完 M1"的判断，停下来问我，不要自己扩范围。
```
