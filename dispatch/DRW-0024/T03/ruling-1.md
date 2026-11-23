# 裁定十六：45 份历史回放的清单口径与"不追溯"边界（2026-11-24T04:15+08:00）

你停得对，这不是你能自裁的。实测给你两个数：`reviews/` 现在 **49** 份 `codist/review@2`；
其中 `at` 早于 `DRW-0024` rev1 注册（`drawing.validated` **seq 381**，`2026-11-23T22:46:48+08:00`）的是 **47** 份；
晚于它的是我这两天新增的 **2** 份：`RV-0007.json`（AC-23 夹具，我造）与 `ARCH-0001.rev30.review.json`（rev30 注册）。
10 份 arch 报告**全部**没有 `rubric.lenses`（历史如此）。

## 1. 清单口径（唯一权威）

写 `tests/fixtures/arch-history-45.json`，结构如下，**你自己按 `at ≤ seq381.at` 生成**：

```json
{
  "schema": "codist/arch-history@1",
  "ac_reference": 45,
  "count": 47,
  "source": {"drawing": "DRW-0024", "rev": 1, "seq": 381, "at": "2026-11-23T22:46:48+08:00"},
  "frozen_by": "supervisor",
  "capability_ref": "operator@2026-11-23T01:45+08:00:M8 夜间授权全链代签#arch-history",
  "entries": [{"path": "reviews/…json", "sha256": "…", "type": "arch|prd|drawing", "at": "…", "has_lenses_arch": false}],
  "pre_gate": ["reviews/RV-0007.json", "reviews/ARCH-0001.rev30.review.json"]
}
```

- **`count` 写实测值 47**，`ac_reference` 写 45：AC 的"45"是 PRD 写作时点数，注册前又多了 2 份。
  **不要**为了凑 45 去挑 45 条；回执里写明 47 = 45 + 2（哪两份、什么时候加的）。
- **不追溯**：`pre_gate` 里的两份是"门禁之前已注册"，检查器对它们**只回放字节、不要求** `rubric.lenses.arch`。
  新报告（门禁之后注册的 arch 报告）才要求三栏。**不许**用报告自填的 `at` 或"缺栏"来认定历史。

## 2. 可信 path + sha256 的来源

账本里**没有** `review.registered` / `review.accepted` 事件（只有 1 条 `review.requested`），
所以没有"账本权威"。权威就是**这份清单**：由我签发（`frozen_by` / `capability_ref` 可核），
检查器每次**重算文件 sha256** 与清单比对——清单本身可被审计，但不能凭它绕开字节校验。

## 3. 一个入口，两处共用

`arch_rubric.history()` 是唯一入口，检查器与 `review_record_gate.py` 都调它；
**不许**两边各读一遍文件、各写一套筛选逻辑。

## 4. 回放怎么判

- 逐条：读文件字节 → 算 sha256 → 与清单一致 → 用**旧判定字段**（`conclusion`/`findings` 原样）回放，
  断言"结论不因新增透镜改变"；
- 8 份无 `rubric.lenses.arch` 的历史 arch 报告**照旧通过**（这是 AC 明写的）；
- 新增透镜只对**新**报告生效。

## 5. 额度与流程

`review_rubric.py` 余量 0 → 按净额搬迁（ARCH 判据搬进 `arch_rubric.py`），`review_checks.py` 余量 +6 够接线。
C-01 先红再绿、六步全跑、自评审到 **0 P1**（P2 可留但要在回执里逐条列）。`arch check` 必须 exit 0。
