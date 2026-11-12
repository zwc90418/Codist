# 任务 R2：DRW-0016 rev2（@7 迁移 + 认领 REQ-127…139）

仓库 `F:\codist`，HEAD `b2f0d8e`。M6 的图纸 `drawings/DRW-0016.md` 是 rev1：`codist/drawing@6`、
pin PRD rev28 / ARCH rev14、只认领 REQ-108…116（9 条）。而 `docs/plan.milestones.json` 把 M6 的
REQ-127…139（13 条，AC-152…164）也划给 M6——那 13 条是**评审工具本体**（`codist.review` 入口、
报告 @2 契约与三轴、输入绑定与 stale、四类制品评审、P0–P3 门、argue 与争议三段、历史与债）。
所以 M6 现在派不了工：rev1 的范围不够，pin 也旧了。

本轮只做一件事：**写出 rev2 候选图纸，并用 `amend --reason scope` 注册它**。

## 候选图纸

文件：`drawings/DRW-0016.rev2.md`（正文 + 一个 `codist-drawing` 机器块，`revision: 2`）。

硬约束：

1. **`schema` 必须是 `codist/drawing@7`**：T03 之后，任何未注册的 `(id, rev)` 用 @6 首次注册
   都会被 `E_CHECK_MISSING /schema` 拒。@7 的判据在 `docs/DRAWING-CODES.md` §8.21（六条）与
   §8.22（本轮新加的三条，见下），先读表再动笔。
2. **pin 换成当前注册事实**：PRD-0001 rev30、ARCH-0001 rev16，rev 与 hash 从
   `prd/REGISTRY.json` 与 `arch/ARCH-0001.md` 的注册产物取，不凭记忆。
3. **scope**：`req_refs` = 原来 9 条（REQ-108…116）+ REQ-127…139（共 22 条）；
   `ac_refs` = 原来 9 条（AC-132…140）+ AC-152…164（共 22 条）。**不要**认领
   REQ-15/18/19/29/30/31/33/57 这 8 条横切合同（它们由各自里程碑证明）；在图纸正文开头用
   一段说明写清这个取舍，并把同一句话写进报告。
4. **T01–T06 语义不要改**（它们已经在 rev1 里被审过，是 M6 的既有合同），只做 @7 所必需的改造：
   每步补 `do` / `intent` / `expect`（`run` 保留），交付物按 `produces{kind,ref}` 或
   `infrastructure{owner,reason}` 二选一，`created` 覆盖每个 `tests/` 交付物。
5. **新增 T07–T12**，按这条切分（每条 AC 只能被一个任务整条认领）：

   | 任务 | 认领 | 做什么 |
   |---|---|---|
   | T07 | REQ-127 / AC-152 | `codist.review` 唯一入口（run/check/status/request/tick/argue/waive）+ type 闭集 + 能力表 |
   | T08 | REQ-128、REQ-130 / AC-153、AC-155 | 报告三轴（type/mode/stage 由机器算）+ `codist/review@2` 契约（≤64 KB、≤40 findings、≤600 字、稳定排序、逐字节可复现） |
   | T09 | REQ-129 / AC-154 | 报告绑定制品字节/上游 pin/rubric/材料哈希 + coverage + 制品变动即 stale |
   | T10 | REQ-132、REQ-133 / AC-157、AC-158 | PRD 评审：baseline 六问固定码 + delta 档位与合法出口 |
   | T11 | REQ-134、REQ-135、REQ-136 / AC-159…161 | ARCH 双线（macro/micro）+ 里程碑四反模式 + 图纸四问（weak/unverifiable 要给替代验证） |
   | T12 | REQ-131、REQ-137、REQ-138、REQ-139 / AC-156、AC-162…164 | P0–P3 门与收口债 + argue 事件 + 争议三段（机械筛→督导判→仍反驳才问人）+ 历史记录只读与债 |

   T07 是 `entry`（或保持 rev1 的 entry 并在 `depends_on` 里让新任务挂到入口下游，
   保证 `E_ENTRY_UNREACHABLE` 不出现）。

6. **@7 的三条新判据必须满足**（本轮刚加的，`docs/DRAWING-CODES.md` §8.22）：
   - `E_STEP_RED_NOT_TEST`：red 步的 `run.cmd` 必须是 `-m unittest ...` 或 `tests/` 探针，
     `expect` 必须含 `AssertionError` / `assert` / `self.assert` / `test_*`；
   - `E_WIRING_NO_NEGATIVE_CODE` / `E_WIRING_NEGATIVE_CODE_UNKNOWN`：每条 wiring 的
     `negative` 要写 `error_code`（必须在 `DRAWING_CODES` 闭集里）；`W_WIRING_NEGATIVE_REUSED`
     是 warning，能换输入就换；
   - `E_AC_CASE_UNPROVEN` / `E_STEP_CASE_UNKNOWN`：每个被认领 AC 的每个 `cases[].id` 至少被
     本任务某一步的 `expect` 以 `AC-152/c1` 形式点名；点错会报 unknown。

7. 其余 @7 规则照旧：`E_CREATED_COVERAGE`（`created` 覆盖）、`E_TECH_SUBSET`（只认显式
   `tech`，散文里的英文词不算）、`E_WIRING_UNREACHABLE`、`E_TRIGGER_UNKNOWN`、
   `E_ORDER_DECLARED_ONLY`（warning）。

## 注册前要准备的产物

1. `dispatch/DRW-0016/dry-run.md`：作者自检记录，必须绑定 rev2 与 `drawing_hash` 前 8 位
   （`E_DRY_RUN_OPEN` 会查）；
2. `reviews/DRW-0016.rev2.placeholder.json`：用仓库现成函数生成，别手写
   （`py -c "from codist import review_placeholder; ..."`，参考 `dispatch/M6/drw18_placeholder.py`）；
3. 机器块里的 `confirmation`：`by` 写 `agent`，`drawing_hash` 用
   `codist.drawing_schema.drawing_hash(block)` 重算后填入（先写内容、再算 hash、再回填，
   反复到 `--stage list` 通过为止）。

## 流程（按顺序，不要跳）

```bat
py -m codist.drawing check drawings/DRW-0016.rev2.md --stage list   # 反复修到 pass
py -m codist.drawing check drawings/DRW-0016.rev2.md --stage full   # 这一步会写注册产物
py -m codist.drawing amend drawings/DRW-0016.rev2.md --reason scope --of 1
```

- `--stage full` 与 `amend` **只能在其中一步写盘**：先跑 `full`，它会落 `drawings/DRW-0016.rev2.json`
  与 `drawing.validated`；`amend` 再把 scope 变更留痕（若 amend 报“已注册”，说明 full 已经完成
  注册，按 amend 的提示做即可）。**任何一步失败就停**，把错误码与判据写进报告，不要手改账本或注册表。
- 授权：`arch/grants/GRANT-M5C-M6-2026-11-12.json` 已覆盖 `DRW-0016`（REQ-98 通道④），
  影响面 hold 不会挡这一张图；时间窗口到 2026-11-30。

## 边界

- 只写：`drawings/DRW-0016.rev2.md`、`dispatch/DRW-0016/dry-run.md`、
  `reviews/DRW-0016.rev2.placeholder.json`；注册产物由工具写。
- 不改 `drawings/DRW-0016.md`（rev1 原件）、其它图纸、`src/`、`tests/`、`prd/`、`arch/`、`ledger/`、
  计划文件。
- 不要派工、不要收口、不要 `git commit`。
- 图纸正文（机器块之外）要跟着改：标题、范围说明、任务表、pin 说明、`@7` 新判据的注记；
  不要留下 rev1 的旧说法（例如“rev2 候选”“pin 必须换 rev27/rev13”这类过时句子）。

## 证据与交付

```bat
py -m codist.drawing check drawings/DRW-0016.rev2.md --stage list
py -m codist.drawing check drawings/DRW-0016.rev2.md
py -m codist.drawing check drawings/DRW-0016.md          # rev1 必须仍 pass
py -m codist.impact status                                # 授权仍有效
py -m unittest discover -s tests -t .                     # 基线 2530，不许新增失败
```

- 收据 `dispatch/DRW-0016/rev2/receipt.md`：结论先行、逐条命令 + 退出码、22 条 AC 的认领表
  （AC → 任务）、新增 6 个任务的任务表、`drawing_hash`、评审占位与 dry-run 的绑定值、
  未能证明的事项；
- 报告 `dispatch/DRW-0016/rev2/report.md`：`STATUS: done` 开头，≤1 屏：rev2 是否注册、
  hash、任务数/步数/AC 数/case 覆盖数、全量条数与失败数、8 条横切合同不认领的决定。

## 自评审

codex 只读评审一到两轮（评审者**不许跑测试套件**）：

```bat
Get-Content <review-prompt> -Raw -Encoding UTF8 | codex exec -m gpt-6-astra -c model_reasoning_effort="high" -s read-only -C F:\codist -o dispatch/DRW-0016/rev2/codex-r1.md -
```

题目：① 22 条 AC 是否各有且仅有一个认领任务、每个 case 是否都被本任务某步点名；
② T01–T06 的语义有没有被悄悄改掉；③ 新任务 T07–T12 是否真的能解决那 13 条 REQ（不是把 REQ
名字抄进 traces 就算）；④ red/负例/error_code 是否是真证据而不是形式凑数；⑤ 有没有为过门删断言、
把 manual 兜底当证明。P0/P1/P2 修完复审（`codex-r2.md`），P3 记下。
