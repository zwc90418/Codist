# DRW-0015 rev3 独立评审（delta：修 rev2 补审的 F1/F2/F3 + 迁 @7）

你是独立评审。只读审查，**不跑测试套件**（会卡住/超时），不改任何文件。评审对象是
`drawings/DRW-0015.md` 的 **rev3 / `codist/drawing@7`** 候选，目标是确认 rev2 补审的
3 条 finding（F1/F2/F3）已真修，并确认 @7 形状与上游 pin 自洽。

## 事实（可直接核对）

- 图纸：`drawings/DRW-0015.md`，`revision 3`，`schema codist/drawing@7`；
  md sha256 `44418be2a98644d89cdf91e4d1e5c9caa358343124688ee94b13d6c706a0a400`，
  93319 字节；`drawing_hash`（去 confirmation）
  `65a7841ea7db93ade6cd25425339f751c55079a0a268f77c4e247421889363ae`。
- 任务 8 个（T01–T08）、步骤 38 个、交付物 45 个、wiring 15 条、入口 7 条。
- 上游 pin：PRD-0001 rev33 / `133accf1…`；ARCH-0001 rev19 / `9377c816…`，
  `architecture.layers/modules` 按 rev19 机器块对齐（不许改 ARCH）。
- 解冻授权：账本 seq275 `operator.override`，`scope={drawing_id:"DRW-0015", revision:3}`；
  `confirmation.by=supervisor` + `capability_ref`（代签），注册由督导做，不在本轮。
- 干跑：`dispatch/DRW-0015/dry-run.md` 的 `## rev3 干跑`（38/38 步，逐条 cmd/exit/
  摘要与证据路径）。依赖 rev3 注册事实与写盘命令在 `%TEMP%` 的**注册副本**里跑
  （先 `--stage full` 注册 rev3，再 `plan --write` 再生 PROGRESS）；真实仓库账本未动。
- 目标测试：`tests/test_impact_prd_no_mapping.py`（唯一允许改的测试文件，只加强）。

## rev2 的 3 条 finding 与 rev3 的修法（逐条核对）

- **F1（P1，T01 遗漏「路由不一致就拒收」）**：要求补「不一致场景 + 报错断言 +
  明确实现归属」。
  rev3 修法：T01 `expected.X-03` 把「阶段与 skill 触发描述不一致 → `ROUTE_MISMATCH`
  并非零退出」钉成判据；`D-01` 形状写 `next` 产出路由并与 `skills/<skill>/SKILL.md`
  核对，`D-02` 形状写 `tests/test_next.py` 承接拒收断言；`must_not` 明确「不得推给
  未来的 doctor」；`done_when.fail` 写「不一致仍退 0/只警告」为失败条件；
  T01/C-03 的 `do`/`expect` 点名四类事实与路由表单一权威。
  **重点检查**：这是否只是散文化？是否明确了实现归属与验证归属，且没有把
  `tests.test_next_stage` 已证明的一致分支冒充成不一致分支已证明？
- **F2（P1，「影响记录必须声明无映射」只剩候选命令打印文案）**：要求补
  「记录缺声明拒收 / 有声明通过」的消费者断言。
  rev3 修法：T07 `X-02` 要求候选集带 `no_drawing_mapping=true` +
  「无图纸可映射」；新增 `X-05` 要求影响记录缺该声明即退 2
  （`E_IMPACT_PRD_FLOOR`）、有声明且 equal/superset 才退 0；`D-02` 形状把该标志
  写成消费者输入，`D-05` 形状改成「用两版 PRD 夹具断言 flag/文案/exact diff」，
  `D-07` 形状加「记录缺声明退 2 / 有声明通过」用例；`must_not` 与
  `done_when.fail` 各加一条。
  **重点检查**：`no_drawing_mapping` 是否真是可判的收据/断言而不只是打印文案；
  X-05 的判据是否有明确消费者归属，是否夸大了 C-05 现有测试已证明的范围。
- **F3（P2，T07/C-03 测试没用两版 PRD 夹具）**：
  rev3 修法：`tests/test_impact_prd_no_mapping.py` 在临时根里写 rev1 注册产物
  （真 `prd_hash`/`prd_digest`）+ `prd/REGISTRY.json`，head 用**绝对路径**传 CLI
  （`impact.py` 直接读该路径，`--root` 不参与其解析），断言 exact diff
  （REQ-01 statement / AC-01 criterion 字段级 changed）、`no_drawing_mapping`、
  「无图纸可映射」；新增 `test_base_comes_from_the_registered_index`（抽掉 rev1
  注册条目后同一 head 变成整条新增）证明 base 来自夹具注册索引而不是真实 PRD。
  **重点检查**：既有断言有没有被删/弱化？期望值有没有迁就实现？新增断言是否
  落在行为上？CLI 是否仍可能读到真实 `prd/PRD-0001.md`？

## 还要核对的 @7 形状

1. 38 个步骤每步都有 `do`/`intent`/`expect`；`intent` 只有 green（本图步骤是
   契约复跑，没有 red）；`expect` 落可观察 token（命令/测试/退出码/路径）。
2. 15 条 wiring 的 `negative` 都有 `error_code`，且码在
   `src/codist/code_registry.py:KNOWN_REJECT_CODES` 里；`--bogus` 只用于
   `entrypoint:EP-*` 入口边，内部边是行为负例；`negative_case` 逐条写清
   这条负例证明哪条边/哪个码。
3. 45 个交付物都有 `produces` 或 `infrastructure{owner,reason}`；
   `infrastructure.owner` 是本图任务或模块。
4. `traces.prd` 全部等于顶层 `prd`；`confirmation.drawing_hash` 等于重算值；
   `architecture.arch` 与账本 rev19 事件/正文三方一致。
5. `dispatch/DRW-0015/dry-run.md` 是否 38/38 步都有 cmd/exit/摘要与证据路径；
   缺口 `G-1..G-5` 的处置是否闭环；是否出现「未决/待办/TODO/open」；
   是否含 `rev3` 或 `drawing_hash` 前 8 位 `061dadaa`。
6. 未登记的拒绝码（`E_INPUT` / `E_CONFIRM_REQUIRED` / `E_CONFIRMATION_MISMATCH` /
   `E_IMPACT_PRD_DRAWING` / `E_IMPACT_PRD_FLOOR`）是否只写在 `negative_case`
   与 receipt 清单里，没有伪造登记。

## 输出要求

- 只写评审结论，不改文件、不跑测试。
- 逐条给 finding：`id`（F1/F2/…）、`severity`（P0/P1/P2/P3）、`path`、`message`
  （问题 + 证据 + 建议）、`summary`。没有 finding 就写清「0 finding」。
- 最后给 `conclusion`：`pass` / `pass-with-notes`（只允许 P2/P3 note） / `fail`，
  并给计数 P0/P1/P2/P3。
- 如果认为某条 rev2 finding 仍未真修，必须给 P1 或更高，并指出图纸中的具体位置
  （任务/expected/must_not/交付物/测试行）。
- 评审对象是**图纸契约**与测试证据，不要重审整个 M5 实现；也不要因为
  `src/codist/next.py` 尚未实现 `ROUTE_MISMATCH` 就判 P1——本轮按派工单不改
  `src/**`，但图纸必须把要求、报错断言与归属钉住；若你认为「只钉判据、不实现」
  仍不满足 F1，请把理由写成 finding，由督导裁决。
