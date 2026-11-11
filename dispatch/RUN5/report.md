# RUN5：@7 图纸单段复跑（2026-11-11）

## 结论

1. **不需要翻闸就能验 `@7`**：注册门是“下限”不是上限，`@6` 与 `@7` 现在都能首次注册
   （探针 `evidence/register-gate-probe.txt`：`@5` → `E_CHECK_MISSING`；`@6` / `@7` → 无 finding）。
   run4 里七条规则空转的根因是**04 提示词写死了 `"schema": "codist/drawing@6"`**，不是闸。
2. **七条规则在真实冷启动图上不可直接执行**：一份 8 任务 / 89 步 / 43 交付物、四条新规则零 finding 的
   `@7` 图纸，被另外**两条**规则判死——`E_CREATED_COVERAGE` 79 条、`E_TECH_SUBSET` 143 条。
3. 因此现在把 `MIN_REGISTERABLE_SCHEMA` 改成 7 没有意义：它只会把所有新图挡在 79+143 条墙外；
   要改的是 REQ-120 / REQ-121 的判据语义，属于 M6 设计，不是一行常量。

## 方法

- 沙箱 `E:\codist_run5` 由 run4 的 **seq1–4 前缀**派生：`prd/`、`arch/`、`docs/plan.milestones.json`
  与 run4 字节一致；账本截到 4 条后 `ledger verify --full` exit 0；工具 86 个文件、tree hash
  `0e77f0cf…` 与 run4 完全相同（`evidence/00-freeze-run5.txt`）。
- **唯一变量**：图纸 schema `@7` + 04 提示词与 skill 里的字段要求（每步 `do`/`intent`/`expect`，
  交付物 `produces` 或 `infrastructure`，见 `patches/04-variable.md`）；插件版本 0.4.1 仅作文档标记。
- agent：`codex exec -m gpt-6.1-sol -c model_reasoning_effort=high`，提示词明确“本轮不写实现代码”。
- 构建顺序：`build5.ps1`（robocopy + 调 `patch.py`）→ `patch.py`（截账本、清图、删 05 段产物、
  改提示词/skill、算冻结）。
- **第一次构建有污染**：把 run4 第 5 段（评审）的 `PRD-0001.rev1.review.json` 等带进了前缀，
  多出 135 条与图纸无关的 finding。已删除这些产物（`patch.py::strip_post_phase04`）并重跑；
  两次运行都在同一处阻塞，结论不受影响。污染版输出保留为 `evidence/check-contaminated-@7.txt`。

## 结果

| 项 | 数值 |
|---|---|
| 门禁调用 / 非零 | **3 / 2**（list 一次、full 一次，均 exit 2） |
| 图纸 | `@7`，8 任务 / 89 步 / 17 接线 / 5 入口 / 10 REQ / 13 AC |
| 步骤 | 89 步全有 `do`、`expect`；`intent` = red 31 / green 58 |
| 交付物 | 43 个：`produces` 41 + `infrastructure` 2 |
| 新规则 finding | `E_STEP_INTENT` 0、`E_DELIVERABLE_INDEX` 0、`E_WIRING_UNREACHABLE` 0、`E_TRIGGER_UNKNOWN` 0 |
| 阻塞 finding | `E_CREATED_COVERAGE` **79**、`E_TECH_SUBSET` **143**、`W_ORDER_DECLARED_ONLY` 14（警告） |
| 注册 | 未注册（`REGISTRY.json` entries 空，账本仍为 seq1–4） |

命令与完整输出：`evidence/check-clean-@7.txt`（472 行）、`evidence/blocked.md`（agent 自述 + 原始输出）。

## 两条规则缺陷

### 1. `E_TECH_SUBSET`：把 `do` 里的普通英文词当技术选型

143 条里 21 个不同的词，全是散文里的常见词：`current` 18、`index` 12、`confirmed_at` 10、
`seq` 10、`last_hash` 10、`system.recovered` 10、`confirmation` 8、`snapshot` 8、`payload` 7、
`valid` 5、`sha256` 4、`show` 4、`join` 4、`table` 4、`closed` 4、`e2e` 4、`corrupt` 4……
（逐条见 `evidence/check-clean-@7.txt`）。

成因是判据口径：`check_tech_subset` 从 `do`/`expect` 文本抽“拉丁词”再去比对 ARCH 的技术选型；
`@6` 图没有 `do`，这条规则在 run4 里从未被喂过散文，`@7` 一上就必然触发。任何用自然语言写
“这一步做什么”的图纸都会中招，属**规则设计缺陷**，不是 agent 写错。

### 2. `E_CREATED_COVERAGE`：本图自己创建的测试文件里的方法，也要求 AST 已存在

79 条全是同一句：`被引用的测试方法 X 无法证明：<tests 路径> 不存在`。`tests/red/t01/canonical.py`
与本图 `declarations.created` 里的路径都覆盖了，仍然被拒——因为 `check_created_coverage` 在
`target.is_file()` 为假时直接报错，`created` 覆盖不能豁免方法级判据。

冷启动第 4 段的定义就是“实现之前先出图”，此时 `tests/` 必然不存在；而 `unittest` 的常规写法就是
点名方法。两者互斥：**要么不点名方法（证据变弱），要么永远过不了**。这是 @7 在冷启动链上的
结构性阻塞，不是可绕过的写法问题。

## 对“能不能在 M6 正式开工前先翻闸、再直接实验”的回答

- **翻闸：不要。** ① 实验不需要它（`@7` 已可注册）；② 翻闸只影响 `@6` 首次注册，会让
  16 个测试文件、27 处 `@6` 字面量的夹具全变红，与 M6 的 REQ 改动叠加后要迁两遍；
  ③ 真正挡路的是上面两条规则，翻闸只会让“每张新图必失败”成为常态。
- **04 复跑：已经做了，而且不需要翻闸。** run4 的空转是我的提示词写死 `@6` 造成的，
  这次只改提示词与 skill，工具一行没动。
- **推广 @7：先改语义再推广。** 两个方向（M6 决策项）：
  1. 技术选型只认**显式声明**（图纸 `tech` 字段或任务 `declarations.tech`），停止扫描散文；
  2. `created` 覆盖的测试文件，方法级 AST 判据只对**已存在文件**执行；对将由本图创建的文件，
     用 `expected`/case 绑定替代 AST（或在实现阶段的门里再判）。

## 证据

- `evidence/00-freeze-run5.txt`：工具/插件/docs 的 tree hash 与派生说明
- `evidence/register-gate-probe.txt`：`@5` / `@6` / `@7` 的注册门探针
- `evidence/check-clean-@7.txt`：干净前缀下 `drawing check` 的完整 472 行输出
- `evidence/check-contaminated-@7.txt`：污染前缀下的对照（多出 135 条无关 finding）
- `evidence/drawing-shape.txt`：`do`/`intent`/`expect`/`produces`/`infrastructure` 统计
- `evidence/blocked.md`：agent 的停止依据自述
- 构建脚本：`build5.ps1`、`patch.py`；分析：`analyze.py`、`shape.py`
