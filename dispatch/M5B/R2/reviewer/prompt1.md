# 评审任务：DRW-0017 / M5B R2 施工轮（第 1 轮）

你是独立评审（codex，模型 `gpt-6-astra`，reasoning high）。只读仓库、只写两个评审产物；
**不要改任何代码、测试、图纸、账本、文档**。

仓库根：`F:\codist`（当前工作树有未提交施工改动；基线提交 `d1154df`）。

## 1 先读这些

1. `drawings/DRW-0017.md` —— 施工合同（7 REQ / 7 AC / 35 条 case 的类名与方法名）
2. `prd/PRD-0001.md` 的 **REQ-117…123** 与 **AC-142…148** —— 判据唯一权威
3. `dispatch/M5B/PLAN.md`（R2 范围、生效点）
4. `dispatch/M5B/R2/T01/prompt.md`（给 worker 的原始指令）
5. `dispatch/M5B/R2/T01/decision1.md`（督导裁决：@6 过渡注册口 + 授权扩围）
6. `dispatch/M5B/R2/T01/receipt.md`（施工收据，含 C-01…C-11 与全量 2457 OK）
7. `git diff d1154df -- src/ docs/ tests/` 与未跟踪文件 `tests/test_m5b_checks.py`、
   `dispatch/M5B/R2/T01/*`

## 2 判什么（逐条给结论与证据）

### A 需求语义（最重要）

对 REQ-117…123 每一条，回答：实现是否真的实现了 REQ 的**每一句**？特别是：

- REQ-117：每步 `do`/`intent(red|green)`/`expect`；**red 必须给出负例**，且 `expect` 点名真实
  调用边；green 的 `expect` 可观察；判定不了要拒。worker 的口径是否把“负例”“可观察”
  偷换成更弱的东西？
- REQ-119：交付物必须有 `produces` 或 `infrastructure{owner,reason}`，且索引指向本图真实存在
  的符号/路径；空名/无名/不存在要拒。
- REQ-120：只认 `created`；更晚任务创建要拒；无创建且文件不存在要拒；`authority_of` 不算创建；
  **测试方法必须按 AST 真实存在**；同任务内不判步骤先后；“后续任务补齐”不算覆盖。
- REQ-121：未登记库/方案拒；`technology[].decision` 字符串或 `build_buy[].chosen.id` 命中即过；
  同一能力两种实现拒；架构改过并留下决定记录后过。检查实现是否用“反引号标识符”扫描，
  是否会把 `unittest`、`json`、`pathlib` 之类标准库/测试命令误判成未登记技术选型；给出具体反例。
- REQ-122：每个声明节点由**某个入口经至少一条边**到达（入口自身不计）；每个入口至少一条出边；
  不在 entrypoints/modules 的节点拒；多入口共用首边按各自 BFS 判。
- REQ-123：`touches` 闭集；模块名等闭集外词拒；空允许；**语义判断（改动面是否匹配、
  是否照抄）归评审，不归本条**——实现有没有越界去判语义？
- REQ-118：组件 `req_refs` 缺失/未知 REQ 拒；无组件承载的 REQ 报 warning 并点名；
  只写在正文表格不算。**注册路径与 `arch check` 是否都真的调用？** 已注册 rev15 是否回扫？

### B 生效点与诚实性

- 六条规则是否只在 `@7` 判？@1–@6 是否真的 0 新 finding（不是靠测试不过就跳过）？
- `@6` 仍是可注册的过渡口（`MIN_REGISTERABLE_SCHEMA=6`）：这是督导裁决，允许；但要看
  注释/文档是否如实说明“M6 起改 7”，有没有把它伪装成“已经强制 @7”。
- ARCH 规则是否只对未注册新版本生效；`W_ARCH_REQ_UNCOVERED` 是否真的只是 warning，
  `arch check` 退出码是否按 `is_blocking` 判。
- 有没有 `skipTest`、空断言、`try/except` 吞失败、把 warning 当 block、把 block 降级。

### C 测试质量

35 条 AC case 的类名/方法名是否逐字一致；每条是否真的测它名字描述的行为（拒要断言拒，
过要断言过），断言是否带 code+path；至少一条是否走真实入口（`validate_machine`/`check_file`/
`arch_register`），而不是只调 helper；`Legacy` 是否真的遍历 16 张已注册图且证明“0 来自生效点”。

### D 范围与收据

- 是否只改了被授权的文件（5 个 src + 1 个测试 + 授权扩围清单）？有没有偷偷改 PRD/ARCH/
  图纸/账本/评审/reqdiscuss？
- 收据里的命令、退出码、全量 2457 OK 是否与 `dispatch/M5B/R2/T01/*.log` 对得上？
- `docs/DRAWING-CODES.md` 的六行是否与 `drawing_codes.terminal_rows()` 逐字一致；
  `docs/capability-baseline.json` 的六条认领与 `ratchet.total` 是否自洽。

## 3 输出（只写这两个文件）

1. `reviews/DRW-0017.rev1.review.r1.json`，形状：

```json
{
  "schema": "codist/review@1",
  "artifact": {"kind": "drawing", "id": "DRW-0017", "rev": 1,
               "hash": "fb9ca2444421746df4b1ebfe6677b6779ffac50aee652dd12acbcd83dcf6af9c"},
  "reviewer": {"model": "gpt-6-astra", "effort": "high", "independent": true},
  "at": "<ISO-8601 带时区>",
  "conclusion": "pass" | "fail",
  "counts": {"p0": 0, "p1": 0, "p2": 0, "p3": 0},
  "findings": [
    {"id": "RV-01", "severity": "p0|p1|p2|p3", "path": "src/codist/x.py:123",
     "requirement": "REQ-117", "summary": "一句话", "evidence": "为什么成立/复现命令"}
  ],
  "verdict_reason": "为什么 pass/fail"
}
```

2. `reviews/DRW-0017.rev1.review.r1.md`：人读摘要（结论先行，p0/p1 逐条列，p2 给 owner/到期）。

## 4 口径

- **p0**：能让规则假绿/漏判、或伪造证据；**p1**：REQ 某句没实现、或实现成更弱的判据；
  **p2**：边界/错误码/文案/测试覆盖不足；**p3**：风格与建议。
- 只有 p0/p1 存在时 `conclusion=fail`；p2 必须给 owner 与到期（否则也算 fail）。
- 不确定就写“判不了 + 缺什么证据”，不要猜。
- 不要改代码；不要 commit；不要碰 `ledger/`。
