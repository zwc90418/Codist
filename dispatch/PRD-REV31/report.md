STATUS: done

- **注册事实**：`PRD-0001` rev31 已注册，`prd.registered` seq=233，digest=`cef9d6bda8f61f2109eb35cdadc9a821e494e7bdb0de3afbbfa25ae3984de5d6`，prd_hash=`f90f4a5efb589ede30259b73a1ad150a4f7af4aca9a497dffe167d11129f450d`；`confirmation.by=operator`、`at=2026-11-12T22:02:19+08:00`、`authorization` 逐字为操作员授权串；`prd.resigned` seq232 保留了 rev30 旧签名 `42f9111d…`。
- **改了什么**：AC-132/c5 改为 `test_c5_incomplete_axes_rejected`（缺 type/mode/stage 任一轴的 `@1` 必须拒），新增 c6 `test_c6_pass_with_notes_registrable`（合法 `@2`、`pass-with-notes` 必须可注册），criterion 逐字点名 c1…c6、两类断言都在且未放宽；REQ-127 写清评审者只读 / 督导经同一能力表写账本 / worker 只 propose（可经 argue 申请）；REQ-130 把「逐字节可复现」限定为同一输入快照与同一报告内容的校验/序列化，不承诺跨快照。顶部加 rev31 版本记录，`revision` 30→31；未碰 AC-133…AC-140、AC-152…AC-164 与 REQ-108…REQ-139 之外的任何需求。
- **评审**：`codex-r1.md` 只读一轮，结论 `pass-with-notes`，**新增 p0=0、p1=0、p2=0**；RV-11/RV-12 的措辞部分 resolved（原条目附带的 AC-152 账本写权限成对断言、AC-155 brief>600 反例受冻结约束，转 `residuals`）；RV-13/14/15/16 作为既有 P2 收口债保留（owner=supervisor，due=M6 收口前）。`review.at=2026-11-12T22:02:08+08:00` 早于注册时刻，REQ-81 时间关系成立。
- **门禁**：`prd check --stage list` pass；`sources check` pass（全部章节有判定）；`claims check --strict` pass（未删锚点、未降级）；`impact check` 在落 `arch/impacts/PRD-0001.rev31__ARCH-0001.rev16.json`（minor，唯一一条）后 pass；`portability check --all` pass（清理 0、冻结 74）。
- **测试**：`Ran 2530 tests in 375.732s`，`FAILED (failures=13)`。改了 `tests/test_arch_unblock.py` 一处：rev30 的历史影响记录改用 rev30 候选集计算（断言仍是 `r2 == r1 ∪ PRD 候选集`，未放宽）。其余 13 条 failure 全部由下游仍钉/project rev30 引起（`arch/ARCH-0001.md`、`drawings/DRW-0016.md`、`docs/MILESTONES.draft.md`、`docs/PROGRESS.md`），修复必须写本轮禁止的路径；未改 `src/codist/`、未删或放宽断言。
- **未证明/残留**：AC-132/c5 与 c6 的测试方法仍不存在，由 `DRW-0016` T02 补，本轮不声称已证明；RV-13/15/16 按合同不动（各自动已收口 M5C 或未出图的 case 集合）；**RV-14 是合同缺口**——AC-154 在 §3 冻结区但未列入 §3 清单，已按同等 residual 登记。13 条红测试对应的下游重钉是 rev31 的必然欠账。
- **propose(repair)**：① 授权下一轮按 `ARCH-0001` rev17 → `DRW-0016` rev4 → 重新生成 `docs/plan.milestones.json` / `docs/PROGRESS.md` 的顺序重钉，或由操作员授权本轮直接改这四个下游产物；② 把 RV-14 显式并入 §3 清单，或授权下一轮改 AC-154。理由：PRD 升版必然让下游 pin 过期，而本轮合同禁止写这些路径；不放宽判据去迁就。

自评审：codex-r1.md（只读一轮，未跑测试套件）
