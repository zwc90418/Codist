STATUS: done

# PIN-REV31 报告：pin 收敛（ARCH rev17 + MILESTONES rev22 + PROGRESS 重生成）

- 三条红全部转绿：`arch check` / `milestones check` / `plan --check` 现在都退 0（改前分别
  `E_ARCH_PRD_NOT_LATEST`、`E_MS_PRD_MISMATCH`、`E_PROGRESS_STALE`）。
- ARCH 只换 pin：rev16→**rev17**，`prd.rev` 30→**31**、`prd.hash`→`f90f4a5e…9f450d`、`confirmation` 换新；
  逐字段比对确认 `components/layers/modules/technology/build_buy/adrs/title` 全部未动。
  注册 `arch.registered` **seq234**，`arch_hash=aa524085…a77c`。
- 新影响面对 `PRD-0001.rev31__ARCH-0001.rev17.json`，等级 **minor**；`affected` 与 rev31×rev16 的集合相同
  （10 组件 / 22 模块 / M5C·M6 / DRW-0016），既不低于 PRD 候选下界、也没有收窄；旧 rev16 记录保留。
- MILESTONES 只改 `prd` 与 `arch` 两个 pin（10 个里程碑、139 条 req_refs、`scale_hint` 未动），
  `milestones confirm` 过影响面 `channel③`，落 **seq235 / rev22**；`PROGRESS.md`、`plan.milestones.json` 由 CLI 重生成。
- 全量套件 **2530 tests / 2 failures**：只剩 `DRW-0016` rev3 仍钉 PRD rev30 的两条 EP-02
  （`test_each_entrypoint_exits_zero`、`test_first_line_matches_entrypoint`），属下一轮 drw rev4，
  按合同保留；13 条旧 FAIL 里 11 条转绿。
- `tests/` 零改动（`git diff -- tests/` 为空），没有删断言、没有改 `src/`；`prd/`、`drawings/`、`src/codist/` 未写。
- 自评审三轮：r1 pass-with-notes（0 条）→ r2 fail（p2：我的辅助脚本写死 `F:\codist`）→ 修成从
  `__file__` 推导根目录 + `--dry-run` → r3 pass-with-notes，**p0/p1/p2 = 0/0/0**，仅留一条 p3
  （ARCH 标题仍写 rev15/PRD rev29；title 参与 `content_digest`，须下次合法升版时改，不能原地动）。
- 无 `propose(repair)`：没有发现需要改判据或改 `src/` 的缺口；残留（图纸旧 pin、p3 标题、
  评审债）都已如实写进 `receipt.md` §5，没有自裁。

自评审：codex-r1.md / codex-r2.md / codex-r3.md（只读，未跑测试套件）
