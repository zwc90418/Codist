# M9-CHANNEL-ROBUST 设计（通道入口与探针容错，产品级治本）

**触发**：M9a 施工中两次真实故障——(1) 嵌套 shell 里 `codex` 解析到 `codex.ps1`，被 PowerShell
ExecutionPolicy 拒（`SecurityError: UnauthorizedAccess`），worker 拉不起自评审；(2) agy 一次
`Eligibility check failed: … userinfo: EOF` 就被判死并降级，而同一 wrapper 随后连续两次成功。
两者都不是 M9 特有，是**上线后会反复踩的产品缺陷**，所以在代码里治本，不写进派工书了事。

## 1. CLI 入口解析（治本点一）

新增一个**唯一**的入口解析器（建议 `src/codist/cli_entry.py`，io 层；或并入 `channel_adapter`）：

```
resolve_cli(name, *, env_var) -> tuple[str, ...]      # 返回可直接 exec 的 argv 前缀
```

判定顺序（Windows 优先，POSIX 退化为直接 exec）：

1. 显式环境变量（`CODIST_CODEX` / `CODIST_AGY` / `CODIST_DSH`）优先；
2. `shutil.which(name)` 命中 `.exe` → `(path,)`；
3. 命中 `.cmd` / `.bat` → `("cmd", "/c", path)`；
4. 命中 `.ps1` 或**裸名** → 在同目录找 `name.cmd`，找到就用 `("cmd","/c",name.cmd)`；
5. 都没有 → `("cmd","/c",name)`（让 cmd 自己解析 PATHEXT，**绝不**交给 PowerShell）。

**硬规则**：Windows 上永不直接 exec `.ps1`。错误信息里要写清「命中的是 .ps1，ExecutionPolicy 可能为 Restricted」。

**消费方必须收敛到这一个解析器**：`channel_adapter`（codex/agy/dsh 的 argv 构造）、
`scripts/review.py`（改为 import 同一实现，不留第二份 `.cmd` 判断）、worker 自评审入口、`worker_config` 的 argv 模板。
`tests/test_channel_adapter.py` 加四态：`.exe` / `.cmd` / `.ps1`+同目录 `.cmd` / 裸名回退。

## 2. 探针容错（治本点二）

现状：`channel_probe` 一次失败即判该组不可用；`review_channel` 全组失败才走 15m/1h/3h。
问题：**瞬时网络失败与终态失败不分**，一次 EOF 就降级（本轮真实发生）。

设计：

- 错误分类器 `classify_probe_error(exit_code, stderr) -> "transient" | "terminal"`：
  - `transient`：`EOF`、连接重置、超时、DNS、`5xx`、`429`；
  - `terminal`：命令不存在、鉴权无效、模型不存在（`4xx` 且非 429）、sandbox/ExecutionPolicy 拒绝。
- 组内重试：`probe_retries`（默认 **2**，即最多 3 次）+ `probe_backoff_s`（默认 `[1, 3]` 秒级）；
  仅 `terminal` 立即降级；`transient` 用尽才降级到下一组；**全部组失败**才走 15m/1h/3h 退避并写 `review.failed`。
- 配置运行时化（R13）：`agents.json` 的组可选 `probe_retries` / `probe_backoff_s`，缺省取上面的默认值；
  非法值 fail-closed（`E_FIELD_OUT_OF_RANGE`）。
- 可观测（R8）：每次尝试写一行 ops 记录 `{channel, group_id, attempt, class, elapsed_ms, verdict}`，
  **不写凭据、不写 stdout 原文**（只留错误类别与前 200 字符脱敏摘要）。

> 注意：这是**容错**，不是放宽"可用性判定"——终态失败仍然一次就降级，全失败仍然退避，
> `E_CAPABILITY` 与 `review.failed` 的语义不变。

## 3. worker 自评审的正式入口

新增 `codist.review self --task <DRW-xxxx>/<Txx> [--channel codex]`（或把 `scripts/review.py` 改成它的薄壳）：
内部走 §1 的解析器，天然不再撞 `.ps1`；仍然 read-only、不跑套件、报告落 `reviews/`。
派工书里 worker 只需写这一条命令，不再写裸 `codex exec`。

## 4. 验收（这一轮必须给全）

- 单测：`resolve_cli` 四态；`classify_probe_error` 的 transient/terminal 各 3 例；
  `probe` 的「transient→第 2 次成功」「terminal→立即降级」「3 次 transient→降级」「全组失败→退避 + review.failed」；
  ops 记录字段与脱敏。
- 真实收据：**在 codex worker 里**跑一次 `py -X utf8 scripts/review.py --prompt-file … --out …` 成功，
  把 `done.json` 与 `attempt1.log` 存进 `dispatch/M9/CHANNEL-ROBUST/run/`。
- 不改任何门禁强度、不新增错误码（分类只影响重试与日志）。
