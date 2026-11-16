# 独立评审任务：DRW-0018 rev4（drawing@7，M5C 收口后修复）

## 只读边界

- 只读 `F:\codist` 工作树；**不要**运行测试套件、`drawing check`、`review check` 或任何写盘命令（会挂死/写账本）。
- 只允许读文件与 `git diff` 类只读查看；不要改文件、不要 Git 提交、不要注册、不要写账本。
- 结论必须给到 `file:line`，并逐条标 `P0/P1/P2/P3` 与 `可收/不可收`。

## 被评对象

- `drawings/DRW-0018.md`：rev4，`codist/drawing@7`，`drawing_hash` 以文件内 `confirmation.drawing_hash` 为准（当前前 8 位 `5cb74703`）。
- 上一版：`drawings/DRW-0018.rev3.json`（rev3 的 `codist/drawing-json@1` 快照）。
- 补审记录：`reviews/DRW-0018.rev3.review.json`（`codist/review@2`，pass-with-notes，3 条 P2）。
- PRD pin：PRD-0001 rev33（`133accf1…`）；ARCH pin：ARCH-0001 rev19（`9377c816…`）。
- 任务书：`dispatch/A1-DRW-0018` 由督导派发；本轮只修 rev3 补审的 3 条 P2 并迁 @7。

## 必须回答的四问

1. **F1 是否真修**：rev3 补审 F1 说 machine 断言超出所绑定命令的证明范围——X-01 绑 C-05（本图 `--stage list`）却声称 TechSubset 四条 case 全绿；X-02 只绑 c4 却声称四条；X-03 只绑 c5 且写「四条」。
   - 检查 rev4 的 `X-01/X-02/X-03` 的 `run` 是否各自绑定**能直接推出该断言**的步骤（`C-10/C-16/C-17` 跑整个测试类），
     以及 `D-06` 是否改为五条 case。任何仍由单条 case 或 `--stage list` 冒充整个类/四条 case 的地方都要指出。
2. **F2 是否真修**：rev3 补审 F2 说 EP-01/C-05 检查本张 `@6` 图且 `--stage list` 在注册检查之前返回，不能证明 W-01/W-02 的新判据或 W-03 注册门。
   - rev4 是否把 C-05 降级为「兼容性证据」，并在**隔离夹具**里用真实入口给出 @7 正例、@6 反例与预期错误码（EP-02 / `SchemaPromotion` / C-17 / X-04）？
   - 是否仍存在「用本图 list 检查冒充 wiring 接通或注册门」的断言？
3. **F3 是否真修**：rev3 补审 F3 说 T03 完成条件没有绑定 REQ-126 的夹具迁移、skill 教学与 RUN6 收据。
   - T03 的 `done_when.evidence`/`materials` 是否逐项引用了**真实存在**的路径：`dispatch/DRW-0018/T03/receipt.md` 的夹具迁移表、
     `skills/codist-flow/SKILL.md` + 收据 §2.2 的 skill 核对、`dispatch/DRW-0018/T03/run6-check.log` 与 `dispatch/RUN6/receipt.md`？
   - 有没有编造文件或不存在的行号/章节？
4. **@7 迁移是否正确、有没有顺手改别的**：
   - 逐字对比 rev3 快照：任务/步骤/traces 除 F1/F3 要求与 pin 同步外有没有被改动？`scope` 的 REQ/AC 有没有变？
   - @7 新增字段是否齐全且语义正确：每步 `do/intent/expect`、交付物 `infrastructure{owner,reason}`、wiring `negative.error_code`、
     schema/revision/confirmation、`prd`/`arch` pin；`EP-02` 与 W-03 的入口归属是否自洽？
   - 证据是否**可复跑**：每条 `run.cmd` 是否是可移植、真实存在的 unittest/CLI 命令；`done_when.evidence` 是否覆盖 `expected[].run`；
     是否存在「命令不跑就声称通过」的步骤。

## 已知口径（避免误报）

- `codist/drawing@7` 的 `confirmation` 键闭集是 `{by, at, drawing_hash, capability_ref}`，**没有 `reason`**；重开理由只能写进
  `capability_ref` 的 `reason=...` 文本与正文/干跑记录。不要因为「confirmation 没有独立 reason 字段」判 P2。
- 本仓账本没有 `drawing.closed` 事件；M5C 的里程碑冻结由 `operator.override`（scope `{drawing_id:"DRW-0018",revision:4}`）解除。
  本轮 worker 不注册、不写账本；`--stage full` 只在 `%TEMP%` 隔离副本里执行并落 `dispatch/A1-DRW-0018/run/04-full-copy.out`。
- T03 的 `done_when.materials` 是 `done_when` 下的扩展键（`evidence` 只能放 run id，路径清单只能放 `materials`）；这是 F3 的修法，
  不要按「未登记键」判红（`done_when` 本身是开放对象）。
- `EP-02` 是 `kind: api` 的 unittest 入口（本仓 `DRW-0021` 同样用 api 入口指向测试类），不是新 CLI，不要求 `{python} -m codist.*`。

## 输出格式（`dispatch/A1-DRW-0018/codex-r1.md`）

```
VERDICT: pass | changes-requested
P0=<n> P1=<n> P2=<n> P3=<n>

## findings
- [P?] file:line — 结论；为什么；最小修法（可收/不可收）

## 四问结论
1. F1: ...
2. F2: ...
3. F3: ...
4. @7 迁移与证据可复跑: ...

## 未证明事项（如有）
```

只读评审；不要跑测试套件。
