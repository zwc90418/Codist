# T04 通道回退记录

- **主通道 agy（gemini-4-neon-high, high）**：`dispatch/DRW-0025/T04/agy-out.md.done.json` 记
  `exit=1 elapsed=5s out_bytes=0`；`agy-out.md.log` 末行：
  `error: Eligibility check failed: Get "https://www.googleapis.com/oauth2/v2/user2info": EOF`（原日志为 `userinfo`）。
  判定：**agy 侧凭据/网络不可用**，不是任务问题；按 HANDOVER §2 直接落到次选通道，不重试 agy。
- **次选 codex（gpt-6.2-sol, high）**：`dispatch/M8/tools/run_worker.py --model gpt-6.2-sol --sandbox workspace-write`
  派同一份 `prompt.md`，产物落 `dispatch/DRW-0025/T04/codex-out.md`。
- 退避：本轮不在 agy 上做 15m/1h/3h 重试（worker 通道退避用于「全失败」；这里次选已可用，
  记为一次**通道降级**，若下一轮 agy 仍 EOF 则维持 codex，并在 OPS-LOG 记一条通道可用性观察）。
- 时间：2026-11-25T17:49+08:00（agy 失败）/ 随即派 codex。
