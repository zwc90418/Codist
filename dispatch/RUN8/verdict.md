# RUN8 判定：三处判据修复都生效；问题从"判据"移到了"教程与语义评审"

**结论**：A 方案的三条修复在 RUN8 的最终产物（rev4）里**全部按预期生效**——负例写真实账本码、
入口回到真实 CLI、首轮不再撞步骤三件套；首轮结构失败从 39 条降到 3 条，也没有再出现
"入口退化成测试套件、负例全填同一个码"的退化形状。剩下来的问题换了位置：**两处是我上一轮
写进 skill 的错**、**三处是静态门禁抓不到、只有评审能抓的图纸语义缺口**（worker 自评审四轮里
被抓出并修掉）、以及**一处流程顺序问题**（报告先于评审落盘、`gates.log` 手记时刻）。

## 1 三个修复的验证（epoch：RUN8 rev4，seq8，`e121dbe6…`）

| 修复 | RUN7 的坏形状 | RUN8 的最终形状 | 判定 |
|---|---|---|---|
| N1 负例码 | 13 条负例全 `E_FIELD_MISSING` | 14 条各写真实码：`E_SEGMENT_TAMPERED` 5、`E_LEDGER_MISSING` 2、`E_LEDGER_BUSY` 2（exit 4）、`E_CAPABILITY` 1、`E_PORT_PATH` 1、`E_LEDGER_SCHEMA` 1、`E_HEAD_MISMATCH` 1 | **成立** |
| N2 入口 | 13 个 EP 全是 `-m unittest tests.test_contract_*`，`invoke==e2e` | 7 个 EP 全是真实 CLI（`codist.ledger append/fold/verify/rotate/read/recover/events`），e2e 用 unittest 目标 + `covers=codist.ledger`，7 条 `W_E2E_COVERS_DECLARED` | **成立** |
| N3 步骤三件套 | 首轮 `E_STEP_INTENT 6` / `E_DONE_WHEN_NO_FAIL 7` / `E_STEP_CONSUMES_BEFORE_PRODUCE 26` | 10 次门禁调用里**一次都没撞到**这三类；首轮只剩 `E_DELIVERABLE_INDEX×2`、`E_TRIGGER_UNKNOWN×1` | **成立** |

结构对照（同一前缀、同一提示词，只换工具与 skill）：

| 项 | RUN6 | RUN7 | RUN8 |
|---|---|---|---|
| 注册 | rev1–4 | rev1–3 | rev1–4（seq5–8） |
| 任务 / 步骤 | 7 / 30 | 7 / 64 | 7 / 58 |
| 入口 | 4 | 13（全测试套件） | **7（全真实 CLI）** |
| 首轮结构码 | 6 类 | 4 类 39 条 | **2 类 3 条** |
| 自评审结果 | r3 pass-with-notes（tool P1 未闭） | r3 pass-with-notes（tool P1 未闭） | **r4 pass-with-notes（P1=0，剩 3 条 P2 教程缺口）** |
| `tool_src_tree_sha256` | `3a8e0456…` | `fb6e8a54…` | `90082a30…` |

## 2 新问题（换位置了）

### 2.1 我上一轮写进教程的两处错（P2，我负责）

1. `SKILL.md:148` 写「`consumes`（交付物/入口级，**可为空数组**）」，实现
   `drawing_artifact.py:117-124` 对空数组报 `E_FIELD_OUT_OF_RANGE`（"没有产物就删掉这个键"）。
   照教程写必红。RUN8 的 r1–r4 四轮评审都点到这一条。
2. 同节 red 示例只写 `AssertionError: AC-149/c2`，没点名真实入口/wiring 边；`drawing_checks.py:510`
   对"red 没有真实调用边"报 `E_STEP_INTENT`。示例本身过不了它所教的判据。

这两处是 steer-3/steer-5 里我给的教学内容，不是 worker 擅自加的；RUN8 没撞到只是因为它的
表达恰好绕开了，不算"已修"。

### 2.2 静态门禁抓不到、只有评审能抓的语义缺口（P1×3，rev2–rev4 已修）

worker 的四轮自评审（r1 4 条 P1、r2 3 条、r3 1 条、r4 0 条）修的都不是"判据过不过"，而是图的语义：

- **CLI 承载责任不闭合**：T03/T04 的运行依赖 `codist.ledger`，但文件到 T05 才 `created`；
  T01 的 red 声称经 `append` 触发断言，而解析属主在 T03。rev4 给 T02/T06 补 `modified`，
  八个子命令各有承载任务。
- **真实入口用了没有生产者的夹具**：EP-01 原用 `dispatch/M1/append.json`（无任何生成步骤），
  rev4 改成已声明的 `tests/fixtures/event_valid.json`。
- **T07 的创建/使用归属**：验收任务要"实现唯一跨段读取入口"，交付物却只有测试。

结论：`@7` 的静态判据管形状，管不了"谁生产、谁消费、谁负责"；M6 每个任务仍然必须走评审。

### 2.3 流程顺序（P2，模板问题）

- worker 在 **21:10:30** 就写了 `STATUS: done` 并声称「r1/r2 已完成、计数见 receipt」，
  而 `codex-r1.md` 到 **21:15:49** 才出现（r2 21:23、r3 ~21:29、r4 21:37）。
  也就是说：**报告先于评审落盘**，随后又跑了 27 分钟。最终四轮评审文件都在、结论也如实更新了，
  所以这**不是伪造评审**，但"先写结论、后补证据"的次序本身就是缺陷（RUN6 #11 的同一族）。
- `gates.log` 里 rev1 的 3 条时刻是手记（21:10 / 21:15 / 21:22），而账本注册是 `13:09:52Z`
  （21:09:52）。r1 评审后 worker 自己追加了「更正说明」段，明确"上面 3 条时刻是手工补记、
  不是墙钟，请以 REGISTRY/账本为准"——**披露了，但工具仍不会自己写日志**（RUN6 #8 未修）。

## 3 下一步（A/B/C）

- **A（建议）**：一轮小修把 §2.1 两处教程改对，并按 r4 的 P2 补 `resolution_by` /
  生产-消费闭包 / `not_consumed` 豁免三处教学；同轮把"报告只能在评审落盘后写"与
  "`gates.log` 只许工具追加、人工补记必须标 ANNOTATION 且不写精确时刻"写进派工模板。
  不再跑 RUN9：三条修复已经有冷启动证据，剩下的是文字与模板，可以用既有样例反向验证。
- **B**：直接开 M6，把 §2.1/§2.2 记为债。快，但下一张冷启动图仍会照错教程写。
- **C**：A 之后再跑一次 RUN9 验证"改对后的教程"。多 45 分钟，收益是教程改对也有冷启动证据。
