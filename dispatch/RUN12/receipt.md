# RUN12 派工回执（`F:\codist_run12`）

## 1. 逐条命令证据

### 证据 1：沙箱首次图纸校验（`--stage list`）
- **命令**：`.\tool\bin\codist.cmd drawing check drawings/DRW-0001.md --stage list`（工作目录 `F:\codist_run12`）
- **退出码**：`2`
- **原始输出留存**：`F:\codist_run12\run\calls\01-list.out.txt`
- **日志行**：`F:\codist_run12\run\gates.log` 第 1 行 `RUN12 | drawing check drawings/DRW-0001.md --stage list | exit=2`
- **摘要**：`E_SEGMENT_TAMPERED: current.jsonl seq=1: 事件不是合法 JSON`。校验器在 `tool\src\codist\drawing.py:329` 先读 PRD、再调用 `Ledger(root).verified_events()` 时即被损坏的沙箱账本阻断，未进入 `validate_machine`。

### 证据 2：沙箱账本独立校验（`ledger verify --full`）
- **命令**：`.\tool\bin\codist.cmd ledger verify --full`（工作目录 `F:\codist_run12`）
- **退出码**：`2`
- **原始输出留存**：`F:\codist_run12\run\calls\02-ledger-verify.out.txt`
- **日志行**：`F:\codist_run12\run\gates.log` 第 2 行 `RUN12 | ledger verify --full | exit=2`
- **摘要**：`E_SEGMENT_TAMPERED: current.jsonl seq=1: 事件不是合法 JSON`。独立证实阻断源自沙箱输入 `F:\codist_run12\ledger\current.jsonl` 损坏，而非 `DRW-0001.md`。

### 证据 3：只读字节核查 `F:\codist_run12\ledger\current.jsonl` 与 `HEAD.json`
- **命令**：只读 Python 逐行解析 `F:\codist_run12\ledger\current.jsonl` 与 `F:\codist_run12\ledger\HEAD.json`
- **退出码**：`0`
- **摘要**：
  - `F:\codist_run12\ledger\current.jsonl` 共 3,621 字节、4 条记录：第 1 行（`seq=1`）首字节为 UTF-8 BOM `EF BB BF`；第 2 行（`seq=2`，`prd.registered`）与第 3 行（`seq=3`，`arch.registered`）中文字段乱码且闭合双引号受损，分别在 line 1 column 631 与 column 628 解析失败；第 4 行（`seq=4`，`milestones.confirmed`）可解析。
  - `F:\codist_run12\ledger\HEAD.json` 记录 `last_seq: 5`、`last_hash: eaff9cfb12ad63634a6b36203344a4f358aa8670e73f45f986eccbb018f853c7`，与现存 4 行 `current.jsonl` 不符。

### 证据 4：只读纯检查诊断（r3 修正后现稿，非正式门禁替代）
- **命令**：只读 Python 调用 `F:\codist_run12\tool\src\codist` 内不依赖账本的静态校验函数核查 `F:\codist_run12\drawings\DRW-0001.md`
- **退出码**：`0`
- **摘要**：`drawing_hash = 216f3c7dc1e7fb154a5779767092b7636f91f488cc8f6fcdc91cef3ec1faa242`；UTF-8 无 BOM、LF；8 任务、55 步骤、11 交付物、10 REQ、13 AC、26 case、9 模块、6 入口、25 条接线（4 条直接 CLI 拒绝命令 + 21 条独立负例测试声明，25 条不同负例命令、11 个全仓闭集错误码）；0 条 block finding，3 条预期 `W_E2E_COVERS_DECLARED` warning（`EP-04`/`EP-05`/`EP-06`）；`unreachable_ac = []`、`check_relations = []`、`validate_placeholder = []`。

### 证据 5：Codex 自评审 r1–r4（全部已完成）
- **命令**：`codex exec --skip-git-repo-check -m gpt-6.2-astra -c model_reasoning_effort="high" -s read-only -C F:\codist_run12 -o F:\codist\dispatch\RUN12\codex-r<k>.md -`（分别输入 `review-task-r1.md`–`review-task-r4.md`）
- **r1**（`F:\codist\dispatch\RUN12\codex-r1.md`，退出码 `0`）：`fail`，外部 P0=1、作者侧 P1=4、P2=4、P3=2。
- **r2**（`F:\codist\dispatch\RUN12\codex-r2.md`，退出码 `0`）：作者侧 `fail`（P0=0、P1=2、P2=1、P3=0），整轮 `blocked`（含外部账本 P0=1）。
- **r3**（`F:\codist\dispatch\RUN12\codex-r3.md`，退出码 `0`）：作者侧 `fail`（P0=0、P1=1、P2=1、P3=0），整轮 `blocked`（含外部账本 P0=1）。
- **r4**（`F:\codist\dispatch\RUN12\codex-r4.md`，退出码 `0`）：**作者侧图纸与回执 `pass`（P0=0、P1=0、P2=0、P3=0）**；**整轮注册仍为 `blocked`（外部账本 P0=1、P1=0、P2=0、P3=0）**。确认 `W-25` 与图纸总述关闭，复算现稿 `drawing_hash = 216f3c7dc1e7fb154a5779767092b7636f91f488cc8f6fcdc91cef3ec1faa242` 与全部产物一致，纯检查 0 阻断、3 条 `W_E2E_COVERS_DECLARED`。

## 2. 改动清单

- 新增并修订：`F:\codist_run12\drawings\DRW-0001.md`（M1 `@7` 施工图纸草稿，UTF-8 无 BOM、LF，未签 `confirmation`，现稿 `drawing_hash = 216f3c7dc1e7fb154a5779767092b7636f91f488cc8f6fcdc91cef3ec1faa242`）
- 新增并同步：`F:\codist_run12\reviews\DRW-0001.rev1.placeholder.json`（`codist/placeholder@1` 评审占位债务，绑定现稿 `drawing_hash`）
- 新增：`F:\codist_run12\run\first-round.json`（首轮 `--stage list` 错误码聚合：`{"total": 1, "codes": {"E_SEGMENT_TAMPERED": 1}}`）
- 新增：`F:\codist_run12\run\calls\01-list.out.txt`、`F:\codist_run12\run\calls\02-ledger-verify.out.txt`（工具调用原始输出留存）
- 工具自动写入：`F:\codist_run12\run\gates.log`（由 `F:\codist_run12\tool\bin\codist.cmd` 自动追加 2 行）
- 更新（沙箱既有文件）：`F:\codist_run12\dispatch\DRW-0001\dry-run.md`（原残留 RUN11 自核记录，已更新为绑定现稿 `drawing_hash` 的作者只读自核记录，并明示不可替代独立干跑、非终审 pass、非开工许可）
- 已留存（派工回执目录）：`F:\codist\dispatch\RUN12\worker-report.md`、`F:\codist\dispatch\RUN12\receipt.md`、`F:\codist\dispatch\RUN12\review-task-r1.md`、`F:\codist\dispatch\RUN12\codex-r1.md`、`F:\codist\dispatch\RUN12\review-task-r2.md`、`F:\codist\dispatch\RUN12\codex-r2.md`、`F:\codist\dispatch\RUN12\review-task-r3.md`、`F:\codist\dispatch\RUN12\codex-r3.md`、`F:\codist\dispatch\RUN12\review-task-r4.md`、`F:\codist\dispatch\RUN12\codex-r4.md`
- **保护边界说明**：本轮未执行任何改写 `F:\codist_run12\ledger\`、`F:\codist_run12\prd\`、`F:\codist_run12\arch\`、`F:\codist_run12\tool\`、`F:\codist_run12\plugins\`、`F:\codist_run12\docs\` 的操作，当前无根 `src/`、`tests/` 与 `F:\codist_run12\drawings\REGISTRY.json`（注：沙箱未提供开跑前各受保护目录的全量哈希清单，现态检查只能确认未见改写痕迹，不能独立充当完整文件写入历史审计）。

## 3. 未能证明的事项

1. **官方门禁 `drawing check --stage list` 与 `full` 全链验证未完成**：因沙箱输入 `F:\codist_run12\ledger\current.jsonl` 损坏且 `HEAD.json` 指向 `last_seq: 5`，`drawing check` 在读账本阶段即以 `E_SEGMENT_TAMPERED` 短路退出。以下依赖账本的门均未通过官方命令行验证：账本版本唯一性、PRD/ARCH 账本四方核对、`check_arch_pin`、`check_impact_gate`、`register_check`、`full` 代签确认与注册落盘（`F:\codist_run12\drawings\REGISTRY.json` 未生成）。须由督导从可信输入恢复配套的账本段与 `HEAD.json`（不能仅去 BOM 或擅自丢弃第 5 条）后再跑正式门禁。
2. **M9 工具相对 RUN11 的新增门禁触发表现未能经官方端到端门禁实测**：前置账本损坏遮蔽了后续全部门禁。
3. **实现代码与 26 个 AC case 的真实执行未发生**：沙箱无根 `src/` 与 `tests/`，本轮不写实现代码与测试；`e2e.covers`、接线负例与 11 个拒绝码仅通过静态形式/闭集检查，实际行为与拒绝码留待施工与收口实跑证明。
4. **独立第三方图纸终审与无上下文独立 code worker 干跑未发生**：`F:\codist_run12\dispatch\DRW-0001\dry-run.md` 为作者自核记录，不能替代独立干跑；`reviews\DRW-0001.rev1.placeholder.json` 仅为评审债务占位，**不具备开工条件**。
