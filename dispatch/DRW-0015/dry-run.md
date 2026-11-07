# DRW-0015 干跑记录（rev1）

- 图纸：`dispatch/M5/D1/DRW-0015.candidate.md`（`codist/drawing@6`，DRW-0015 rev1，M5）。
- 本稿标识：`rev1`；本文件按 `rev1` 绑定。本文件**不预填成功 seq**；副本实际跑出的
  `drawing_hash`、失败 finding 与阻塞结果记在 `dispatch/M5/D1/report.md`。
- 干跑方式：只在 `%TEMP%` 副本里把候选复制为 `drawings/DRW-0015.md`，补本图的
  `reviews/DRW-0015.rev1.placeholder.json`，再跑 `codist.drawing check --stage list`
  与 `--stage full`；真实仓库的 `ledger/` 不写、不注册、不提交 Git。
- 本图是**施工合同**：7 条 AC 的验收命令逐字进 step，但本图不执行它们，也不把
  “施工轮要跑”写成“本轮已跑”。

## 1 缺口

1. 5 个新模块与对应测试尚未交付：`src/codist/{next,next_model,bootstrap,impact_prd,__main__}.py`
   以及 `tests/test_next*.py`、`tests/test_bootstrap.py`、`tests/test_init_idempotent.py`、
   `tests/test_cli_*.py`、`tests/test_prd_confirm*.py`、`tests/test_claims_init_*.py`、
   `tests/test_impact_prd_*.py`、`tests/test_m5_*.py`。
2. 既有模块 `prd`、`claims`、`claims_store`、`impact`、`drawing_registry` 在既有已注册图里已有
   属主，本图通过 `handover[]` 承接，但承接后的新行为尚未实现。
3. AC-49 的 `{python} -m codist.next` 在 `src/codist/next.py` 交付前被严格门判为
   `E_AC_UNREACHABLE`；本图不写 stub，也不改 AC。
4. PRD-0001 rev21 还没有任何已注册图钉它，首图需要
   `reviews/PRD-0001.rev21.review.json`；当前只有 `PRD-0001.rev21.placeholder.json`，
   严格门会报 `E_DECISION_MISSING`。本图不伪造评审记录。
5. 本图尚未注册：候选**不写 `confirmation`**（待督导签名；`drawing_hash` 前 8 位
   `2b5041d9`），`reviews/DRW-0015.rev1.placeholder.json` 与账本动作由督导做；
   本图不写真实 `ledger/`。
6. codex r1 P1=7、r2 P1=5、r3 P1=2、r4 P1=1；r4 唯一 P1 是 T01/T02 职责合同，待督导裁决；
   r4 的 W-15 同步 P2 已在 r4 后修正。
7. T08 的七个入口 e2e、全量离线、门禁与 `plan --write` 再生一致性只在施工轮执行；
   本图不执行、不注册为已交付。
8. `--stage full` 的副本演练需要本图占位与 PRD rev21 评审记录同时齐全；缺一项即停，
   不靠调低 stage 或 `--no-strict` 绕过。

## 2 处置

| # | 缺口 | 处置 |
|---|---|---|
| 1 | 新模块与测试未交付 | 随施工轮 T01–T07 交付；本图不执行、不注册为已交付 |
| 2 | 既有模块的 M5 承接 | 随 T05/T06/T07 按 `handover[]` 接续；新行为由施工轮收据证明 |
| 3 | AC-49 严格门不可达 | 随 T01 交付 `src/codist/next.py` 后消除；本图不写 stub、不改 AC |
| 4 | PRD rev21 首图评审记录缺失 | 登记为阻塞项交督导裁决：补正式评审记录或调整注册路径；本图不伪造记录 |
| 5 | 本图未注册、候选无签名 | 由督导复核候选、签名并注册；`E_CONFIRMATION_MISSING` 是签名前 full 的预期 |
| 6 | codex r1 P1=7 / r2 P1=5 / r3 P1=2 / r4 P1=1 | r4 唯一 P1 待督导；W-15 P2 已在 r4 后修正 |
| 7 | T08 集成命令未执行 | 随 T08 在临时副本执行并生成收据；本图不把计划写成已跑 |
| 8 | full 演练的前置缺口 | 与第 3、4 项一并交督导；本图只在临时副本做结构演练，不注册 |

## 3 rev2 复核

- 本稿 `revision 2`，`drawing_hash` 前 8 位 `3a2117ba`；相对 rev1 只加了 7 条 `handover[]`（见 §2 第 2 条），任务、AC、范围、缺口 1–8 的处置一律不变。
- 缺口 1–8 的处置仍成立：全部随施工轮 T01–T08 交付；rev2 不新增缺口，也没有把任何缺口写成「已执行」。
