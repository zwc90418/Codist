# RUN12B 门禁回执

注册：DRW-0001 rev1，`7ff677881010014e707de94944116b8f81acb334d15358676242375b25fcac06`。登记时间 2026-11-29T05:32:30.247Z；`F:\codist_run12\drawings\REGISTRY.json` 与 `F:\codist_run12\ledger\current.jsonl` seq 5 匹配。`F:\codist_run12\ledger\HEAD.json` 的 last_seq=5。

## 命令与证据

命令工作目录 `F:\codist_run12`；官方门禁统一从 `.\tool\bin\codist.cmd` 进入。完整调用与退出码见 `F:\codist_run12\run\gates.log`。

- `ledger verify --full` → 0；移交占位 `F:\codist_run12\run\calls\00-ledger-verify.out.txt`。不是本班新调用的原始输出。
- `drawing check drawings/DRW-0001.md --stage list` → 0；`F:\codist_run12\run\calls\01-list.out.txt` 三条 E2E covers warning，匹配 `F:\codist_run12\run\first-round.json`。
- `drawing check drawings/DRW-0001.md` → 2；`F:\codist_run12\run\calls\02-full.out.txt` 缺签和三条 warning。
- `drawing check drawings/DRW-0001.md --stage list` → 2；`F:\codist_run12\run\calls\03-list.out.txt` 两处绑定过期、六处顺序偏差、三条 warning。
- `drawing check drawings/DRW-0001.md` → 0；`F:\codist_run12\run\calls\04-full.out.txt` 仅三条 warning；工具落 registry、快照、账本。
- `ledger verify --full` → 0；`F:\codist_run12\run\calls\05-ledger-verify.out.txt` stdout+stderr 为空，账本全量复验通过。
- `codex exec --skip-git-repo-check -m gpt-6.2-astra -c model_reasoning_effort="high" -s read-only -C F:\codist_run12 -o F:\codist_run12\run\calls\RUN12B-codex-r1.md -` → 1；`F:\codist_run12\run\calls\RUN12B-codex-r1-session.out.txt` 保存初始化拒绝原文。输入为 `F:\codist_run12\run\calls\RUN12B-review-task-r1.md`。
- 同模型、同推理强度、同只读模式，进程 HOME/TEMP 移入沙箱且输出改为 `F:\codist_run12\run\calls\RUN12B-codex-r1-retry.md` 后重试 → TLS `UnknownIssuer` 并持续待网，停止后会话退出 1；原文在 `F:\codist_run12\run\calls\RUN12B-codex-r1-retry-session.out.txt`。无模型评审结果，这两次不计入官方门禁调用。

## 改动与未证事项

- `F:\codist_run12\drawings\DRW-0001.md`：修正图纸语义、入口解析顺序并补签；保留 8 任务、55 步（含 9 red）、11 交付物、13 AC / 26 case。
- `F:\codist_run12\dispatch\DRW-0001\dry-run.md`、`F:\codist_run12\reviews\DRW-0001.rev1.placeholder.json`：绑定最终哈希；前者刷新作者复核时间；不冒充独立评审。
- `F:\codist_run12\drawings\DRW-0001.rev1.json`、`F:\codist_run12\drawings\archive\DRW-0001.rev1.md`、registry 与 ledger 均为工具写入；主持人未手改，工具和教学未改。
- 未证明：测试存在或运行、26 个 case 的运行结果、25 条负例执行和三条 covers 的实际覆盖、终态作者自评审 pass（P0/P1/P2/P3 未知）、独立终审通过、独立 code worker 干跑、派工与开工许可。
- 交付限制：外部指定回执目录不在当前可写根；报告与回执留存在 `F:\codist_run12\run\calls`。终态自评审结果见 worker report。
