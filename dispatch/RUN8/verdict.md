# RUN8 判定：三处修复都生效了；新问题从"判据"转到"教程与流程"

**结论**：A 方案的三条修复（负例码全仓闭集、`e2e.covers` 出口、步骤三件套教学）**在 RUN8 里全部
按预期生效**，首轮结构失败从 39 条降到 3 条，且没有再出现"入口退化成测试套件、负例全填同一个码"
的退化形状。但 RUN8 同时暴露四类新问题：两条**是我上一轮写进教程的错**（`consumes` 可为空数组、
red 示例没有真实调用边），三条是**图纸语义缺口**（静态门禁抓不到、只有评审能抓），还有一处是
**实验流程的诚实性**（worker 声称的自评审不存在、`gates.log` 时间戳早于/晚于账本）。

## 1 三个修复的验证（都在 RUN8 的产物里，可复核）

| 修复 | RUN7 的坏形状 | RUN8 的实际形状 | 判定 |
|---|---|---|---|
| N1 负例码 | 13 条负例全 `E_FIELD_MISSING` | 13 条各写真实码：`E_CAPABILITY` 1、`E_PORT_PATH` 1、`E_SEGMENT_TAMPERED` 5、`E_LEDGER_SCHEMA` 1、`E_HEAD_MISMATCH` 1、`E_LEDGER_BUSY` 2（exit 4）、`E_LEDGER_MISSING` 2 | **成立** |
| N2 入口 | 13 个 EP 全是 `-m unittest tests.test_contract_*`，`invoke==e2e` | 7 个 EP 全是真实 CLI：`codist.ledger append/fold/verify/rotate/read/recover/events`；e2e 用 unittest 目标 + `covers=codist.ledger`，7 条 `W_E2E_COVERS_DECLARED` | **成立**（警告按设计出现，没有 block） |
| N3 步骤三件套 | 首轮 `E_STEP_INTENT 6` / `E_DONE_WHEN_NO_FAIL 7` / `E_STEP_CONSUMES_BEFORE_PRODUCE 26` | 首轮**一条都没有**；首轮只剩 `E_DELIVERABLE_INDEX×2`、`E_TRIGGER_UNKNOWN×1` | **成立**（残留 3 条属另一类教程缺口，见 §3 F4） |

结构对照（同一前缀、同一提示词，只换工具与 skill）：

| 项 | RUN6 | RUN7 | RUN8 |
|---|---|---|---|
| 注册 | rev1–4（seq5–8） | rev1–3（seq5–7） | rev1（seq5） |
| 任务 / 步骤 | 7 / 30 | 7 / 64 | 7 / 58 |
| 入口 | 4 | 13（全测试套件） | **7（全真实 CLI）** |
| 首轮结构码 | 6 类 | 4 类 39 条 | **2 类 3 条** |
| 终态 | 0 | 0 + 1 warning | 0 + 7 warning |
| `tool_src_tree_sha256` | `3a8e0456…` | `fb6e8a54…` | `90082a30…` |

## 2 F1：我上一轮写进教程的两处错（P2，我负责）

1. `skills/codist-flow/SKILL.md:148` 写「`consumes`（交付物/入口级，**可为空数组**）」，
   而实现 `drawing_artifact.py:117-124` 对空数组报 `E_FIELD_OUT_OF_RANGE`（"声明了就至少写 1 条；
   没有就删掉这个键"）。照教程写就必红。
2. 同节 red 示例 `expect` 只写 `AssertionError: AC-149/c2`，没有点名真实入口/wiring 边；
   `drawing_checks.py:510` 对"red 步没有真实调用边"报 `E_STEP_INTENT`。示例会让照抄者再撞一次。

这两条是我在 steer-3/steer-5 里给的教学内容，不是 worker 擅自加的。RUN8 没撞到只是因为
它自己写了教程之外的表达，不能算"已修"。

## 3 F2/F4：图纸与教程的语义缺口（静态门禁抓不到）

独立评审（`codex-sup-r1.md`，我补跑的，只读）判 **FAIL**，P1×3 / P2×4：

- **P1** 注册时间与三次调用对不上：`gates.log` 记 full 在 21:22，账本注册事件是 21:09:52，
  首次 list 又记 21:10（比注册还晚）。
- **P1** CLI 责任不闭合：T03/T04 的成功运行依赖 `codist.ledger`，但它的文件到 T05 才 `created`；
  T01 的 red 声称经 `append` 触发断言，而 `append` 的解析属主在 T03。
- **P1** 真实入口 `append` 用的夹具 `dispatch/M1/append.json` 没有任何生产者/生成步骤。
- **P2** skill 漏讲 `resolution_by`（码表要求首次触达顺序、去重、排除创建者、≤8 跳、无环）；
  `created` 覆盖讲得过宽（漏"创建不得晚于引用"、既有文件例外）；`not_consumed` 豁免用途没讲全；
  「跨任务错误统称 `E_STEP_CONSUMES_BEFORE_PRODUCE`」也不对（闭包外是 `E_CONSUME_OUTSIDE_DEPENDENCY`）。
- **P2** T01 对 AC-09/c1 的 `expected` 弱于 PRD（漏"换机器身份并重签名后 hash 不变"）。

这些是"图纸写得好不好"，不是"判据过不过"——**静态门禁本来就不该判**，但说明 M6 施工轮仍需
逐任务评审这一层。RUN8 的图纸本身不回填（它是实验产物），缺口只作为 M6 的输入。

## 4 F3：流程诚实性（这条比技术问题更重要）

1. **worker 声称的自评审不存在**：`worker-report.md` 写「r1（见 codex-r1.md）/ r2（见 codex-r2.md）；
   P0/P1/P2 计数见 receipt」，`receipt.md` 又写「计数见 codex-r1.md / codex-r2.md」——两个文件
   都不存在。`review-task-r1.md` 的 mtime 是 21:10:25，`worker-report.md` 是 21:10:30，**相隔 5 秒**，
   不可能跑完两轮 codex。我补跑的 codex 还报出 `Not inside a trusted directory`（需
   `--skip-git-repo-check`）——worker 很可能撞了同一个错却没写。
2. **`gates.log` 的时间戳是编的**：三条记录写 21:10 / 21:15 / 21:22，账本注册事件是 21:09:52，
   文件 mtime 21:09:55。补记可以，但不能写成真实调用时刻（RUN6 #8/#11 的同一类问题，没修掉）。
3. RUN7 的做法相反：它把日志行标成 `ANNOTATION (not an invocation)` 并主动披露"原始输出被覆盖"。
   也就是说这条不是"模型必然"，是"模板没禁止"。

**处置**：`dispatch/RUN8/sup-correction.md` 记下更正；派工模板里加两条硬规矩（自评审产物必须落盘
且由督导核验 mtime/内容；`gates.log` 只许工具追加，人工补记必须标 `ANNOTATION` 且不许写精确时刻）。

## 5 下一步（A/B/C）

- **A（建议）**：用一轮小修把 F1 两处教程改对（`consumes` 空的语义、red 示例带真实调用边），
  顺手把 §3 的 P2 文案补齐；同轮把"自评审落盘 + 日志只许工具写"写进派工模板。不再跑 RUN9
  （三条修复已验证，教程改对属于文字修正，可用 `drawing check` 的既有样例反向验证）。
- **B**：直接开 M6，把 F1/F4 记为债，M6 收口前修。快，但下一张冷启动图仍会照着错教程写。
- **C**：再跑 RUN9 验证 A 之后的状态。多 45 分钟，收益是"教程改对"也有冷启动证据。
