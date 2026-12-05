# 独立评审任务：pin 收敛（ARCH rev17 + MILESTONES rev22 重钉 + PROGRESS 重生成）

你是独立评审者（不是作者，也不是督导）。工作目录 `F:\codist`（仓库根）。

## 这轮做了什么

PRD-0001 在本轮之前已升到 **rev31**（ledger seq233，prd_hash
`f90f4a5efb589ede30259b73a1ad150a4f7af4aca9a497dffe167d11129f450d`）。三条下游事实仍钉 rev30，
仓库因此是红的。本轮只做**机械重钉**：

1. `arch/ARCH-0001.md` 机器块 rev16 → **rev17**：`prd.rev` 30→31、`prd.hash` 换成上面的 prd_hash、
   `confirmation` 换成新的一条（`by=supervisor`、`at=2026-11-12T22:22:00+08:00`、
   `capability_ref=operator@2026-11-12T21:55+08:00:…`、`reason=机械重钉…`）。
   组件、层、模块、依赖、ADR、technology、build_buy **一律没动**。
2. `reviews/ARCH-0001.rev17.placeholder.json`（`codist/placeholder@1`，created_by=supervisor，
   hash 等于 rev17 的 arch_hash）。
3. `py -m codist.arch register arch/ARCH-0001.md` → ledger `arch.registered` **seq234**，
   arch_hash `aa524085d37d896457b625e6fc216997b15d43037e122ab08119eb0eceffa77c`。
4. 新影响面对 `arch/impacts/PRD-0001.rev31__ARCH-0001.rev17.json`（level=minor）。
   旧的 `PRD-0001.rev31__ARCH-0001.rev16.json` 保留未删。
5. `docs/MILESTONES.draft.md` 机器块：`prd.rev/hash` → 31 / 上面那个 prd_hash；
   `arch` → `{id: ARCH-0001, rev: 17, hash: aa5240…a77c}`。10 个里程碑、
   REQ→里程碑映射、`scale_hint` **一律没动**。
6. `reviews/MILESTONES.rev22.placeholder.json`（照 rev21 的做法，不签个人名），
   `py -m codist.milestones confirm` → `milestones.confirmed` **seq235**，重写
   `docs/plan.milestones.json`（10 个里程碑 / 139 条需求）。
7. `py -m codist.plan --write` 重生成 `docs/PROGRESS.md`。

## 要评什么（只看 delta，不要重评 ARCH 的架构内容与里程碑切分）

1. **是否真的只是机械重钉**：`git diff -- arch/ARCH-0001.md docs/MILESTONES.draft.md` 里除 pin、
   revision、confirmation、以及 plan 派生物之外，有没有夹带任何架构/里程碑语义改动。
   逐个核对：组件集合、layers、modules、technology、build_buy、ADR、milestones 数组、
   req_refs、scale_hint 是否与前版逐字段一致（可用 `git show HEAD:arch/ARCH-0001.md`、
   `git show HEAD:docs/MILESTONES.draft.md` 对照，或 `arch/ARCH-0001.rev16.md`）。
2. **pin 是否钉对**：ARCH 的 `prd.rev/hash` 与 PRD 账本/工作稿三方一致；
   MILESTONES 的 `prd` 与 `arch` 都钉最新已注册版本，hash 等于注册事件的 arch_hash。
   `arch check` / `milestones check` / `plan --check` / `impact check` 是否真的能读成绿。
3. **影响面记录**：`PRD-0001.rev31__ARCH-0001.rev17.json` 的 `level`、`affected`、
   `evidence.diff`/`diff_sha256` 是否自洽；`affected` 是否不低于
   `py -m codist.impact prd-candidates prd/PRD-0001.md` 给的下界，也不低于
   `PRD-0001.rev31__ARCH-0001.rev16.json` 的集合（只加宽不减）；`decided_by` /
   `capability_ref` / `at` 是否与合同一致。
4. **占位**：两个新占位（ARCH rev17 / MILESTONES rev22）形状、hash 口径
   （ARCH 用 `content_digest`，MILESTONES 用 `content_hash(plan_document(block))`）、
   created_by、target_milestone、prompt 是否合规；它们是**合同要求**的债务登记，不是新债。
5. **派生一致性**：`docs/plan.milestones.json` 与 `docs/PROGRESS.md` 是否只反映 pin 变化
   （里程碑、REQ 归属、当前任务等有没有意外跳动）。

## 重要边界（不要误判）

- **`drawings/` 相关红是预期的**：`DRW-0016` rev3 仍钉 PRD rev30（`E_PRD_HASH_MISMATCH`），
  那属于下一轮 drw rev4，本轮合同明确不动 `drawings/`。请把它当作既有事实记录，
  **不要**计入本轮新增 p0/p1/p2。
- 合同明确不动 `src/codist/`、`prd/`、`tests/` 的判据；若失败只允许同步 `tests/` 里的
  **版本号/摘要字面量**。请核对是否真的只改了这类字面量（见收据/报告与 `git diff -- tests/`）。
- 评审债（RV-13/14/15/16 与 21 条制品评审债）仍挂在 supervisor 名下，不在本轮范围。
- **不要运行全量测试套件**（会挂死），以读文件、`git diff` 与逻辑核对为主。
  只读命令（`py -m codist.arch check …`、`py -m codist.impact status`、`git diff`）可以跑。
- 不要改任何文件、不要写账本、不要 git 提交。
- 判据：`p0/p1` 才阻塞；`p2` 是收口债；`p3` 只记录。判不准按跨门槛取高。
  **本轮要求 p0/p1/p2 清零**。

## 你要产出

写到 `dispatch/PIN-REV31/codex-r1.md`（UTF-8，人读）+ `dispatch/PIN-REV31/codex-r1.json`：

```json
{
  "conclusion": "pass | pass-with-notes | fail",
  "summary": "一句话结论",
  "issues": [
    {"id": "RV-01", "severity": "p0|p1|p2|p3", "status": "open",
     "target": "文件:行号 或 字段路径", "note": "问题 + 证据 + 最小修法"}
  ]
}
```

结束时回一句话：结论 + 新增 p0/p1/p2 计数 + 写到了哪个文件。
