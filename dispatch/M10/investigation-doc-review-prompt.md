# 调查任务：文档类制品的评审执行（backlog Q）

你是**只读调查员**，不是施工者。不要改任何文件、不要跑完整测试套件。产出是判断与方案。

## 现象（2026-12-01 实测）

```
py -X utf8 -m codist.review run --type prd --artifact prd/PRD-0001.md --report reviews/PRD-0001.rev52.review.json
→ 退出码 0，产出 1592 字节记录
```

记录内容（证据：`dispatch/M10/prd52-hollow-review-evidence.json`）：

- `coverage` 四个面全空（`ac_refs/anchors/req_refs/tasks` = 0），`exits: []`；
- `reviewer = {"by": "codist.review", "role": "reviewer", "independence_declared": false}`；
- `rubric.run_channel.reuse = {"type": "prd"}`（非 code 的中性短路）；
- `brief` 自述「通道探针已完成，coverage 为空（0/4 面），未声明独立性，暂不作为放行依据」。

## 为什么它挡住了一切

`prd register` 的注册门（`src/codist/prd_registration.py:330-389`）在 review-aware 根里**必须有本次对象的评审记录**，且 `review_checks._check_coverage` 要求报告 `coverage` **逐项覆盖制品 scope**（PRD 的全量 REQ/AC）。空 coverage 必拒；拿一份自称"非依据"的记录去注册等于伪造评审。于是 PRD rev52 内容/门禁全绿却注册不了，连带 ARCH 升版与棘轮结算都卡住。

## 要回答的五个问题（每条给结论 + 文件:行 + 可执行判据）

1. **code 类型的评审是怎么真跑起来的**：`codist.review run --type code` 从 `code_bundle` → `review_lenses` → `review_model` → `review_channel.review_once` 这条链上，哪一步真正调用了模型、把返回解析成 `exits/coverage/findings`？关键是 `coverage` 由谁计算（模型返回 vs 本地按 scope 生成）？
2. **文档类型缺什么**：`prd/arch/drawing/milestones` 为什么走不到那条链？是缺 prompt 构建（制品正文如何进入提示）、缺 rubric、还是 `review_lenses` 只认 `code_bundle`？逐项指出缺口位置。
3. **最小可行改法**：给出可落地的设计（文件:行级），要求：
   - 评审**真的**由独立模型执行（read-only 通道），`exits` 记录真实通道与退出码；
   - `coverage` 按制品 scope **本地生成**（不靠模型自报），并逐项标注该 REQ/AC 是否被评审覆盖；
   - `independence_declared` 只有在真正独立（外部模型、只读、非 worker 自审）时才为 true；
   - 空覆盖或通道失败必须产出 `fail`，不得 `pass-with-notes` 蒙混；
   - 行数代价（`review.py`/`review_channel.py`/`review_model.py`/`review_lenses.py` 各涨多少），以及是否触碰 `arch check` 的固定锚（`review.py` HEAD 2090、`review_channel.py` 1402 都已 0 余量）。
4. **需求归属**：这件事落在既有 REQ 上（候选：REQ-129/REQ-130/REQ-131/AC-154/AC-155/AC-156/REQ-167/AC-193）还是要新增 REQ？若需新增，明说"这需要操作员批准新需求"，并给出建议的 REQ/AC 文本与它属于哪个里程碑（注意 `E_TRACE_OUT_OF_SCOPE`：图纸只能认领本里程碑的 REQ）。
5. **最小验证**：改完后用什么离线用例证明"空覆盖必 fail、真实评审才 pass"？给出用例名与断言。

## 产出

`dispatch/M10/investigation-doc-review.md`：结论先行（300 字内）→ 五问逐条 → 推荐改法与验收 → 风险与不做的理由。写完即结束，不要开宿主 Goal。
