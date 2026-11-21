你是 RUN10B 的**事后独立只读复核**（督导发起，不是冷启动 worker 的自评审）。
只读、不改文件、不写账本、不跑测试套件、不执行会写盘的 codist 命令。
输出由 `codex -o` 保存到指定原文。

## 背景

RUN10B 是 M7 工具 + RUN10B-FIX（S-01/S-02 教学）后的冷启动复跑，工作区
`E:\codist_run10b`，模型 `gpt-6.1-sol`。它已注册 `DRW-0001` rev1（`drawing.validated` seq5），
但 worker 的两次自评审都因沙箱 CLI/网关故障未真正发生。本次复核补的是“独立评审”这一环，
**不把结果冒充冷启动自评审**，也不改已注册图纸。

## 要读

- `E:\codist_run10b\drawings\DRW-0001.md`（重点；机器块 + 正文）
- `E:\codist_run10b\drawings\REGISTRY.json`、`DRW-0001.rev1.json`
- `E:\codist_run10b\ledger\current.jsonl`（seq5 的 `drawing.validated`；只读事实）
- `E:\codist_run10b\run\gates.log`、`docs\progress.md` 的 RUN10B 段
- `F:\codist\dispatch\RUN10B\worker-report.md`、`receipt.md`
- `F:\codist\dispatch\RUN10B\review-task-r1.md`、`codex-r1.md`、
  `review-task-r2.md`、`codex-r2.md`（失败原文）
- `E:\codist_run10b\prd\PRD-0001.md`、`prd\REGISTRY.json`、`arch\ARCH-0001.md`
- `E:\codist_run10b\plugins\codist\skills\codist-drawing\SKILL.md` 的「当前 `@7` 必读判据」
- `E:\codist_run10b\plugins\codist\skills\codist-review\SKILL.md` 的「三轴是机器事实」

## 必须回答

1. **注册是否成立**：`drawing.validated` seq5 的 `(drawing_id, revision, drawing_hash)` 与
   registry、`DRW-0001.rev1.json`、`confirmation` 是否一致；`confirmation.by=supervisor` 的
   `capability_ref` 是否只覆盖本沙箱本图 rev1，有没有越权/冒充 operator。
2. **图纸是否忠实**：有没有为过门删任务/步骤/交付物/case、把 red 改成 green、把没跑的测试
   写成已跑、把负例码写成不会真实返回的码、或用 `not_consumed` 大面积豁免。
3. **规模与 case**：8 任务 / 57 步 / 36 交付物 / 13 AC / 26 case 是否与图纸一致；26 条原始
   case 的命令与期望退出码是否逐条保留、是否在本任务 `expect` 点名 `AC-xx/cN`。
4. **首轮 76 条**：64 `E_CHECKLIST_MISSING`、11 `E_STEP_USES_LATER_ENTRYPOINT`、
   1 `E_INTEGRATION_NOT_LAST` 是否如实；固定编码后是否真的没有删八问，还是把中文问题
   改成了别的形状。
5. **S-01/S-02 是否被真正使用**：drawing 片的新判据有没有让 red/case/消费顺序/covers
   少踩；review 片的三轴有没有被机器调用（`axes`/`check_axes`），而不是手填。
   如果仍踩了 `E_STEP_USES_LATER_ENTRYPOINT`（verify 多旗标签名合并），这是教学缺口还是
   作者错误，给路径与修法。
6. **自评审失败的处理**：`codex-r1.md`/`codex-r2.md` 是不是失败原文，worker 有没有把
   未发生的评审写成发生；`review.rounds` / P0–P3 应如何记才不撒谎。
7. **是否还有 P0/P1/P2**；P3 可只记录。每条给路径/行号、证据、可执行修法。

## 输出

- 先给 `pass` / `fail` 与 P0/P1/P2/P3 计数；
- 再按 1–7 逐条写；
- 明确声明没有跑测试套件、没有改文件/账本；
- 最后一句：这份图纸能否作为“已注册样本”用于 RUN9/RUN10 对比，还缺什么。
