# DRW-0016 / T07 propose(continue)

`propose(continue)`：本轮不阻塞，交付已完成；下面是一条**下一轮建议**，不是 repair 请求。

## 事项：`skills/codist-review/SKILL.md` 未出现 `codist.review` 命令面

- **现状**：REQ-127 说“命令面与 skill 一致，doctor 无漂移”。`codist.review` 已交付
  七个子命令，`doctor --skills` 对现有 31 条 skill 引用全部通过（c4 逐条真实 parser 核对）；
  但 `skills/codist-review/SKILL.md` 里目前只引用 `codist.findings` / `codist.review_debt`
  / `codist.closure`，没有一条 `codist.review run/check/status/...`。
- **为什么本轮不改**：任务硬规矩 §3.2 明确“不碰 `skills/`；如 skill 需要改，写进 propose”。
  改 skill 还会触发 200 行上限、`doctor --skills` 行数与命令漂移、以及 skill 片的契约指向
  检查，属于 T03/DRW-0019 的 skill 面，不属于 T07 的写权限。
- **建议**：由督导在下一轮（或 DRW-0019/T03 的 skill 收口）给
  `skills/codist-review/SKILL.md` 补 2–4 行命令示例（`run` / `check` / `status` /
  `argue`），仍遵守“不复制契约正文、只指命令”的既有约束；补完后重跑
  `codist.doctor --skills` 与 `tests.test_skills_inventory`。
- **不影响本任务验收**：AC-152/c4 的判据是“skill 里出现的每个子命令都真实存在
  （doctor 无漂移）”，不是“每个 review 子命令都必须出现在 skill 里”；当前证据满足前者。

## 附：T07 已覆盖的消费前置（供 DRW-0019/T02 对照）

- `run --type <闭集> --artifact <仓库相对 POSIX> --root <树根>`；
- `tick --root <树根>`；
- `--root` 唯一读取基、缺省 `"."`；`--artifact` 不从 root 解析；
- 接口合同见 `receipt.md` §4（`probe` / `reuse` / `backoff` + 返回结构 + 错误码）。
