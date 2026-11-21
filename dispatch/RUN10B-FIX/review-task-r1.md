你是 RUN10B-FIX 的独立只读评审。只读、不改文件、不写账本、不跑测试套件、不执行会写盘的 codist 命令。
输出由 `codex -o` 保存到指定原文，不要另写文件。

## 评审对象

`git diff` 相对 HEAD 的三处改动：

1. `skills/codist-drawing/SKILL.md` 新增「当前 `@7` 必读判据」（约 103–113 行）
2. `skills/codist-review/SKILL.md` 新增「三轴是机器事实」（约 44–55 行）
3. `tests/test_skills_inventory.py` 新增 `test_c11_drawing_skill_carries_at7_criteria`
   与 `test_c12_review_skill_teaches_machine_axes`

另读 `dispatch/RUN10B-FIX/report.md`、`receipt.md`，以及 `dispatch/RUN10B-FIX/run/` 的
`01`–`05*.out`（只读证据，不重跑）。

## 背景（判定基线）

RUN10 两轮评审留下的两条 skill P2：

- **S-01**：`codist-drawing` 没有集中指引当前 `@7` 必读判据；负例码并集、case 点名、
  生产消费顺序、`e2e.covers` 精确出口分散在 `codist-flow` 与 `docs/DRAWING-CODES.md`，
  而路由片要求一次只加载一片。
- **S-02**：`codist-review` 没有教“三轴必须由机器事实计算”；
  `review_model.axes(root, type, artifact)` 从制品与账本推导，报告只能被 `check_axes`
  核对，不能覆盖。

权威实现与契约（只读）：

- `src/codist/review_model.py` 的 `axes` / `check_axes` / `stage`；
- `src/codist/drawing_checks.py` 的 `E_STEP_RED_NOT_TEST` / `E_WIRING_NO_NEGATIVE_CODE` /
  `E_AC_CASE_UNPROVEN`；
- `src/codist/drawing_selfproof.py` 的 `e2e_covers_invoke`；
- `src/codist/drawing_artifact.py` 的产物闭包；
- `docs/DRAWING-CODES.md` §8.16 / §8.21 / §8.22；
- `skills/codist-flow/SKILL.md` 的「写证据」节（作为对照，不要求复制）。

## 必须回答

1. **S-01 是否真的修到“只加载 drawing 一片也能写完并过 list”**：新小节是否覆盖
   负例码全仓并集、`AC-xx/cN` 点名、同任务/跨任务产物顺序、`e2e` 三件套的精确形状；
   是否**错误地复制**了码表/字段表（`doctor._contract_offenders` 的判据可读源码）；
   有没有把工具并不支持的写法教给作者。逐条给路径/行号与判断（够/不够/错）。
2. **S-02 是否准确**：`axes` 的签名、`mode` 判据、`stage` 来源、`check_axes` 的拒绝码、
   `input` / 形状 / `coverage` / `check_release_basis` 四件事的区分，是否与实现一致；
   有没有把“报告不能覆盖”说成“报告可以自证”。
3. **两条锁定测试是否有意义**：是否只做字符串点名（如果是，说明它锁的是“教学点仍在”，
   不是语义正确）；有没有把现有断言放宽；测试名/位置是否与现有 `SkillInventory` 风格冲突。
4. **边界**：是否只改了允许的三个文件；两片是否 ≤200 行；有没有触碰
   `docs/DRAWING-CODES.md`、`src/`、其它 skill、prd/arch/drawings/ledger。
5. **残余**：还有哪些必须知道的 `@7` 判据没写进 drawing 片、哪些三轴细节没写进 review 片；
   按 P0/P1/P2/P3 分级，每条给路径/行号、证据、可执行修法。P3 可只记录。
6. 明确说明你没有跑测试套件，也没有把 `records=ok` 之类扫描结果当语义放行。

## 输出格式

- 先给结论：`pass` 或 `fail`，以及 P0/P1/P2/P3 计数；
- 再按上面 1–6 逐条写；
- 最后给“是否建议督导提交”的一句话。

不要修改任何文件；不要运行 RUN10B；不要发起第二轮评审。
