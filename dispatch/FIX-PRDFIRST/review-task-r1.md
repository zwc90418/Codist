# 评审题目 r1：PRD 首图评审门认 `codist/review@2`

你是本仓的独立评审者，只读。**不要修改任何文件，不要跑测试套件（会挂死），不要 Git 写操作。**
请直接读下面两个文件，按 P0/P1/P2 给结论；每条必须带 `file:line`、问题、可执行修法。

## 被评改动

只改了两处：

1. `src/codist/prd_revision.py`
   - 新增 `_review_fix_hint` / `_registered_prd_machine` / `_machine_refs` /
     `_coverage_gap_findings` / `_review2_gate_findings`
   - `review_gate` 读到 `schema == review_schema.SCHEMA` 时走新分支；
     legacy 形状（`codist/prd-review@1` / `codist/review@1`）保持原路径原判定
   - 缺记录（`E_DECISION_MISSING`）与 `@2` 拒绝文案都附“补 @2 覆盖 / 补 legacy 记录”两条 fix
2. `tests/test_prd_first_picture_gate.py`
   - t1–t6（其中 t5 拆成 t5a/t5b），临时根 + 假 registry/ledger，不碰真实目录

## 背景事实

- 门的目标：REQ-81，PRD 的第一张图必须有独立评审记录。
- 旧行为：只认 legacy 形状（顶层 `artifact` + `/atomicity` `/architecture` /
  `/architecture_novice` `/capabilities` `/reviewer/read_prd` /
  `/reviewer/read_first_extraction` `/blind_extraction`），对新 `@2` 报告报 8 条 block。
- 新行为要求：
  - `@2`：结论 / 字节绑定 / P0–P3 用 `review_checks.gates(root, report=..., artifact=..., required_pins=[])`
    这一处判定，只接受 `review_schema.PASSING_CONCLUSIONS`；
  - `coverage.req_refs` / `coverage.ac_refs` **逐项覆盖**该 PRD revision 的全部 REQ/AC
    （范围从**已注册 PRD 机器块** `prd/<id>.rev<n>.json` 的 `machine` 读，不读工作稿
    `prd/<id>.md`）；这是 legacy `/blind_extraction` 的机器等价物；
  - `input.artifact.sha256` / `bytes_len` 按当前 `prd/<id>.md` 字节核（`@2` 的绑定口径）；
  - coverage 缺项、conclusion 非 pass、artifact 不是本 revision/字节 → 保持 block；
  - **不许放宽**：不许把旧 8 条改 warn，失败时不许返回空列表，不许新造拒绝码；
  - legacy 记录历史行为不回归；
  - fix 文案写清两条路。
- 真实仓库现场（仅供对照，不要跑 `drawing check`）：
  - `reviews/PRD-0001.rev33.review.json` 是 `@2`，`conclusion=pass`，
    `coverage.req_refs` 152 条 / `coverage.ac_refs` 178 条，
    `input.artifact.sha256/bytes_len` 绑 `prd/PRD-0001.md` 当前字节；
  - `prd/PRD-0001.rev33.json` 的 `machine` 是 152 REQ / 178 AC。

## 重点审这些

1. `@2` 分支是否真的把范围锁在**已注册 PRD 机器块**，而不是工作稿或报告自己的 coverage？
2. `coverage` 缺项是否一定 block，且拒绝码仍在既有 `E_DECISION_INCOMPLETE` /
   `E_DECISION_MISSING` 家族；有没有新造码？
3. `conclusion=fail` / `pass-with-notes` / `input.artifact` id+rev 不符 / sha256 不符 /
   `bytes_len` 不符，是否都拒绝且文案可执行？
4. 失败路径有没有可能返回空列表？`gates` 抛异常、返回坏形状、所有 gate findings 被过滤时
   分别会怎样？
5. legacy 分支是否**逐字**保持原判定（包括缺记录 message 只增加了 fix 后缀、旧测试仍断言的
   “没有独立评审记录”子串还在）？
6. t1–t6 是否真的覆盖题目要求；有没有“测试只断言非空、没断言拒绝原因”的假覆盖？
7. 任何 P1/P2：重复报告、误导路径、`E_DECISION_MISSING` 用错场景、`prd_is_registered`
   读取失败被当成未注册、`gates` 的全局 P2 债务表把无关失败带进这道门，等等。

## 输出格式

```
STATUS: pass | fail
P0: <n>
P1: <n>
P2: <n>
<逐条：P? file:line — 问题 — 修法>
```

没有问题的级别写 0；不要给 P3 以下的风格意见。
