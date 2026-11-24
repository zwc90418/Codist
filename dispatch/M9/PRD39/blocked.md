STATUS: blocked

# M9-D3 阻塞回报：PRD rev39 正文已写完且新条款零 block，卡在两个督导专有门禁导致 `prd check` 退 2

## 1. 阻塞结论（卡在哪个对象的哪条规则）

`prd/PRD-0001.md` 的 rev39 正文（升版记录 + `revision: 38 → 39` + `REQ-172…REQ-181` + `AC-198…AC-207`）已按合同写完，**10 条新 REQ 与 10 条新 AC 自身 0 条 block**、`codist.sources check --prd prd/PRD-0001.md` 退 `0`、`rev 39 reqs 181 acs 207`、最长 `statement` = `300`。

但验收命令 `py -X utf8 -m codist.prd check prd/PRD-0001.md` 实测退出码 **`2`**（合同要求 `exit 0`，卡住写 `blocked.md`、不写 `report.md`），根因卡在两条**不在 worker 写权/权限范围内**的规则：

| 卡点 | 对象 | 规则/校验码 | 原因 |
|---|---|---|---|
| 1 | `prd/PRD-0001.md`（`/confirmation/digest`） | `codist.prd_checks.check_consistency` → `E_CONFIRMATION_STALE`（block ×1） | `prd check` 默认 `--stage full` 会校验 `confirmation.digest == prd_digest(requirements, acceptance)`；合同明禁 worker 跑 `codist.prd confirm` 且禁止修改 `confirmation`。 |
| 2 | `docs/prd-contract-baseline.json`（`/prd`） | `codist.prd_contract_baseline.evaluate` → `E_PRD_BASELINE_PIN`（block ×1）连带 `E_AC_UNVERIFIABLE`（block ×109） | 现行契约债基线钉在 `(PRD-0001, rev38, 5bf82bfa91d9…)`；升版到 rev39 后基线整体失效，既有 109 条存量债无法降级为 `E_PRD_CONTRACT_DEBT` warn。合同限定只改 `prd/PRD-0001.md`，worker 无权改 `docs/prd-contract-baseline.json`。 |

> 内存只读验证（不写盘）：将 `confirmation.digest` 替换为 rev39 新摘要 `e4c9f1cd3871…` 且将基线临时重钉至 rev39 后，`prd_contract_baseline.evaluate` 结果为 **`0` block / `144` warn**（`E_PRD_CONTRACT_DEBT × 109` + `E_AC_UNREACHABLE × 35`），证明 `prd/PRD-0001.md` 本身无任何新缺陷。

## 2. 建议督导的下一步（propose: continue — 无需重派 worker）

1. 督导在 `prd/PRD-0001.md` 当前内容上执行签名（`codist.prd confirm prd/PRD-0001.md --resign --by operator --authorized-by "<当次授权串>"`）。
2. 督导按签名后的 rev39 `prd_hash` 重冻 `docs/prd-contract-baseline.json`（仅更新 `prd.revision=39`、`prd.hash` 与 `frozen_at`，109 条存量债不变）。
3. 督导复跑 `py -X utf8 -m codist.prd check prd/PRD-0001.md` 验证 `exit 0`（预期 0 block / 144 warn）。

## 3. 10 条新增 REQ 的最终 `statement` 长度（均 ≤300，零删判据）

所有新增 `statement` 与 `criterion` 均去除 Markdown 反引号/加粗以对齐既有机器块风格并避免 `check_glossary._check_usage` 误报 `E_TERM_UNDEFINED`。其中 5 条原稿去掉反引号后仍 >300 字，仅删去修饰词与多余空格压至 ≤300，**未删任何一条判据、路径、字段、事件名或阈值**：

| REQ | `source_refs` | 对应 AC | 原稿去格式长 | 最终长度 | 是否压缩 |
|---|---|---|---:|---:|---|
| REQ-172 | `codist/2026-11-24-m9-supervisor#02` | AC-198 | 302 | 298 | 是（删修饰词 4 字） |
| REQ-173 | `codist/2026-11-24-m9-supervisor#03` | AC-199 | 303 | 294 | 是（删修饰词/空格 9 字） |
| REQ-174 | `codist/2026-11-24-m9-supervisor#04` | AC-200 | 347 | 299 | 是（去空格与修饰词 48 字，保留全部路径/触发/机制/默认 300s） |
| REQ-175 | `codist/2026-11-24-m9-supervisor#05` | AC-201 | 230 | 230 | 否 |
| REQ-176 | `codist/2026-11-24-m9-supervisor#06` | AC-202 | 319 | 290 | 是（去空格与修饰词 29 字，保留全部字段/命令/软水位与安全垫） |
| REQ-177 | `codist/2026-11-24-m9-supervisor#07` | AC-203 | 202 | 202 | 否 |
| REQ-178 | `codist/2026-11-24-m9-supervisor#08` | AC-204 | 264 | 264 | 否 |
| REQ-179 | `codist/2026-11-24-m9-supervisor#09` | AC-205 | 234 | 234 | 否 |
| REQ-180 | `codist/2026-11-24-m9-supervisor#10` | AC-206 | 334 | 299 | 是（去空格与修饰词 35 字，保留全部字段/事件/双模与防伪规则） |
| REQ-181 | `codist/2026-11-24-m9-supervisor#11` | AC-207 | 170 | 170 | 否 |

> 注（AC `criterion` 绑定对齐）：合同给 `AC-203`、`AC-207` 配了 3 条 case（`c1`/`c2`/`c3`），但原句只标了 `c1`/`c2`；为满足 `prd_checks._check_case_binding`（`E_AC_CASE_UNBOUND` 硬门），已把两句后半段原本对应第 3 条测试的判据显式标为 `c3`（零删改语义）。

## 4. `REQ-08` / `REQ-11` / `REQ-169` 指回句核对

| REQ | 现有长度 | 是否追加指回句 | 说明 |
|---|---:|---|---|
| REQ-08 | 300 | **未加，因超长** | 原正文已满 300 字符上限，追加任何字符均超限。 |
| REQ-11 | 294 | **未加，因超长** | 仅余 6 字符，仅 `REQ-178` 编号本身即 7 字符，追加指回句必超 300。 |
| REQ-169 | 294 | **未加，因超长** | 仅余 6 字符，仅 `REQ-177` 编号本身即 7 字符，追加指回句必超 300。 |

升版记录行已如实注明 `REQ-08/11/169 因既有正文已 300/294/294 字未追加指回句`。

## 5. `prd check` 与其余验收命令摘要

| 命令 | 退出码 | 关键结果 | 原始输出 |
|---|---:|---|---|
| `codist.prd check prd/PRD-0001.md` | **2** | `block=111`（`E_CONFIRMATION_STALE×1`、`E_PRD_BASELINE_PIN×1`、`E_AC_UNVERIFIABLE×109`）、`warn=35`（`E_AC_UNREACHABLE×35`，其中新 AC 占 30、存量占 5） | `run/01-prd-check.out` |
| rev / reqs / acs 核对 | **0** | `rev 39 reqs 181 acs 207`；末 10 条 `REQ-172…REQ-181` | `run/02-prd-counts.out` |
| 最长 statement 核对 | **0** | `300` | `run/03-max-stmt-len.out` |
| `codist.sources check --prd prd/PRD-0001.md` | **0** | `codist：全部章节都有判定` | `run/04-sources-check.out` |

## 6. `git status --porcelain` 输出

本轮受管文件**仅改动 `prd/PRD-0001.md`**（以及 `dispatch/M9/PRD39/` 下的产物）；其余 `M`/`R`/`??` 条目为本轮开工前工作区既有改动（未触碰）：

```text
 M dispatch/M9/CLAIMS-MIGRATION/migrate-report.json
 M prd/PRD-0001.md
R  dispatch/M9/reqdiscuss-2026-11-24-m9-supervisor.md -> reqdiscuss/codist/2026-11-24-m9-supervisor.md
 M reqdiscuss/codist/claims.json
 M reqdiscuss/codist/coverage.json
?? dispatch/C10-A1/
?? dispatch/C10-ARCH22/
?? dispatch/C10-ARCH23/
?? dispatch/C10-B1/
?? dispatch/C10-D4/
?? dispatch/C10-D5/
?? dispatch/C10-DESIGN/
?? dispatch/C10-KICKOFF/
?? dispatch/C10-M7/ARCH-0001.rev24.baseline.json
?? dispatch/C10-M7/ARCH-0001.rev24.draft.md
?? dispatch/C10-M7/DRW-0021-T01/
?? dispatch/C10-M7/DRW-0021-task-specs.txt
?? dispatch/C10-M7/DRW-0021/
?? dispatch/C10-M7/T02/
?? dispatch/C10-M7/T03/
?? dispatch/C10-M7/T04/
?? dispatch/C10-M7/T05/
?? dispatch/C10-M7/T06/
?? dispatch/C10-M7/apply_rev24.py
?? dispatch/C10-M7/build_rev24.py
?? dispatch/C10-M7/codex-review-rev24.md
?? dispatch/C10-M7/codex-review-rev24b.md
?? dispatch/C10-M7/full-suite-final.out
?? dispatch/C10-M7/full-suite-final2.out
?? dispatch/C10-M7/full-suite-final3.out
?? dispatch/C10-M7/group_failures.py
?? dispatch/C10-M7/make_review_rev24.py
?? dispatch/C10-M7/rev24-meta.json
?? dispatch/C10-M7/review-task-rev24.md
?? dispatch/C10-M7/review-task-rev24b.md
?? dispatch/DRW-0019/T03/run/inspect_arch.py
?? dispatch/DRW-0019/T03/run/inspect_parsers.py
?? dispatch/DRW-0019/T03/run/list_cli.py
?? dispatch/DRW-0019/T03/run/list_codes.py
?? dispatch/DRW-0019/T03/run/make_fixtures.py
?? dispatch/DRW-0019/T03/run/new_surface_block.py.txt
?? dispatch/DRW-0019/T03/run/patch_lexer.py
?? dispatch/DRW-0019/T03/run/patch_lexer10.py
?? dispatch/DRW-0019/T03/run/patch_lexer11.py
?? dispatch/DRW-0019/T03/run/patch_lexer12.py
?? dispatch/DRW-0019/T03/run/patch_lexer2.py
?? dispatch/DRW-0019/T03/run/patch_lexer3.py
?? dispatch/DRW-0019/T03/run/patch_lexer4.py
?? dispatch/DRW-0019/T03/run/patch_lexer5.py
?? dispatch/DRW-0019/T03/run/patch_lexer6.py
?? dispatch/DRW-0019/T03/run/patch_lexer7.py
?? dispatch/DRW-0019/T03/run/patch_lexer8.py
?? dispatch/DRW-0019/T03/run/patch_lexer9.py
?? dispatch/DRW-0019/T03/run/patch_real_parser.py
?? dispatch/DRW-0019/T03/run/patch_real_parser2.py
?? dispatch/DRW-0019/T03/run/patch_surface.py
?? dispatch/DRW-0019/T03/run/patch_surface10.py
?? dispatch/DRW-0019/T03/run/patch_surface2.py
?? dispatch/DRW-0019/T03/run/patch_surface3.py
?? dispatch/DRW-0019/T03/run/patch_surface4.py
?? dispatch/DRW-0019/T03/run/patch_surface5.py
?? dispatch/DRW-0019/T03/run/patch_surface6.py
?? dispatch/DRW-0019/T03/run/patch_surface7.py
?? dispatch/DRW-0019/T03/run/patch_surface8.py
?? dispatch/DRW-0019/T03/run/patch_surface9.py
?? dispatch/DRW-0019/T03/run/patch_tests.py
?? dispatch/DRW-0019/T03/run/patch_tests2.py
?? dispatch/DRW-0019/T03/run/patch_tests3.py
?? dispatch/DRW-0019/T03/run/probe_real_parser.py
?? dispatch/DRW-0019/T03/run/probe_surface.py
?? dispatch/DRW-0019/T03/run/receipt_facts.py
?? dispatch/DRW-0019/T03/run/run_gates.py
?? dispatch/DRW-0019/T03/run/run_steps.py
?? dispatch/DRW-0023/T07/r2-red.out
?? dispatch/DRW-0023/T07/r2-targeted.out
?? dispatch/DRW-0023/T07/r2-worker-final.out
?? dispatch/DRW-0023/T07/review-task-r2.md
?? dispatch/FIX-REVIEW-ENTRY/run/08-full-suite.out
?? dispatch/FIX-REVIEW-ENTRY/run/11-full-suite-final.out
?? dispatch/FIX-SIG-MERGE/run/08-full-suite.out
?? dispatch/M8/ac-shape.txt
?? dispatch/M8/amend-rev10.out
?? dispatch/M8/close-drw0023.out
?? dispatch/M8/commit-msg.txt
?? dispatch/M8/commit-msg2.txt
?? dispatch/M8/commit-msg3.txt
?? dispatch/M8/commit-msg4.txt
?? dispatch/M8/commit-msg5.txt
?? dispatch/M8/failures.txt
?? dispatch/M8/failures2.txt
?? dispatch/M8/full-suite-1.out
?? dispatch/M8/full-suite-2.out
?? dispatch/M8/g12.out
?? dispatch/M8/g12b.out
?? dispatch/M8/head-fails.txt
?? dispatch/M8/m8b-cases.txt
?? dispatch/M8/m8b-reqs.txt
?? dispatch/M8/suite2-fails.txt
?? dispatch/M8/t-channel.out
?? dispatch/M8/t-fail-a.out
?? dispatch/M8/t-fail-b.out
?? dispatch/M8/t-head-realrepo.out
?? dispatch/M8/tests-head-taskstate.out
?? dispatch/M8/tests-m8a-2.out
?? dispatch/M8/tests-m8a.out
?? dispatch/M8/tests-plan.out
?? dispatch/M8/v-arch.out
?? dispatch/M8/v-next-preflight.json
?? dispatch/M8/v-seg.out
?? dispatch/M8/v-segref.out
?? dispatch/M8/v-t01a.out
?? dispatch/M8/v-t01b.out
?? dispatch/M8/v-t01c.out
?? dispatch/M8/v-targeted.out
?? dispatch/M8/v-worker-help.out
?? dispatch/M8/v-worker.out
?? dispatch/M9/PRD39/blocked.md
?? dispatch/M9/PRD39/gates.log
?? dispatch/M9/PRD39/receipt.md
?? dispatch/M9/PRD39/run/
?? dispatch/M9/commit-msg-d1r06.txt
```
