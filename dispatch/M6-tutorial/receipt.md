# M6-tutorial 收据（receipt）

对应 `dispatch/M6-tutorial/report.md`。本轮为 fix-only：只改 skill 教程、派工模板与自检测试。

## 1 写入的文件清单

| 文件 | 类型 | 说明 |
|---|---|---|
| `skills/codist-flow/SKILL.md` | 修改 | 教程 4 处修正 + 2 处新增小节 |
| `tests/test_skill_tutorial_matches_tool.py` | 新建 | 26 条防漂移测试 |
| `docs/DISPATCH-TEMPLATE.md` | 新建 | 派工 prompt 模板 + 硬规矩 3/4 + 可验收事实清单 |
| `AGENTS.md` | 修改 | 第 101 行加模板指针（1 行） |
| `dispatch/M6-tutorial/*` | 新建 | 评审题目与 codex 原文 r1–r5、report、本收据、四个日志 |

没有写 `prd/`、`arch/`、`drawings/`、`ledger/`、`reviews/`；没有 Git；没有实现代码改动。

## 2 逐条改动与实现依据

### 2.1 `skills/codist-flow/SKILL.md`

| 行 | 改动 | 实现依据 |
|---|---|---|
| 123-125 | 总则：每条判据后的 `E_*` / § 是工具实际会报的；没码的句子是写作建议，不是门禁保证 | `src/codist/drawing_codes.py` 的 `DRAWING_CODES`；`docs/DRAWING-CODES.md` |
| 129-144 | 必写字段 1–8 每条补码/§（`E_SCOPE_EMPTY`、`E_ARCH_*`、`E_DEPENDS_*`、`E_DELIVERABLE_INDEX`、`E_STEP_INTENT`、`E_DONE_WHEN_NO_FAIL`、`E_ENTRYPOINT_NO_E2E` 等） | 码表 §8.1/8.3/8.4/8.5/8.6/8.7/8.8/8.21 |
| 144 | `E_ARCH_STALE`：pin 与最新版本语义内容相同（回滚）不报；内容不同才看生效点 + 影响面（`none` 不触发 / `minor` 受影响集合 / `major` 未完工图） | `src/codist/drawing_arch_pin.py:199-234`（`_stale_applies`、`_same_content:215`） |
| 146-169 | 新增 `resolution_by` 节：多跳必须有序数组、单跳字符串兼容；首次触达顺序、去重、排除 `created_by`、八跳（`MAX_RESOLUTION_HOPS = 8`）、无环；覆盖优先于排序（漏跳 `E_ENTRY_CROSS_AUTHORITY`、凑数/换序 `E_RESOLUTION_ORDER`、形状/重复/未知/成环 `E_RESOLUTION_CHAIN`）；引用形式可省略但填了就判 | `src/codist/entry_authority.py:22-23,92-104,118-150,157-257`；`src/codist/drawing_schema.py:462-478`；`src/codist/drawing_selfproof.py:1549-1560` |
| 179 | `consumes` / `produces` 可省略；**空数组报 `E_FIELD_OUT_OF_RANGE`**（"没有产物就删掉这个键"） | `src/codist/drawing_artifact.py:117-124` |
| 180-185 | 每个消费事实只需一个可用生产者；同任务按 `steps[].n`（`produces[].step` 严格早于消费步，同一步不算证据）；跨任务只看 `depends_on` 传递闭包（`E_CONSUME_OUTSIDE_DEPENDENCY`），同任务缺证据是 `E_STEP_CONSUMES_BEFORE_PRODUCE`；`prerequisite` 不扩展闭包；显式无生产者 `E_ARTIFACT_UNPRODUCED`、派生消费无声；`not_consumed` 只豁免无人消费（warning），不豁免未生产/顺序/REQ 回指 | `src/codist/drawing_artifact.py:181-191,375-459,462-502`；`src/codist/drawing_selfproof.py:1788-1805` |
| 188-204 | red/green 示例：`expect` 点名 `entrypoint:EP-01` + `AC-149/c2`，red 带 `AssertionError`、`-m unittest`、`expect_exit 1`；green 同一条命令 `expect_exit 0`；说明入口 `invoke` 必须同一条边，red 点名不到边报 `E_STEP_INTENT`，CLI 负例报 `E_STEP_RED_NOT_TEST` | `src/codist/drawing_checks.py:404-442,484-500,510-520` |
| 299-307 | `created` 三条例外：① 创建不得晚于引用（`:1148-1155`）② 已声明且工作树存在的既有文件免 `created`（`:1073-1087,1156-1162`），用 `infrastructure{owner,reason}` 登记 ③ 已声明未创建文件的方法级 AST 暂缓（`:1163-1173`）；并补 `E_TRIGGER_UNKNOWN`、`E_DELIVERABLE_INDEX`、`E_CMD_NOT_PORTABLE`、`E_AC_NOT_EXECUTED` 的码 | `src/codist/drawing_checks.py:1073-1087,1120-1202`；码表 §8.21/8.7/8.16 |

### 2.2 `tests/test_skill_tutorial_matches_tool.py`（26 条）

只读文本 + 常量，另用纯函数 `_check_step_intent` 跑示例（不调用 CLI、不跑 `drawing check`）：

- `RedGreenExampleTest`（9 条）：解析 `正例（red + green` 后的 JSON；red `expect` 含 `AssertionError`、`entrypoint:EP-01`、`AC-149/c2`；green 同命令且 exit 0；两步入口集合相同且都在夹具声明里；示例过真实检查器；去掉入口点名 / 换 CLI 命令两条变异必须红；正文引用 `E_STEP_INTENT`。
- `ConsumesTutorialTest`（6 条）：禁止「可为空数组」等 5 种旧措辞；`E_FIELD_OUT_OF_RANGE` 文案与 `drawing_artifact` 原文一致；两个闭包码在 `DRAWING_CODES` 且各归同任务/跨任务段落；「一个可用生产者」与「步骤编号不修复跨任务」在文中；`not_consumed` 的三个「不豁免」必须同句；派生消费被提到。
- `ResolutionByTutorialTest`（7 条）：首次触达/去重/`created_by`/无环；单跳字符串兼容且 `drawing_schema` 有原文；漏跳与排序不混淆；`§` 必须跟**完整层级编号**（`§8.16.1`、`§9.16`、`§x8.16`、`§8.16..` 都不能过），并与码表组号精确相等；八跳与 `MAX_RESOLUTION_HOPS` 常量绑定；2 行示例且排除创建者；三个解析码登记并出现在该节。
- `ArchStaleTutorialTest`（1 条）：「语义内容相同……不报」方向锁住，`drawing_arch_pin._same_content` 存在。
- `CreatedCoverageTutorialTest`（3 条）：三条例外关键词；`E_CREATED_COVERAGE` 码表 §8.21；`check_created_coverage` 函数体内确有 `_needs_v7(block, version)`、`_existing_declared(`、`_ast_has_method(`。

P2-2/P2-3（报告写入历史、日志来源）**没有**新增判据或测试。

### 2.3 `docs/DISPATCH-TEMPLATE.md`（1-127 行）

- 可复制的 prompt 骨架（范围/事实/证据/自评审/回执）。
- 硬规矩 3（报告只能在评审产物落盘后写）：评审未完成只写 `blocked.md` 的 `STATUS: blocked`；
  `report.md` 在全部评审落盘后写成；报告引用评审文件路径、轮次与 P0/P1/P2 逐条对账。
- 硬规矩 4（`gates.log` 只许工具/命令追加）：人工补记带 `ANNOTATION`、不写精确时刻；旧行不得
  改写；工具行带 `out` + sha256。
- **可验收事实清单（F1–F4）**：评审完成时间、`report.md` 写入次数与各次时间、非 `ANNOTATION`
  行的调用 ID、非 `ANNOTATION` 行是否工具写入 + 所有行是否只追加；每行都标注「拿不到时不得
  声称什么」。
- **做不到就写不可验收**：F1–F4 任一拿不到 → 只写 `blocked.md`（不创建 `report.md`），点名缺哪条；
  不得用文件存在、mtime、sha256 冒充；只有督导明确授权收口，才允许在报告「已知边界」一节披露后
  写 `STATUS: done`。
- 明确写清「文件级判据证不了什么」，不再把「文件都在」当成「顺序/来源已证明」。

### 2.4 `AGENTS.md`

第 101 行：「DSH 通道派工」末尾加「模板见 `docs/DISPATCH-TEMPLATE.md`」指针。

## 3 证据（实际执行）

```
cd F:\codist
$env:PYTHONPATH='src'
py -m unittest tests.test_skill_tutorial_matches_tool -v
→ Ran 26 tests ... OK  (exit 0)

py -m unittest discover -s tests -t .
→ Ran 2586 tests in 401.869s ... OK  (exit 0)

py -m codist.drawing check drawings/DRW-0016.md --stage list
→ exit 0  (pass)
py -m codist.drawing check drawings/DRW-0019.md --stage list
→ exit 0  (pass)
```

原始输出：`dispatch/M6-tutorial/unittest-full.log`、`skill-test.log`、`drw0016.log`、`drw0019.log`。
基线 2560 tests；新增 26 条，故 2586，0 failures。

## 4 自评审

| 轮次 | 文件 | 结论 | P0/P1/P2/P3 |
|---|---|---|---|
| r1 | `codex-r1.md` | FAIL | 0/0/7/2 |
| r2 | `codex-r2.md` | FAIL | 0/0/4/1 |
| r3 | `codex-r3.md` | FAIL | 0/0/4/1 |
| r4 | `codex-r4.md` | FAIL | 0/0/3/0 |
| r5 | `codex-r5.md` | **PASS-WITH-NOTES** | **0/0/0/0** |

题面要求 r1/r2；r3/r4 是「P2 未清继续复审」；督导定调后 r5 按「P2-1 修掉、P2-2/P2-3 降为已知
边界」复审并收口。r5 原文明确「仅剩已知边界」，两条边界「不计缺陷」。

## 5 已知边界（未证明，不写成已核验）

1. **报告只写一次 / 写在评审完成后**：文件存在、mtime 都证不了；需要 F1（评审进程 exit）与
   F2（`report.md` 全部写入次数与时间）。本轮没有采集，未声称已证明。
2. **`gates.log` 同次调用 / 工具写入 / 只追加**：`out` + sha256 只证明字节一致；需要 F3（非
   `ANNOTATION` 行的调用 ID）与 F4（工具写入 + 追加历史）。本轮没有采集，未声称已证明。
3. **F1–F4 的采证能力**：依赖 harness 会话事件（命令 start/end、exit、文件写入次数与类型）。
   模板已规定拿不到时只写 `blocked.md`；本轮按督导授权收口，在 report 的「已知边界」分节披露。

自检测试是**局部防漂移**（指定的措辞/码/常量/示例形状），不构成对整篇自然语言语义的自动证明；
语义由评审兜底。没有跑 `codist doctor`（与本轮无关）；没有修改图纸或账本，未产生账本事件。
