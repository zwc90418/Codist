<!-- preflight: task=DRW-0024/T05 drawing=DRW-0024 stage=build write=src/codist/teaching_cards.py,tests/test_teaching_cards.py,src/codist/scaffold.py,src/codist/doctor.py,worker/arch.md,worker/code.md,worker/management.md,worker/requirements.md -->

# T05：teaching_cards —— 落地 AC-192（派发前骨架 + 四类作战卡）

你是施工 worker。按 `drawings/DRW-0024.md`（**rev1**）的 **T05** 施工，交付 `AC-192/c1–c2`。

## 派工前置（先自查）

- `DRW-0024` rev1 已激活，`current_task = DRW-0024/T05`（`py -m codist.next --json` 应给「派工 DRW-0024/T05」）。
- T01–T04 已验收。`worker/*.md` 现在是 9 行的薄壳，`scaffold.py` 35 行，`doctor.py` 1041/1120（+79）。

## 硬规矩

1. **只申请不自裁**：图里说不清就 `propose(repair|fix-only|continue)` + 理由并停手。
2. **禁止写**：`prd/**`、`arch/**`、`drawings/DRW-*.md`、`ledger/**`、`reviews/**`、`dispatch/**`、`arch/ratchet.json`、
   `skills/**`（skills 的 200/50 行口径由 `doctor` 既有判据管，**不许改 skills**）。
3. **不许写 Git、不写账本、不跑 `--stage full`**。
4. **先红后绿**：C-01 必须真失败（测试存在、调真实接缝、因指定断言失败）。
5. **越界即报**：写集 = `created` `src/codist/teaching_cards.py` + `tests/test_teaching_cards.py`；
   `modified` `src/codist/scaffold.py`、`src/codist/doctor.py`、`worker/arch.md`、`worker/code.md`、
   `worker/management.md`、`worker/requirements.md`。

## 额度

`doctor.py` +79 行、`scaffold.py` +365 行，够用；`teaching_cards.py` 上限 400 行。
**不许**删文档字符串凑行数、**不许**改 `arch/ratchet.json`。`arch check` 必须 exit 0 且不新增 `E_ARCH_RATCHET*`。

## 交付

1. **`teaching_cards.py`（新，service）**：
   - **骨架生成**：从权威 schema（`codist/drawing@…`、任务声明 schema）产 `.skeleton`，
     预填 schema 版本、上游 id/rev/hash、机器判定的 `mode`/`stage` 与必填空槽；**填最小业务值即可过对应校验**
     （这是 c1 的判据：不是你手写一份能过，而是"骨架 + 最小填充"能过）；
   - **作战卡校验**：`worker/<type>.md` 必须 ≤60 行、首段有**防带偏安全阀**、有**禁止写集红线**、
     命令流是**本阶段标准四步**、实证坑 **≤5 条**；任一不满足即拒绝（c2），并给出可执行 fix；
   - `skills/**` 的行数口径**不变**（200/50），由既有判据判，你只保证不误伤。
2. **`scaffold.py`（改）**：加派发前骨架生成入口（CLI 子命令）；**仍然只出候选，不判绿**。
3. **`doctor.py`（改，≤+79）**：加 `worker/*.md` 的 60 行与内容检查（安全阀/红线/四步/≤5 条实证坑），
   检查失败要能定位到文件与行；`skills/**` 的既有判据一字不动。
4. **四张作战卡**（`worker/arch.md`、`code.md`、`management.md`、`requirements.md`）：各 ≤60 行，
   首段安全阀（防带偏：只按本卡与派工书做，不自行扩范围）、禁止写集红线、本阶段标准四步命令流、≤5 条实证坑。
5. **`tests/test_teaching_cards.py`**：类 `TeachingCards`，方法名逐字：
   `test_skeleton_matches_authoritative_schema`（C-01 红 / C-02 绿）、
   `test_worker_card_limits_content_and_rejects_violations`（C-03；c2 的五类违规各一条 subTest）。

## 证据

```
py -X utf8 -m unittest tests.test_teaching_cards.TeachingCards
py -X utf8 -m unittest tests.test_doctor tests.test_scaffold
py -X utf8 -m codist.doctor                                       # 四张卡 60 行口径生效
py -X utf8 -m codist.arch check arch/ARCH-0001.md                 # exit 0，无新增 E_ARCH_RATCHET*
```

## 自评审（P0/P1/P2 清零才写回执）

`py scripts/review.py --prompt-file <评审任务书> --out dispatch/DRW-0024/T05/review-rN.json --model gpt-6.2-astra --effort high --timeout 900 --retries 2`

## 回执 `dispatch/DRW-0024/T05/report.md`

结论 → 三步命令+退出码（C-01 贴红的那次）→ 骨架"最小填充过校验"的实证（骨架 + 填充后的 diff + 校验退出码）→
c2 五类违规各一条被拒证据 → 四张卡的行数实测（`wc -l` 等价）→ skills 口径未动的证据 →
自评审轮次与结论 → 未做/不确定项。末行 `STATUS: done` 或 `STATUS: propose`。

## 督导裁定（T05 派工前置，四轮 T04 的教训直接落在这里）

1. **写集外的 `dispatch/**` 禁令的例外**：你只能写 `dispatch/DRW-0024/T05/report.md` 与
   `dispatch/DRW-0024/T05/review-r*.json` 两类路径；其余 `dispatch/**` 仍然禁写，`reviews/**`、`ledger/**` 一字不碰。
2. **报告交接方式**：`run_worker` 用 `codex -o` 把**你最后一条聊天消息**写进 `report.md`。
   所以最后一条消息必须是**完整回执本体**（结论 → 三条命令与退出码 → 骨架最小填充实证 → c2 五类违规证据 →
   四张卡行数实测 → skills 口径未动 → 自评审轮次与结论 → 未做项），末行 `STATUS: done` 或 `STATUS: propose`。
   在会话里另外写一份 `report.md` 会被你自己的最后一条消息覆盖。
3. **HEAD 绿、现在必须绿**：`py -X utf8 -m unittest tests.test_doctor tests.test_scaffold` 在 HEAD（`ec9a6b7`）
   全绿；你改完必须仍全绿。任何测试从绿变红都是 P0 级缺陷，不许写成"已知副作用"。
4. **自检硬门**（写 `STATUS: done` 之前必须实跑并贴 exit）：
   `tests.test_teaching_cards.TeachingCards`、`tests.test_doctor`、`tests.test_scaffold`、
   `tests.test_worker_entry`、`tests.test_arch_rubric`、`py -m codist.arch check arch/ARCH-0001.md`（exit 0，
   无新增 `E_ARCH_RATCHET*`）。任一条红 → 写 `STATUS: propose` 并说清差什么。
5. **骨架必须从权威派生**：schema 版本、上游 id/rev/hash、`mode`/`stage` 只能从 `codist.drawing`/`codist.next`
   的既有解析结果取，不许在 `teaching_cards.py` 里复制常量表。c1 的判据是"骨架 + 最小业务值填充"能过对应校验，
   并在临时目录里用真实校验器证明——不是拿你自己手写的成品过校验。
6. **四张卡的行数口径不变**：`worker/*.md` 现在是 9 行薄壳，写到 ≤60 行；`skills/**` 的 200/50 口径一字不动，
   你若为了让 doctor 变绿而去改 skills，视为越权。

## 督导裁定二（撤回我自己写错的两处，其余不变）

你停得对，两处都是我的笔误，不是合同冲突。**以图纸与 PRD 为准**：

1. **回归门禁**：`tests.test_scaffold` **不存在**（HEAD 与工作树都只有 `tests/test_scaffold_gate.py`，
   我刚才核过）。把证据里这一条改成
   `py -X utf8 -m unittest tests.test_scaffold_gate`（8 例，HEAD 绿，改完必须仍绿）。
2. **C-03 方法名以图纸为准**：`tests.test_teaching_cards.TeachingCards.test_worker_card_limits_content_and_safety_valve`
   （`drawings/DRW-0024.md:1429`，PRD `AC-192/c2` 的 `verify.cases[1].cmd` 逐字相同）。
   我在派工书里写的 `..._and_rejects_violations` **撤回**。
3. 写集一字不变：`src/codist/teaching_cards.py`（新建）、`tests/test_teaching_cards.py`（新建）、
   `src/codist/scaffold.py`、`src/codist/doctor.py`、`worker/{arch,code,management,requirements}.md`。
   **不许**为兼容去新建 `tests/test_scaffold.py`。
4. 其余不变：C-01 必须先红（真实失败，不是 `ModuleNotFoundError` 那种"文件还不存在"的探针失败——
   C-01 是"测试存在、调真实接缝、因目标断言失败"）；c2 五类违规各一条 subTest；
   四张卡各 ≤60 行且首段安全阀/红线/四步/≤5 条实证坑齐备；`skills/**` 口径不动；
   自评审 P0/P1/P2 清零再写回执；回执最后一条消息就是回执本体，末行 `STATUS: done`。
