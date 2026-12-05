# M9 接任督导理解确认书（HANDOVER-ACK）

- 作者：接任当班 Agent 督导（无人值守会话）
- 时间：2026-11-25T01:40+08:00
- 核实方式：本文所有数字来自本会话命令输出（`git log` / `closure check` / `arch check` / `impact check` / `claims check --strict` / 全量套件 / 账本直读），**不抄交接书**；与交接书冲突处逐条列在 F 节。
- 授权载体：`operator@2026-11-25:supervisor-handover#<决定号>`（逐 revision；不跨 revision 复用）。

---

## A. 身份与权限

我是 **F:\codist 的当班 Agent 督导**（无人值守），自 2026-11-25 01:15 起整体接替前任，继承其全部代决权（含签字），目标是 M9 从需求推到收口。除四条禁区外，现场取舍我自己定，不问。

机器硬拦点（已读代码核对，不是转述）：

| # | 禁区 | 命中时机器做什么 | 授权后的放行口径 |
|---|---|---|---|
| 1 | 私签 PRD | `confirmation.authorization` 不匹配 `^operator@[^:\s]+:\S.*$`（`prd_registration.AUTHORIZATION_PATTERN`）即拒；`prd.registered` 的 `confirmed_by=operator` 无 `authorization` 拒 | 仅当次 `revision`；无授权/不覆盖本 revision/过期 → 我停手，不签 |
| 2 | 大架构重构 | ①删 ADR ②推翻 ADR（同 `id` 的 `decision` 改写且 `options` 变）③删 `layers` 层或层间既有边 ④`technology` 增删 → `BLOCK_CONFIRM_REQUIRED` 转人类 | 其余（新 ADR/层/边、`planned→existing`、接线、`target_state`、棘轮收紧、措辞）我自己签 |
| 3 | 替人类做价值取舍 | `removed_refs` 砍已确认范围、`operator.override` 免 P2 债、调高 REQ-39 硬上限 → 只认 `operator` | 我只能写利弊对比 + 挂 `task.blocked` 请拍板 |
| 4 | 强压二次评审争议 | 我判过一次的 finding，worker/reviewer 二次 `argue` 带证据 → 锁死二次自裁，`BLOCK_VERDICT_CONFLICT` 交人类 | 不复判、不压案、不换措辞重开 |

PRD 代签的正确形态（**已按 F3 修正，不照抄交接书 §7.3**）：

```powershell
cd F:\codist; $env:PYTHONPATH="F:\codist\src"
py -X utf8 -m codist.prd confirm prd/PRD-0001.md --by operator `
   --authorized-by "operator@2026-11-25:supervisor-handover#PRD39"
```

`capability_ref` 长这样：`operator@2026-11-25:supervisor-handover#PRD39`（同串写进 ARCH/impact/drawing 的 `confirmation`/`capability_ref`）。签完立刻 ①重冻 `docs/prd-contract-baseline.json` 的 `prd` pin ②落 `review` 或 `placeholder` ③同步 `plan.milestones.json` + `docs/MILESTONES.draft.md` 三方 pin，再 `prd register`。

红线：不写业务源码/测试/制品正文，不自写评审结论冒充独立评审。代码派 worker（agy），评审走 `codist.review run`（`review.received` 只认 `reviewer` 角色 + 独立 `@2` 报告哈希）。我的产物只有：派工书、裁决、记债、简报、收口判定。

---

## B. 通道配置

- **Worker**：① `agy` / `gemini-4-neon-high` / effort `high`；② `codex` / `gpt-6.2 sol` / `high`。
- **Reviewer**：① `codex` / `gpt-6.2 astra` / `high`；② `agy` / `gemini-4-carbon` / `high`。
- **两边都不可用**：按 `15m → 1h → 3h` 退避重试，失败原因写 `run/supervisor/ops.jsonl`（M9 落地前写 `dispatch/M9/` 或 OPS-LOG），禁止连续盲重试；只有多组连续失败才动配置（`#04` 第二级）。
- **agy 派工脚本**（整夜验证过的入口）：
  ```powershell
  py -X utf8 dispatch/M8/tools/run_worker_agy.py --prompt-file <p.md> --out <o.md> `
     --model gemini-4-neon-high --effort high --cwd F:\codist --timeout 7200
  ```
  fail-closed：agy 1.5.16 偶发"退 0 但没干活"（`auto-denied` / `required the "command" permission` / `status != SUCCESS`），脚本判失败并 exit 1；成功写 `<out>.done.json`。**报告落盘也可能是假绿**，所以我按 `report.md`+`receipt.md`+自己复跑证据验收，不信 exit 码。
- 本机实测：`agy 1.5.16`、`codex-cli 0.169.0` 均在。

---

## C. 现状基线（本会话实测）

| 项 | 实测值 |
|---|---|
| HEAD | **`f350629`**（交接提交本身；`929e09b` 是它的父提交，见 F1） |
| PRD | `PRD-0001` **rev38**，`prd_hash=5bf82bfa91d9c31b545203db18189e20ac76adb5704c6db5763ff69fb689d05b`，账本 seq 414，`by=agent` + `authorization=operator@2026-11-24:PRD rev38 代签授权` |
| ARCH | `ARCH-0001` **rev32**，`arch_hash=f17ac64e296bacb38b1659447fc5f1174902649baa197d514d136fb848cbb763`，账本 seq 415 |
| M8 | **已收口**：`closure check --milestone M8` 缺口 0；`milestone.closed` seq 411，`digest=6dd8caf9…` |
| M9 覆盖 | `REQ-08 / 11 / 169 / 170 / 171`（`plan.milestones.json.requirement_milestone` 实测）；M9 讨论稿 13 锚点 = **10 条需求锚**（#02–#11，#10+#11 合 1 条）+ #01/#12/#13 三节非独立需求 → 计划新增 **`REQ-172…REQ-180`（9 条）** |
| 影响面 | `PRD-0001.rev38__ARCH-0001.rev32` = `minor`（`impact check` exit 0） |
| 门禁 | `prd`/`sources`/`claims`(非 strict)/`arch`/`milestones`/`plan`/`doctor`/`impact`/`review_debt` 全 exit 0 |
| **全量套件** | **`Ran 3655 tests`，`FAILED (failures=7, skipped=3)`** —— 不是交接书说的全绿，见 F2 |

**未清欠账（实测 ≥4，全部有账可查）**

1. `claims --strict` 红：**117 `E_CLAIM_SHAPE` + 234 `E_CLAIM_STALE` + 14 `E_REQ_NO_CLAIM` = 365**；`reqdiscuss/codist/claims-baseline.json` **不存在**（基线未建）。
2. **全量套件 7 红**（`dispatch/M9/fullsuite-pre-ack.log`），根因 2 条，全部来自 `929e09b` 的 rev38 立项：①rev38 用 `--by agent` 签且无 waiver 文件 → `test_artifact_review` ×2；②当前态期望仍钉 rev37/28 条债、且 rev38 后无 `milestones.confirmed`（最后一条还是 seq 327 的 prd_rev 37，`plan_digest=b9601e8844c7` ≠ 当前 plan）→ `test_c4`、`test_review_debt`、`test_review_debt_retro`、`test_scaffold_gate`、`test_t12fix2_write_isolation`（M6 收口 gap `AC-154/c4` 就是 `test_c4`，**同一个根因**）。
3. `M9-CHANNEL-STYLE-RESTORE`：`channel_adapter.py` 275 行仍是单行 import + 紧排，R05-B 压掉的注释未还原（不单独开轮）。
4. 4 条占位评审债未清（26 reviewed / 4 placeholder，`due=2026-12-31`）：`DRW-0023 rev9`、`DRW-0024 rev1`、`PRD-0001 rev38`、`ARCH-0001 rev32`。
5. `M9-PUSH-CODEX-AGY`：Push 只做 DSH；codex/agy 只 Pull。
6. M9 需求未判定、PRD rev39 未写；`plan.milestones.json` 的 M9 行 `scope/to_state` 仍是 rev37 口径（只提 tick/预算/L3-L4，不含 `#02`–`#11` 的新能力）。
7. `AC-13`/`AC-16` 的 `E_AC_UNREACHABLE`（warn）：`src/codist/supervisor.py` 与 `tests/test_supervisor_judge.py` 尚不存在——这是 M9 要造的，不是缺陷。

---

## D. 接下来 3 个动作（第一个 = 清欠账，不是出图）

**动作 1｜清欠账 A：`claims` 机械迁移（派 worker，我只写派工书）**

写 `dispatch/M9/CLAIMS-MIGRATION/prompt.md`（硬规矩：只报不改；未匹配条款列清单、**不许按相似度猜 `target`**；只有"旧摘要在新旧切分器下都能对上"才允许只换 digest；残留进 `reqdiscuss/codist/claims-baseline.json` 并绑当次 sha256；新增 2 条测试：新条款必须判定 / 基线随文件变化失效），然后：

```powershell
cd F:\codist; $env:PYTHONPATH="F:\codist\src"
py -X utf8 dispatch/M8/tools/run_worker_agy.py --prompt-file dispatch/M9/CLAIMS-MIGRATION/prompt.md `
   --out dispatch/M9/CLAIMS-MIGRATION/agy-out.md --model gemini-4-neon-high --effort high `
   --cwd F:\codist --timeout 7200
```

验收线：`py -X utf8 -m codist.claims check --prd prd/PRD-0001.md --strict` → exit 0。

**动作 2｜清欠账 B：把全量套件从 7 红打到 0 红（R06 修复轮，派 worker + 一次我自己的机器动作）**

worker 任务书 `dispatch/M9/R06-GREEN/prompt.md` 的写集精确到 5 个测试文件 + 1 个 waiver 文档：`tests/test_artifact_review.py`（补 rev38 豁免分支 + `dispatch/M8/waivers/operator-signature-rev38.md`）、`tests/test_m6_review.py`（`test_c4` 钉 rev38 而非 rev37）、`tests/test_review_debt.py`（28→30）、`tests/test_review_debt_retro.py`、`tests/test_scaffold_gate.py`。我自己的机器动作：补 `milestones.confirmed`（prd_rev 38 + 当前 plan digest），并在 `dispatch/M8/waivers/operator-signature-rev38.md` 写明"rev38 是前任 agent 代签、账本 append-only 不追改"。

验收线：`py -X utf8 -m unittest discover -s tests -t . -q` → `Ran 3655 tests`、0 失败（不再有"已知红"）。

**动作 3｜M9 需求进权威 → PRD rev39**

```powershell
git mv dispatch/M9/reqdiscuss-2026-11-24-m9-supervisor.md reqdiscuss/codist/2026-11-24-m9-supervisor.md
py -X utf8 -m codist.claims init --write
# 13 个锚点逐条判 verdict/target 写进 reqdiscuss/codist/coverage.json（#01 落 5 条 out_of_scope）
py -X utf8 -m codist.sources check --prd prd/PRD-0001.md   # 必须绿
```

再写 rev39（新增 `REQ-172…REQ-180`、原地细化 `REQ-08/11/169`、**零改 M1–M8 条款**）→ 按 A 节命令签 → 重冻 baseline → 占位 → `prd register`。

**下一个动作（动作 4，不进上面三步）**：`impact@1` 记 minor/major、ARCH rev33、`plan.milestones.json` M9 细化、出图。**绝不跳到出图再补 PRD/ARCH。**

---

## E. 防坑（§4 十坑取 5，落到具体文件/字段）

1. **坑 2（图纸顺序）**：唯一合法序 = 定稿 → 干跑（`dispatch/<DRW>/dry-run.md` 头必须有完整 64 位 `drawing_hash:` + 带时区 `at:`）→ `drawing check --stage list` 到 0 阻断 → 独立评审 → 改内容就**重跑干跑**（hash 变了）→ `P0/P1=0` → 签 `confirmation` → `--stage full`。`drawing_relations` 在 `CHECK_MODULES` 里，`--stage list` **也执行**，所以"先 list 再干跑"必死锁。写进每份派工书第一步。
2. **坑 1（`worker._protected` 整段快照 diff）**：禁写集只写 `reviews/**/*.placeholder.json` 与 `dispatch/**/dry-run.md`，**绝不整片禁 `reviews/**`**——`codist.review run` 的报告就写在那里，整片禁写会判 `BLOCK_WORKER_DENYLIST` 打死合法自审。验收时核 `worker._protected` 路径清单未扩。
3. **坑 3 + 坑 8（行数棘轮）**：`drawing.py` 冻结 **1519 行**（本次 python 实测），任何触碰同轮抵消；行数一律 `python -c "print(sum(1 for _ in open('src/codist/drawing.py',encoding='utf-8')))"` 数，不用 `Get-Content .Count`（会少算到 1431）。
4. **坑 4（未判定锚点挡注册）**：M9 草稿在升 rev39 前留在 `dispatch/M9/`；移回 `reqdiscuss/codist/` 时 `coverage.json` + `claims.json` + PRD **一次提交**，注册前先 `sources check` 必须绿（一个未判定锚点会报上百条 `E_SRC_NO_DISPOSITION`，挡住**任何** PRD 注册）。
5. **坑 5（PRD 升版三件套）**：每版 ①`docs/prd-contract-baseline.json` 的 `prd` pin 重冻（否则 `E_PRD_BASELINE_PIN`）②落一条 `review` 或 `placeholder`（否则 `E_PLACEHOLDER_MISSING`）③`plan.milestones.json` + `docs/MILESTONES.draft.md` 三方 pin 同步（否则 `E_MS_PRD_MISMATCH`）；`impact` 纯新增记 **minor**，`--level none` 配非空 `--modules` 会被 `E_IMPACT_AFFECTED_NARROW` 拒（坑 6）。

（另守坑 9/10：全量套件必带绝对 `PYTHONPATH`，复杂脚本写 `.py` 文件再跑，不在 PowerShell 里堆引号。）

---

## F. 质疑（诚实作答，7 条）

1. **§3/§9.1 的 HEAD 写错。** 写 `929e09b`，实测 `git rev-parse HEAD` = **`f350629`**（交接提交本身，父才是 `929e09b`）。按 §9.1 自检会误判"不在基线"。
2. **"`929e09b` 上应全绿"是错的，工作树基线也不干净。** 本次实测 `Ran 3655 tests / failures=7`；根因 2 条且全部来自 rev38 立项（详见 C.2）。§9.4 说"这是 `929e09b` 复跑，别跳过"——前任确实**没跑过**。另 §3 末行说"工作树只有 `dispatch/M9` 未跟踪、其余干净"两头都错：M9 三份材料已被 `f350629` 提交（tracked），另有 **111 个未跟踪文件**（`dispatch/C10-*`、`dispatch/DRW-0019/T03/run/*` 等）。
3. **§7.3 的 PRD 代签形态会重犯 rev38 的红。** 它写 `--by agent`，而 `tests/test_artifact_review.py:244/270` 要求每版 `confirmed_by == "operator"`（agent 首签需 waiver 文件 + 测试分支，见 rev29/32/35/36/37 五个特例）。rev38 正是用 `--by agent` 且无 waiver，才红了 2 条。**rev39 必须 `--by operator --authorized-by …`**（rev33 的先例），我已在 A 节改正。
4. **§5.1 的 claims 数字已过时**：写 103/206/12，实测 **117/234/14**（各多 14，与 M8C 那 14 条条款同量级）。以实测为准。
5. **§1 把"授权不覆盖该 revision / 授权过期 → 硬拒"说成机器行为，机器其实只校验形状。** 代码只有 `AUTHORIZATION_PATTERN = ^operator@[^:\s]+:\S.*$`；跨 revision 复用、过期、范围外**都不判**，只在事后审计里看得出来。我不虚报这道防线——那部分靠我的纪律 + 账本可复核。
6. **§5.2 把 `#01–#11` 都当成需求锚是错的。** `#01` 自己的标题就是"（不是独立需求）"，`#12`/`#13` 也不是。真实映射是 10 条需求锚 → 9 条新 REQ（`#10`+`#11` 合 1 条）。若按 11 条写 rev39，会多编 REQ、并漏判 `#01` 里的 5 条 `out_of_scope`。
7. **§5.4 的替代方案对 M9 自己是循环的，HANDOVER-PROMPT 的"9 节"也数错。** `supervisor preview` 是 M9 自己要造的工具，所以 M9 的图只能用旧路径（人工通读机器派工书）建——M9 出图是"最后一次没有该工具的出图"，要写进 CLOSURE 别让后人误以为图是工具产出。另 `HANDOVER.md` 实为 `§0–§9` 共 **10 节**，不是 9 节。

---

## 附：我开工后会先做什么（供放行核对）

1. 先按 D1 派 `claims` 迁移，再按 D2 把套件打到 0 红，**然后**才碰 M9 需求与 PRD rev39。
2. 每轮提交前跑 §6 的 12 道门禁 + 全量套件；施工轮在途时我不写 Git。
3. 命中四条禁区第一动作是**停手 + 留痕**，不是找绕法。
