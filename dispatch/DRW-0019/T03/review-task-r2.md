# T03 只读评审任务（r2）

你是本仓的独立评审者。**只读**：不修改任何文件、不写账本、不跑测试套件。
可以读文件、跑 `rg`/`Select-String` 之类的检索命令。

这是**第二轮**：r1（`dispatch/DRW-0019/T03/codex-r1.md`，0/0/4/2）的 P1 与 P2 已修，
请先核对修复，再判是否还有新的 P0/P1/P2。

## r1 → 本轮修复对照

| r1 条目 | 修复 | 位置 | 新测试 |
|---|---|---|---|
| P1-1 读取失败被当空文件、可能覆盖用户内容 | 严格读：`_decode_rules` 对 `OSError` 与非法 UTF-8 返回 DRIFT/拒绝写；注入在任何写之前先阻塞；读回/写回改为 `read_bytes`/`write_bytes`，保留原文件行尾（CRLF 不被翻译） | `src/codist/doctor.py:114`、`:136`、`:303` | `RuleBlock.test_c11_invalid_utf8_file_is_refused_not_overwritten`、`test_c12_crlf_file_keeps_its_line_endings` |
| P1-2 遇到参数值/位置参数后停止扫描，漏掉后续非法开关 | `skill_commands` 整行扫完所有 `--flag`；子命令只认第一个 token；注释/连接符（`#`、`&&`、`|`、`;`、`>`）才终止 | `src/codist/doctor.py:484` | `SkillDrift.test_c8_flag_after_a_value_is_still_checked` |
| P1-3 开关按模块摊平，错误的子命令+开关组合能过 | 新增 `CommandSurface`：模块级开关 vs **按子命令**归属的开关；`prd register --strict` 判漂移 | `src/codist/doctor.py:522`、`:538`、`:650`、`:672` | `SkillDrift.test_c9_flag_is_bound_to_its_own_subcommand`、`test_c10_missing_required_subcommand_is_drift` |
| P2-1 出图片仍复制字段表/枚举/约束；自检与测试同源漏报 | `skills/codist-drawing/SKILL.md` 整篇重写：删掉字段表、JSON 示例、`kind` 枚举与硬规则清单，改为指向 `reqdiscuss/codist/DRAWING.draft.md`、`docs/DRAWING-CODES.md` 与校验器 `fix`；`_contract_offenders` 增加“字段枚举 / 契约字段示例 / 任务键表”三类形态 | `skills/codist-drawing/SKILL.md`、`src/codist/doctor.py:386`、`:706` | `SkillInventory.test_c11_contract_body_detector_catches_a_hand_written_sample`（手写反例）、`test_c12_real_slices_have_no_contract_patterns_independently`（测试自带独立正则） |
| P2-2 “字节一致”的部分证据比较的是归一化文本 | `RuleBlock.test_c7` 改 `read_bytes`；`run/receipt_facts.py` 改二进制捕获；`plan --stdout` 改为写原始 UTF-8 字节（此前 Windows 文本模式会把 LF 翻成 CRLF，`--stdout` 与 `--write` 产物不一致） | `tests/test_rules_injection.py`、`dispatch/DRW-0019/T03/run/receipt_facts.py`、`src/codist/plan.py:147` | `ProgressReport.test_c5b_stdout_is_the_same_bytes_as_the_written_file`（subprocess 级字节比对） |

另外：`RuleCheck.test_c8`（块正文被改但元数据不变 → STALE）、`test_c9`（标记不成对 →
DRIFT `E_BLOCK_MISSING`）把四态的边角补上了。

证据已按新代码全部重跑：`run/gates.log` 的 27 行（15 条 §七 + 12 条步骤）都是本轮文件；
修 r1 之前的日志留在 `run/gates.pre-r1-fix.log`（不改写、不删除）。全量 `Ran 2704 tests / OK`。

## 需要你裁决的一条（r1 P1-4）

r1 的 P1-4（三个 red 探针“由无条件失败制造”）与**已注册图纸的固定合同**直接冲突：

- `drawings/DRW-0019.md` rev4 T03 `steps[].run.expect_exit` 对 C-01/C-05/C-10 写死为 **1**，
  `expect` 文案是“规则块判定尚未实现 / 复算结果与文件一致（尚未交付）/ SKILL_DRIFT
  （尚未实现）”；派工 prompt §七写死“02/03/04 三个 red 探针按图 **exit 1**”，督导按此验收。
- 这三个能力已经实现并有 green 测试（C-02/C-06/C-11 全绿）。实现存在后，“真实失败”
  不再可能；能让这三条命令退 1 的只剩“实质断言 + 按图写死的 red 收据失败”。
- T01 的 r2 评审接受同一形状（`tests/review_debt/open_p2.py` / `closure_gate.py`）并以
  0/0/0 通过。

我按硬规矩 7 写了 `dispatch/DRW-0019/T03/propose.md`：**propose(continue)**，并列出
“接受 T01 合同”（A）与“改图纸 rev5 的 red 合同”（B，需要督导改图）两个选项。

请对这条给出二选一的处置：

- 认为 A 可接受 → 归 **P3（记录）**，并在结论里写明“red 探针是施工前证据形状”；
- 认为必须改 → 请给出一条**同时满足**「图里 `expect_exit=1`」与「不是无条件失败」的具体改法
  （改哪一行、改成什么），我按它改；只说“移除人为失败”会让 02/03/04 变成 exit 0，
  直接违反图与派工合同，我不能这么改。

## 其余请复核的点（与 r1 同）

1. 规则文件判断不了时阻塞而不是默认 AGENTS.md（`select_rule_file` / `inject_rules`）；
2. 重复注入是否真的不留第二份；
3. 过期块是否报过期而不是静默使用（含正文被改、标记不成对）；
4. `plan --check` 是否逐字节、是否取墙钟、是否可能写 PROGRESS；
5. `--skills` 的漂移判据是否真判 skill→工具，且不误报真命令；
6. 五片 skill 与路由的行数 / 无契约正文 / 一次一片；
7. 人工 AC 的骨架是否只是骨架（`dispatch/M6/manual.jsonl` 四条 `status=open`）；
8. 能力表只追加没删改、冻结摘要与计数显式更新。

顺带：`run/gates.log` 的 `out=`/`sha256=` 与 `run/` 文件是否对得上（抽样两三条即可）；
三个负例首行码是否仍是 `E_FIELD_MISSING` / `E_DOC_BOM` / `E_FIELD_OUT_OF_RANGE`。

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

没有问题的档写“无”。每条 finding 必须能落到 `file:line` 或一条可复跑的命令。
