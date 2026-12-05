# T03 只读评审任务（r1）

你是本仓的独立评审者。**只读**：不修改任何文件、不写账本、不跑测试套件（`unittest` /
`pytest` 会挂死或产生副作用）。可以读文件、跑 `rg`/`Select-String` 之类的检索命令。

## 被评对象

- 图纸：`drawings/DRW-0019.md` **rev4** 的 `T03`（AC-40 / AC-41 / AC-42 / AC-43 / AC-46 /
  AC-47 / AC-48；REQ-29 / REQ-30 / REQ-31 / REQ-33）。§4.1 的 EP-05 / EP-06 / EP-07 与
  §4.2 的 W-06 / W-07 / W-08 是入口与负例合同；§7 写明 `E_RULE_STALE` / `E_SKILL_DRIFT`
  等四个领域码**没有登记**。
- 施工收据：`dispatch/DRW-0019/T03/receipt.md`（逐条改动 → `file:line` → 依据、12 条步骤
  证据、6 条活证据、规则四态、两次生成字节对照、能力表追加）。
- 证据目录：`dispatch/DRW-0019/T03/run/`（`01..15-*.out`、`C-01..C-12.out`、`gates.log`）。
- prompt 与派工基线：`dispatch/DRW-0019/T03/prompt.md`、`run/baseline.md`。

## 请逐条判断（每条给 P0–P3 与 `file:line` 证据）

1. **规则文件判断不了时是否阻塞而不是默认 AGENTS.md**：读 `src/codist/doctor.py` 的
   `RULE_CANDIDATES` / `select_rule_file` / `inject_rules`，以及
   `tests/test_rules_injection.py::RuleBlock.test_c2`、`test_c3`、`test_c10`。四个候选都在吗？
   零候选与多候选且都无块时，返回值与异常是否真的“问人”而不是悄悄挑一个？有没有任何路径
   会新建 `AGENTS.md`？
2. **重复注入是否真的不留第二份**：`inject_rules` 的替换/追加分支与
   `RuleBlock.test_c7`；两次注入后 `RULES_BEGIN` 计数、字节是否相同；多份块（DRIFT）是否
   拒绝而不是合并。
3. **过期块是否报过期而不是静默使用**：`classify_rules_text` 的判据顺序；版本相同但 digest
   不符、digest 相符但正文被改，是否都是 `STALE`；`codist.rules check` 对 STALE 的退出码；
   `RuleCheck` 的四态覆盖是否真的四条互不相同（不是同一条换个名字）。
4. **`plan --check` 是否逐字节、是否取墙钟、是否可能写 PROGRESS**：`src/codist/plan.py` 的
   `_encoding_status` / `check_progress` / `main`；比较用的是 `bytes` 还是 `str`；有没有
   `datetime` / `time` 调用；`--check` 路径是否只读（对比 `--write` 分支）；BOM 与代码围栏
   是否在派生之前被拒；`tests/test_plan_report.py::StaleReport` 是否真的改了账本事实。
5. **`--skills` 的漂移判据是否真判 skill→工具**：`skill_commands` 的解析（行内反引号、
   fenced 代码块、子命令/开关/位置参数）、`_static_surface` 与 `_tool_surface` 的来源，
   `SkillDrift.test_c1..c4`。它会不会把真实存在的命令误判成漂移（例如 `arch check`、
   `milestones confirm`）？会不会把不存在的命令放行（例如只有一个未枚举的模块名）？
6. **五片 skill 与路由的行数 / 无契约正文 / 一次一片**：读 `skills/codist-*/SKILL.md`；
   行数是否 ≤200（路由 ≤50）；有没有把码表、字段表或 `schema` 机器块抄进片里；
   每片是否写明“一次只加载一片”；`tests/test_skills_inventory.py::SkillInventory` 的断言
   是否与 `check_skills` 的实现一一对应（不是测试自说自话）。
7. **人工 AC 的骨架是否只是骨架**：`dispatch/M6/manual.jsonl` 是否四条 `status=open`、
   `by`/`at`/`evidence` 为空；收据 / 测试 / `report.md` 有没有任何地方把 AC-40 / AC-43 /
   AC-46 / AC-47 写成“已通过”。
8. **能力表只追加没删改、冻结摘要与计数显式更新**：对比
   `docs/capability-baseline.json` 的新增 7 条与既有 359 条（旧条目是否逐字未动）；
   `ratchet.total`；`tests/test_code_capability_trace.py` 的 `FROZEN_BASELINE_DIGEST`；
   `tests/test_capability_claim_binding.py` 的计数。新增能力的 `claimed_by` 是否指向真实
   REQ/AC（AC-40 / AC-41 / AC-48 确实在 `prd/PRD-0001.md` 里且被 REQ acceptance 覆盖）。

## 还要顺带判的三件事

- **不伪造证据**：`run/gates.log` 的 `out=`/`sha256=` 是否与 `run/` 里的文件对得上
  （逐条 `sha256` 复算可只算两三条抽样）；三个负例的首行码是否与图 §4.2 一致
  （`E_FIELD_MISSING` / `E_DOC_BOM` / `E_FIELD_OUT_OF_RANGE`）。
- **没碰禁区**：收据 §10 声称没改 `prd/` `arch/` `drawings/` `ledger/` `reviews/`
  `reqdiscuss/`，`docs/PROGRESS.md` 未动。用检索抽查有没有越界改动（例如新文件落在这些目录）。
- **没把测试伪装成产品面**：EP-05 / EP-06 / EP-07 是否都是真 CLI（`py -m codist.rules check`
  等），没有拿 `-m unittest` 当入口。

## 输出格式

```
结论：pass | pass-with-notes | fail
P0: <n> / P1: <n> / P2: <n> / P3: <n>

## P0（阻断，必须修）
- <file:line> <问题> <为什么是 P0> <怎么改>

## P1
## P2
## P3（记录，不阻断）
```

没有问题的档写“无”。每条 finding 必须能落到 `file:line` 或一条可复跑的命令；
“建议补文档”“可以更清晰”这类没有判据的条目归 P3。
